// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
#include "kirimaspice/transient.h"
#include "vpi_user.h"

#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <exception>
#include <limits>
#include <map>
#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <utility>
#include <vector>
#ifdef __APPLE__
#include <dlfcn.h>
#endif

namespace {
using Tick = std::uint64_t;
using Clock = std::chrono::steady_clock;
using Logic = kirimaspice_logic;
using Session = std::unique_ptr<kirimaspice_transient, decltype(&kirimaspice_transient_end)>;

s_vpi_time sim_time(Tick t) {
    s_vpi_time value{};
    value.type = vpiSimTime;
    value.high = static_cast<PLI_UINT32>(t >> 32);
    value.low = static_cast<PLI_UINT32>(t);
    return value;
}

Tick now() {
    auto time = sim_time(0);
    vpi_get_time(nullptr, &time);
    return (Tick{time.high} << 32) | time.low;
}

std::string fold(std::string name) {
    for (char& c : name) {
        if (c >= 'A' && c <= 'Z') c += 'a' - 'A';
    }
    return name;
}

Logic read_logic(vpiHandle object) {
    s_vpi_value value{};
    value.format = vpiScalarVal;
    vpi_get_value(object, &value);
    switch (value.value.scalar) {
    case vpi0: return KIRIMASPICE_LOGIC_0;
    case vpi1: return KIRIMASPICE_LOGIC_1;
    case vpiZ: return KIRIMASPICE_LOGIC_Z;
    case vpiX: return KIRIMASPICE_LOGIC_X;
    default: throw std::runtime_error("invalid VPI scalar value");
    }
}

double read_volts(vpiHandle object) {
    s_vpi_value value{};
    value.format = vpiRealVal;
    vpi_get_value(object, &value);
    if (!std::isfinite(value.value.real)) throw std::runtime_error("HDL source voltage must be finite");
    return value.value.real;
}

bool ascii_letter(char c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
}

// A number read by kirimaspice's scale factor rule (NETLIST_CONVENTIONS,
// rule 1): letters only may follow it, and a leading scale factor among them,
// in any case, multiplies it. M is milli, MEG mega. Other letters, and letters
// after a scale factor, are a unit and ignored: 250mV is 0.25. std::from_chars
// does not depend on the locale and reads no hexadecimal, infinity or NaN.
std::optional<double> scaled_number(std::string_view text) {
    if (text.starts_with('+')) text.remove_prefix(1); // from_chars takes '-' only
    const auto digits = text.starts_with('-') ? text.substr(1) : text;
    if (digits.empty() || !((digits[0] >= '0' && digits[0] <= '9') || digits[0] == '.')) return std::nullopt;
    double value = 0;
    const auto [end, failure] = std::from_chars(text.data(), text.data() + text.size(), value);
    if (failure != std::errc{}) return std::nullopt;
    std::string suffix(end, text.data() + text.size());
    if (!std::all_of(suffix.begin(), suffix.end(), ascii_letter)) return std::nullopt;
    for (char& c : suffix) {
        if (c >= 'a' && c <= 'z') c -= 'a' - 'A';
    }
    double scale = 1;
    if (suffix.starts_with("MEG")) {
        scale = 1e6;
    } else if (suffix.starts_with("MIL")) {
        scale = 25.4e-6;
    } else if (!suffix.empty()) {
        switch (suffix.front()) {
        case 'T': scale = 1e12; break;
        case 'G': scale = 1e9; break;
        case 'K': scale = 1e3; break;
        case 'M': scale = 1e-3; break;
        case 'U': scale = 1e-6; break;
        case 'N': scale = 1e-9; break;
        case 'P': scale = 1e-12; break;
        case 'F': scale = 1e-15; break;
        case 'A': scale = 1e-18; break;
        default: break; // a unit, not a scale factor
        }
    }
    return value * scale;
}

std::pair<std::string, std::string> mapping(const std::string& text, const char* syntax) {
    const auto sep = text.rfind(':');
    if (sep == std::string::npos || !sep || sep + 1 == text.size()) throw std::runtime_error(syntax);
    return {fold(text.substr(0, sep)), text.substr(sep + 1)};
}

void deposit(vpiHandle object, Logic logic, Tick delay) {
    s_vpi_value value{};
    value.format = vpiScalarVal;
    switch (logic) {
    case KIRIMASPICE_LOGIC_0: value.value.scalar = vpi0; break;
    case KIRIMASPICE_LOGIC_1: value.value.scalar = vpi1; break;
    case KIRIMASPICE_LOGIC_X: value.value.scalar = vpiX; break;
    case KIRIMASPICE_LOGIC_Z: value.value.scalar = vpiZ; break;
    }
    auto time = sim_time(delay);
    vpi_put_value(object, &value, delay ? &time : nullptr, delay ? vpiPureTransportDelay : vpiNoDelay);
}

double tick_length(int precision) {
    // Each literal is the double nearest to its power of ten. std::pow need
    // not return that double, though glibc and Apple's libm do for these.
    static constexpr double lengths[] = {1e-15, 1e-14, 1e-13, 1e-12, 1e-11, 1e-10, 1e-9, 1e-8, 1e-7,
                                         1e-6,  1e-5,  1e-4,  1e-3,  1e-2,  1e-1,  1e0,  1e1,  1e2};
    if (precision < -15 || precision > 2)
        throw std::runtime_error("time precision outside 1 fs to 100 s: 1e" + std::to_string(precision) + " s");
    return lengths[precision + 15];
}

int global_precision(vpiHandle parent, int precision) {
    // Some VPI hosts implement the property only on an elaborated module.
    if (auto it = vpi_iterate(vpiModule, parent)) {
        while (auto module = vpi_scan(it)) {
            precision = std::min(precision, vpi_get(vpiTimePrecision, module));
            precision = global_precision(module, precision);
        }
    }
    return precision;
}

class Bridge {
    struct Input {
        std::string name;
        vpiHandle object;
        Logic value;
    };
    struct Output {
        vpiHandle object;
        Logic committed, tentative;
    };
    struct Event {
        vpiHandle object;
        Logic value;
        Tick due;
    };
    struct VoltageProbe {
        std::string node, variable;
        vpiHandle object = nullptr;
        std::optional<std::size_t> index; // ground has no MNA row
        double last = 0;
    };
    struct VoltageInput {
        std::string source, variable;
        vpiHandle object = nullptr;
        double volts = 0;
    };

    Session session{nullptr, kirimaspice_transient_end};
    kirimaspice_error error{};
    std::string netlist, scope_name;
    std::map<std::string, std::vector<vpiHandle>> signals;
    std::vector<Input> inputs;
    std::vector<Output> outputs;
    std::vector<Event> events;
    std::vector<VoltageProbe> probes;
    std::vector<VoltageInput> voltage_inputs;
    std::optional<double> delta;
    std::exception_ptr binding_error;
    double quantum = 0, stop = 0;
    Tick final_tick = 0, pending_tick = 0;
    vpiHandle pacing = nullptr;
    bool rw_pending = false, ro_pending = false, failed = false, stats = false;
    unsigned operating_points = 0;
    unsigned long long syncs = 0, retakes = 0, late = 0;
    Clock::duration work{};

    template<void (Bridge::*method)()>
    static PLI_INT32 callback(p_cb_data) noexcept {
        auto& bridge = instance();
        if (bridge.failed) return 0;
        const auto start = Clock::now();
        try {
            (bridge.*method)();
        } catch (const std::exception& err) {
            bridge.failed = true;
            vpi_printf("kirimasim-ams: error at tick %llu: %s\n", static_cast<unsigned long long>(now()), err.what());
            bridge.session.reset();
            vpi_control(vpiFinish, 1);
        }
        bridge.work += Clock::now() - start;
        return 0;
    }

    template<void (Bridge::*method)()>
    static vpiHandle watch(int reason, Tick delay = 0, vpiHandle object = nullptr) {
        auto time = sim_time(delay);
        s_cb_data cb{};
        cb.reason = reason;
        cb.cb_rtn = callback<method>;
        cb.time = &time;
        cb.obj = object;
        auto handle = vpi_register_cb(&cb);
        if (!handle) throw std::runtime_error("VPI refused callback " + std::to_string(reason));
        return handle;
    }

    void check(kirimaspice_status result) const {
        if (result != KIRIMASPICE_OK)
            throw std::runtime_error(error.message[0] ? error.message : "session API failure");
    }

    static bool same_time(double seconds, double other) {
        // Two times can name one instant a few ulps apart, in either
        // direction: 11 × 1e-10 s is one ulp above 1100 × 1e-12 s.
        return std::abs(seconds - other) <= 4 * std::numeric_limits<double>::epsilon() * seconds;
    }

    bool at_tick(double seconds, Tick tick) const {
        // Where ticks are themselves a few ulps apart, only the nearest one.
        return same_time(seconds, tick * quantum) && 2 * std::abs(seconds - tick * quantum) < quantum;
    }

    Tick ceil_tick(double seconds) const {
        // Find the first tick whose time, converted the same way as an advance
        // limit, reaches the analog point. One division can round either way.
        const double ticks = seconds / quantum;
        if (!std::isfinite(ticks) || ticks < 0 || ticks >= 0x1p52)
            throw std::runtime_error("time exceeds the range of distinguishable analog ticks");
        Tick tick = static_cast<Tick>(ticks);
        if (tick * quantum < seconds) ++tick;
        // A point within rounding above a tick belongs to it, not to the next.
        if (tick && at_tick(seconds, tick - 1)) --tick;
        return tick;
    }

    vpiHandle signal(const std::string& name) const {
        const auto entry = signals.find(fold(name));
        if (entry == signals.end()) throw std::runtime_error("no signal " + scope_name + "." + name);
        if (entry->second.size() != 1) throw std::runtime_error("ambiguous case-insensitive name: " + name);
        return entry->second.front();
    }

    vpiHandle pin(const std::string& name, bool output) const {
        auto object = signal(name);
        if (vpi_get(vpiType, object) == vpiRealVar || vpi_get(vpiSize, object) != 1)
            throw std::runtime_error("bridge pin must be one bit: " + name);
        if (output && vpi_get(vpiType, object) != vpiReg)
            throw std::runtime_error("A/D output must be a writable variable: " + name);
        return object;
    }

    void start() {
#ifdef __APPLE__
        // vvp unloads plugins before Darwin runs thread-local destructors.
        // Keep the analog runtime's code mapped until process exit.
        Dl_info library{};
        if (!dladdr(reinterpret_cast<const void*>(&kirimaspice_transient_end), &library))
            throw std::runtime_error("could not locate the analog runtime");
        auto hold = dlopen(library.dli_fname, RTLD_LAZY | RTLD_NODELETE);
        if (!hold) throw std::runtime_error("could not retain the analog runtime");
        dlclose(hold);
#endif
        s_vpi_vlog_info info{};
        if (!vpi_get_vlog_info(&info)) throw std::runtime_error("VPI command line unavailable");
        for (int i = 0; i < info.argc; ++i) {
            const std::string arg(info.argv[i]);
            if (arg.rfind("+ams_netlist=", 0) == 0) netlist = arg.substr(13);
            if (arg.rfind("+ams_scope=", 0) == 0) scope_name = arg.substr(11);
            if (arg.rfind("+ams_probe=", 0) == 0) {
                auto [node, variable] = mapping(arg.substr(11), "supply +ams_probe=<analog-node>:<real-variable>");
                probes.push_back({node, variable, nullptr, {}, 0});
            }
            if (arg.rfind("+ams_drive=", 0) == 0) {
                const auto names = mapping(arg.substr(11), "supply +ams_drive=<voltage-source>:<real-variable>");
                if (std::any_of(voltage_inputs.begin(), voltage_inputs.end(),
                                [&](const auto& input) { return input.source == names.first; }))
                    throw std::runtime_error("multiple real drives for " + names.first);
                voltage_inputs.push_back({names.first, names.second});
            }
            if (arg.rfind("+ams_delta=", 0) == 0) {
                delta = scaled_number(std::string_view(arg).substr(11));
                if (!delta || !std::isfinite(*delta) || *delta < 0)
                    throw std::runtime_error("+ams_delta requires a finite nonnegative voltage");
            }
            if (arg == "+ams_stats") stats = true;
        }
        if (netlist.empty() || scope_name.empty())
            throw std::runtime_error("supply +ams_netlist=<path> and +ams_scope=<module>");
        auto scope = vpi_handle_by_name(scope_name.data(), nullptr);
        if (!scope || vpi_get(vpiType, scope) != vpiModule)
            throw std::runtime_error("module scope not found: " + scope_name);
        for (int type : {vpiReg, vpiNet, vpiRealVar}) {
            if (auto it = vpi_iterate(type, scope)) {
                while (auto object = vpi_scan(it)) {
                    const auto name = vpi_get_str(vpiName, object);
                    if (name) signals[fold(name)].push_back(object);
                }
            }
        }
        const int precision = global_precision(nullptr, vpi_get(vpiTimePrecision, nullptr));
        quantum = tick_length(precision);
        for (auto& in : voltage_inputs) {
            in.object = signal(in.variable);
            if (vpi_get(vpiType, in.object) != vpiRealVar)
                throw std::runtime_error("voltage drive requires a real variable: " + in.variable);
            watch<&Bridge::changed>(cbValueChange, 0, in.object);
        }
        changed();
    }

    void bind_probes() {
        for (auto& probe : probes) {
            auto object = signal(probe.variable);
            if (vpi_get(vpiType, object) != vpiRealVar)
                throw std::runtime_error("voltage probe requires a real variable: " + probe.variable);
            if (std::any_of(probes.begin(), probes.end(),
                            [object](const VoltageProbe& other) { return other.object == object; }))
                throw std::runtime_error("multiple voltage probes drive " + probe.variable);
            // A probe would overwrite the value that the drive reads.
            if (std::any_of(voltage_inputs.begin(), voltage_inputs.end(),
                            [object](const VoltageInput& in) { return in.object == object; }))
                throw std::runtime_error("voltage probe writes a real drive variable: " + probe.variable);
            probe.object = object;
            if (probe.node == "0" || probe.node == "gnd") continue;
            for (std::size_t i = 0; const char* node = kirimaspice_transient_node_name(session.get(), i); ++i) {
                if (fold(node) == probe.node) {
                    probe.index = i;
                    break;
                }
            }
            if (!probe.index) throw std::runtime_error("unknown analog probe node: " + probe.node);
        }
    }

    void publish_voltages(bool initial) {
        if (probes.empty()) return;
        kirimaspice_point point{};
        check(kirimaspice_transient_point(session.get(), &point));
        for (auto& probe : probes) {
            const double volts = probe.index ? point.node_voltages[*probe.index] : 0.0;
            if (!initial && delta && std::abs(volts - probe.last) <= *delta) continue;
            s_vpi_value value{};
            value.format = vpiRealVal;
            value.value.real = volts;
            vpi_put_value(probe.object, &value, nullptr, vpiNoDelay);
            probe.last = volts;
        }
    }

    static int read_initial(void* context, const char* name, Logic* value) noexcept {
        auto& b = *static_cast<Bridge*>(context);
        try {
            auto object = b.pin(name, false);
            *value = read_logic(object);
            if (!b.operating_points) {
                b.inputs.push_back({name, object, *value});
                watch<&Bridge::changed>(cbValueChange, 0, object);
            }
            return 0;
        } catch (...) {
            b.binding_error = std::current_exception();
            return 1;
        }
    }

    bool inputs_changed() const {
        return std::any_of(inputs.begin(), inputs.end(),
                           [](const Input& input) { return read_logic(input.object) != input.value; }) ||
               std::any_of(voltage_inputs.begin(), voltage_inputs.end(),
                           [](const VoltageInput& in) { return read_volts(in.object) != in.volts; });
    }

    void initial_point() {
        if (operating_points && !inputs_changed()) return;
        if (operating_points == 64)
            throw std::runtime_error("mixed-signal operating point did not settle in 64 iterations");
        for (auto& in : inputs) in.value = read_logic(in.object);
        std::vector<kirimaspice_source_voltage> initial_voltages;
        for (auto& in : voltage_inputs) {
            in.volts = read_volts(in.object);
            initial_voltages.push_back({in.source.c_str(), in.volts});
        }
        kirimaspice_session_inputs initial{};
        initial.read_digital = read_initial;
        initial.context = this;
        initial.voltages = initial_voltages.data();
        initial.voltage_count = initial_voltages.size();
        kirimaspice_transient* raw = nullptr;
        auto result = kirimaspice_transient_begin_file_configured(netlist.c_str(), &initial, &raw, &error);
        if (binding_error) std::rethrow_exception(binding_error);
        check(result);
        session.reset(raw);
        if (!operating_points) bind_probes();
        ++operating_points;
        check(kirimaspice_transient_stop_time(raw, &stop));
        ceil_tick(stop);
        outputs.clear();
        publish_voltages(true);
        for (std::size_t i = 0; const auto* name = kirimaspice_transient_output_name(raw, i); ++i) {
            auto object = pin(name, true);
            kirimaspice_digital_sample sample{};
            check(kirimaspice_transient_sample(raw, i, &sample));
            outputs.push_back({object, sample.value, sample.value});
            if (read_logic(object) != sample.value) deposit(object, sample.value, 0);
        }
    }

    double point_time() const {
        kirimaspice_point point{};
        check(kirimaspice_transient_point(session.get(), &point));
        return point.time;
    }

    double step(double limit) {
        const double previous = point_time();
        check(kirimaspice_transient_advance(session.get(), limit, &error));
        const double time = point_time();
        if (!(time > previous) || time > limit)
            throw std::runtime_error("analog session did not reach a valid next point");
        for (std::size_t i = 0; i < outputs.size(); ++i) {
            kirimaspice_digital_sample sample{};
            check(kirimaspice_transient_sample(session.get(), i, &sample));
            auto& output = outputs[i];
            if (sample.value != output.tentative) {
                events.push_back({output.object, sample.value, ceil_tick(sample.time + sample.delay)});
                output.tentative = sample.value;
            }
        }
        return time;
    }

    void reach(Tick tick) {
        const double limit = std::min(stop, tick * quantum);
        double time = point_time();
        while (time < limit) {
            const double previous = time;
            time = step(limit);
            // Several steps can make one tick, and their sum can fall short of
            // it by more than rounding of one time: 80 steps of 2.5 ps ended
            // 10 ulps before 2 × 1e-10 s. That point is the tick. A step of
            // that length to reach it would lose the derivatives of storage
            // elements, as in issue #1.
            if (time < limit && limit < stop && limit - time <= 1e-9 * (time - previous)) break;
        }
    }

    void commit(Tick tick, bool publish) {
        check(kirimaspice_transient_commit(session.get(), &error));
        final_tick = tick;
        for (auto& output : outputs) output.committed = output.tentative;
        for (const auto& event : events) {
            if (publish) {
                if (event.due < tick) ++late;
                deposit(event.object, event.value, event.due > tick ? event.due - tick : 0);
            }
        }
        events.clear();
        publish_voltages(false);
        ++syncs;
    }

    void retake(Tick tick, bool publish) {
        if (pacing && !vpi_remove_cb(pacing)) throw std::runtime_error("could not cancel pending analog callback");
        pacing = nullptr;
        check(kirimaspice_transient_rollback(session.get(), &error));
        for (auto& output : outputs) output.tentative = output.committed;
        events.clear();
        reach(tick);
        commit(tick, publish);
        ++retakes;
    }

    void changed() {
        if (!rw_pending) {
            rw_pending = true;
            watch<&Bridge::read_write>(cbReadWriteSynch);
        }
    }

    void request_read_only() {
        if (!ro_pending) {
            ro_pending = true;
            watch<&Bridge::read_only>(cbReadOnlySynch);
        }
    }

    void read_write() {
        rw_pending = false;
        const Tick tick = now();
        if (!tick) initial_point();
        // Replay here so that any crossing first revealed by a shorter step
        // can still be deposited in this slot. Drive only the settled inputs.
        else if (pacing && final_tick < tick && tick < pending_tick && inputs_changed())
            retake(tick, true);
        request_read_only();
    }

    void pace() {
        pacing = nullptr;
        const Tick tick = now();
        if (tick != pending_tick) throw std::runtime_error("analog callback fired at the wrong tick");
        commit(tick, true);
        request_read_only();
    }

    void read_only() {
        ro_pending = false;
        const Tick tick = now();
        if (pacing) return; // a same-slot input glitch settled to its old value
        if (tick != final_tick) throw std::runtime_error("digital and analog time differ");
        for (auto& input : inputs) {
            const Logic value = read_logic(input.object);
            if (value != input.value) {
                check(kirimaspice_transient_drive(session.get(), input.name.c_str(), value, &error));
                input.value = value;
            }
        }
        for (auto& input : voltage_inputs) {
            const double volts = read_volts(input.object);
            if (volts != input.volts) {
                check(kirimaspice_transient_drive_voltage(session.get(), input.source.c_str(), volts, &error));
                input.volts = volts;
            }
        }
        if (point_time() == stop || at_tick(stop, tick)) {
            vpi_control(vpiFinish, 0);
            return;
        }
        double first = step(stop);
        // The session's own end points, such as the end of a D/A ramp, can lie
        // within rounding after this tick. Take the step that follows them.
        while (first < stop && events.empty() && at_tick(first, tick)) first = step(stop);
        pending_tick = ceil_tick(first);
        if (pending_tick <= tick && !events.empty()) {
            // An A/D change located that close to this tick is due at the next.
            pending_tick = tick + 1;
            for (auto& event : events) event.due = std::max(event.due, pending_tick);
        }
        if (pending_tick <= tick) throw std::runtime_error("next analog point did not advance a tick");
        const double target = std::min(stop, pending_tick * quantum);
        if (first < stop && first != target && same_time(first, target)) {
            // Solve directly at the tick. Adding a nearly zero step to the
            // tentative endpoint loses the derivative of storage elements,
            // and a whole tick more leaves the .tran grid (issue #1). The
            // stop time is kept as it is: the session ends exactly there.
            check(kirimaspice_transient_rollback(session.get(), &error));
            for (auto& output : outputs) output.tentative = output.committed;
            events.clear();
        }
        reach(pending_tick);
        pacing = watch<&Bridge::pace>(cbAfterDelay, pending_tick - tick);
    }

    void end() {
        if (!session) return;
        if (pacing && final_tick < now()) retake(now(), false);
        if (stats) {
            const double us = std::chrono::duration<double, std::micro>(work).count();
            vpi_printf("ams_stats syncs=%llu retakes=%llu late=%llu op=%u callback_us=%.3f\n", syncs, retakes, late,
                       operating_points, us);
        }
        session.reset();
    }

public:
    static Bridge& instance() {
        static Bridge bridge;
        return bridge;
    }
    static void install() noexcept {
        // The host calls this from C: an exception must not leave it.
        try {
            watch<&Bridge::start>(cbStartOfSimulation);
            watch<&Bridge::end>(cbEndOfSimulation);
        } catch (const std::exception& err) {
            instance().failed = true;
            vpi_printf("kirimasim-ams: error at startup: %s\n", err.what());
        }
    }
};
} // namespace

extern "C" {
void (*vlog_startup_routines[])() = {Bridge::install, nullptr};
}
