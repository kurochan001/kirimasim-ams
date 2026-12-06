# Copyright (c) 2026 The kirimasim-ams Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Run the same VPI binary in two hosts and check the HDL observations in ps."""
import argparse
import math
import re
import statistics
import subprocess
from pathlib import Path

TESTS = Path(__file__).resolve().parent
CASES = ("sine", "oscillator", "sar", "instant")
# Benches that run another case's netlist.
DECKS = {"ambiguous": "sine", "early_finish": "sine", "logic_vars": "oscillator"}
DIAGNOSTICS = {
    "ambiguous": "ambiguous case-insensitive name: sense",
    "unsettled": "operating point did not settle in 64 iterations",
}


def execute(command, log, cwd=None):
    run = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         timeout=60, cwd=cwd)
    log.write_text(run.stdout)
    return run


def host_commands(args, case, *extra_sources, plugin=None):
    plugin = plugin or args.plugin
    sources = [*extra_sources, TESTS / (case + ".sv")]
    compiled = args.output / (case + ".vvp")
    subprocess.run([args.iverilog, "-g2012", "-s", "top", "-o", compiled, *sources], check=True)
    return {
        "kirimasim": [args.kirimasim, "--top=top", "--vpi=" + str(plugin), *sources],
        "icarus": [args.vvp, "-M" + str(plugin.parent), "-m" + plugin.stem, compiled],
    }


def probe_vpi(args):
    commands = host_commands(args, "probe", plugin=args.plugin.with_name("probe.vpi"))
    required = {"start 1 1 1", "removed 1", "deposit 3", "change a 3", "change n 3",
                "observed a 3", "observed b 5", "finish request 7", "end 7"}
    for host, command in commands.items():
        log = args.output / f"probe-{host}.log"
        result = execute(command, log)
        assert result.returncode == 0 and "cancel FAILED" not in result.stdout, log
        assert required <= set(result.stdout.splitlines()), log
    print("VPI probe: all six callback and scheduling checks passed in both hosts")


SHELL_LINES = {"shells 2", "vin handle 1 vout handle 1",
               "change top.u_mid.u_a.vin 0 0.25", "change top.u_mid.u_a.vin 5 0.5",
               "wrote 2 vout=1 q=1 rec=1", "read 7 vin=0.5 d1=1 d0=0 rec=3.25",
               "top 10 q=1 q2=x vout=1.5", "wrote 12 vout=1", "top 15 q=1 q2=x vout=2.5"}


def shell_markers(text):
    """Map each shell the probe found to the names it listed for each object kind."""
    shells, current = {}, None
    for line in text.splitlines():
        if line.startswith("marker "):
            current = shells.setdefault(line.split()[1], {})
        elif current is not None and line.startswith("  "):
            kind, _, names = line.strip().partition(":")
            current[kind] = names.split()
    return shells


def vcd_reals(path, name):
    """Return (time, value) for every change of the real variables called name."""
    codes, changes, time = set(), [], 0
    for line in path.read_text().splitlines():
        fields = line.split()
        if fields[:2] == ["$var", "real"] and len(fields) > 4 and fields[4] == name:
            codes.add(fields[3])
        elif line.startswith("#"):
            time = int(line[1:])
        elif line.startswith("r") and len(fields) == 2 and fields[1] in codes:
            changes.append((time, float(fields[0][1:])))
    return changes


def probe_shell(args):
    """Check, in both hosts, what M7's generated shells rely on.

    The iteration order of modules and whether a real with neither an
    initializer nor a reference survives differ between the hosts, so
    neither is checked here; docs/notes/m7-shell-probe.md records them.
    """
    commands = host_commands(args, "shell_probe", plugin=args.plugin.with_name("shell_probe.vpi"))
    waves = {host: args.output / f"shell_probe-{host}.vcd" for host in commands}
    commands["kirimasim"].insert(3, "--wave=" + str(waves["kirimasim"]))
    commands["icarus"].append("+dump")
    for host, command in commands.items():
        log = args.output / f"shell_probe-{host}.log"
        result = execute(command, log, cwd=args.output)
        assert result.returncode == 0 and SHELL_LINES <= set(result.stdout.splitlines()), log
        shells = shell_markers(result.stdout)
        assert set(shells) == {"top.u_mid.u_a", "top.u_b"}, log
        inner, outer = shells["top.u_mid.u_a"], shells["top.u_b"]
        assert inner["reg"] == outer["reg"] == ["ams__cell", "ams__q"], log
        assert inner["net"] == ["ams__d_0", "ams__d_1", "d", "q"] and outer["net"] == ["d", "q"], log
        assert {"ams__v_init", "vin", "vout"} <= set(inner["real"]) and not outer["real"], log
        assert vcd_reals(waves[host], "ams__v_init") == [(0, 0.0), (2, 3.25)], waves[host]
    # A restriction users meet in their own hierarchies: update the notes if it changes.
    design = TESTS / "real_port_net.sv"
    log = args.output / "real_port_net-kirimasim.log"
    result = execute([args.kirimasim, "--top=top", design], log)
    assert result.returncode == 0 and "top 10 vout=1.5" in result.stdout, log
    log = args.output / "real_port_net-icarus.log"
    result = execute([args.iverilog, "-g2012", "-s", "top", "-o", args.output / "real_port_net.vvp",
                      design], log)
    assert result.returncode != 0 and "No support for connecting real inout ports" in result.stdout, log
    print("Shell probe: markers, real ports and recorded reals work in both hosts")


def reference(case, events):
    samples = [(tick, int(value)) for tag, tick, value in events if tag == "sample"]
    if case == "sine":
        # sin(2 pi f t) = 1/4, at 1 MHz. The binary search stops within
        # 0.1 ps after crossing, and reporting rounds upwards to 1 ps.
        offset = math.asin(.25) * 1e6 / (2 * math.pi)
        expected = [(0, 0), (offset, 1), (5e5 - offset, 0),
                    (1e6 + offset, 1), (1.5e6 - offset, 0)]
        assert len(samples) == len(expected)
        for (tick, value), (t, level) in zip(samples, expected):
            assert value == level and 0 <= tick - t <= 1.1, (tick, t)
    elif case == "oscillator":
        # BE startup followed by trapezoidal steps (dt/RC = .001).
        # Allow 1 ps integration error, 0.1 ps localization plus one tick
        # per half cycle. For two halves the bounds add.
        assert [value for _, value in samples] == [0, 1, 0, 1, 0, 1, 0, 1]
        assert abs(samples[1][0] - 1e6 * math.log(4)) <= 2.1
        period = 2e6 * math.log(3)
        for i in range(3, len(samples)):
            assert abs(samples[i][0] - samples[i - 2][0] - period) <= 4.2
    elif case == "instant":
        # The D/A steps at 1,000, 2,234 and 5,234 ps and the divider follows
        # at once. The crossing is located within a few ulps of that tick,
        # whose slot has settled, so the change is reported at the next tick.
        assert samples == [(0, 0), (1_001, 1), (2_235, 0), (5_235, 1)], samples
    else:
        codes = [(tick, int(value)) for tag, tick, value in events if tag == "code"]
        # Binary weights 1/2, 1/4, 1/8. Vin = (k + 1/2)/8.
        assert codes == [(36_000 + 100_000 * k, k) for k in range(8)]


def compare_real_probes(args):
    flags = ["+ams_netlist=" + str(TESTS / "wave.cir"), "+ams_scope=top", "+probe_trace",
             "+ams_probe=cap:wave_cap", "+ams_probe=source:wave_source", "+ams_probe=0:wave_ref"]
    traces = []
    for host, command in host_commands(args, "wave").items():
        log = args.output / ("real-" + host + ".log")
        result = execute(command + flags, log)
        assert result.returncode == 0 and "kirimasim-ams: error" not in result.stdout, log
        rows = [line.split()[1:] for line in result.stdout.splitlines() if line.startswith("volts ")]
        trace = [(int(t), float(cap), float(source), float(ground)) for t, cap, source, ground in rows]
        assert [row[0] for row in trace] == [0, 1000, 2000, 2500, 3000, 4000, 5000, 6000, 6500, 7000, 8000], log
        traces.append(trace)
        for index, (options, diagnostic) in enumerate([
            (["+ams_drive=Vin:wave_cap"], "a constant independent voltage source is required"),
            (["+ams_drive=Vin:marker"], "voltage drive requires a real variable"),
            (["+ams_drive=Vin:wave_cap", "+ams_drive=VIN:wave_source"], "multiple real drives"),
        ]):
            log = args.output / f"drive-error-{host}-{index}.log"
            result = execute(command + flags + options, log)
            assert result.returncode >= 0 and diagnostic in result.stdout, log
    assert traces[0] == traces[1], "real probe values differ between hosts"


# +ams_delta reads kirimaspice's scale factors (NETLIST_CONVENTIONS, rule 1).
# Each value must give the trace of its plain decimal.
SCALED_DELTAS = {"250m": "0.25", "250mV": "0.25", "250M": "0.25", "25e1m": "0.25", "+250m": "0.25",
                 "10MHz": "0.01", "1A": "1e-18", "1MEG": "1e6", "400mil": "0.01016"}
# And that decimal must give another trace than a wrong reading would: M as
# mega, MEG as milli, MIL as milli, the letters dropped. 0.25 V is the exact
# gap between two source writes, so one ulp less already gives another trace.
MISREAD_DELTAS = {"250m": repr(math.nextafter(.25, 0)), "250M": "2.5e8", "10MHz": "1e7", "1A": "1",
                  "1MEG": "1e-3", "400mil": "0.4"}


def compare_delta_scales(args):
    flags = ["+ams_netlist=" + str(TESTS / "wave.cir"), "+ams_scope=top", "+probe_trace",
             "+ams_probe=cap:wave_cap", "+ams_probe=source:wave_source", "+ams_probe=0:wave_ref"]
    values = {*SCALED_DELTAS, *SCALED_DELTAS.values(), *MISREAD_DELTAS.values()}
    host_traces = []
    for host, command in host_commands(args, "wave").items():
        traces = {}
        for index, value in enumerate(sorted(values)):
            log = args.output / f"delta-{host}-{index}.log"
            result = execute(command + flags + ["+ams_delta=" + value], log)
            assert result.returncode == 0 and "kirimasim-ams: error" not in result.stdout, log
            traces[value] = [line for line in result.stdout.splitlines() if line.startswith("volts ")]
        for value, plain in SCALED_DELTAS.items():
            assert traces[value] == traces[plain], (host, value, plain)
        for value, wrong in MISREAD_DELTAS.items():
            assert traces[SCALED_DELTAS[value]] != traces[wrong], (host, value, wrong)
        # A value that does not start with a number, or is followed by
        # anything but letters, is still an error.
        for index, value in enumerate(["m250", "mV", "", "inf", "nan", "0x1p-2", "1k5", "2*1k", "1.5.3k", "1e400"]):
            log = args.output / f"delta-error-{host}-{index}.log"
            result = execute(command + flags + ["+ams_delta=" + value], log)
            assert "+ams_delta requires a finite nonnegative voltage" in result.stdout, (log, value)
        host_traces.append(traces)
    assert host_traces[0] == host_traces[1], "+ams_delta traces differ between hosts"
    print(f"+ams_delta: {len(SCALED_DELTAS)} scaled values read as their decimals in both hosts")


MISUSE_DECK = """misuse: {title}
V1 n1 0 0.5
R1 n1 0 1k
{elements}
.model dac dac_bridge
.model adc adc_bridge
{tran}
.end
"""
# Each misuse of misuse.sv: a title, the netlist's boundary elements and
# .tran, the plusargs, and the tick and message of the error line both hosts
# must print. The messages from "no .tran" on come from kirimaspice; the
# bridge prints them as they are.
MISUSES = [
    ("no netlist", "", ".tran 1p 20p", ["+ams_scope=top"],
     "0: supply +ams_netlist=<path> and +ams_scope=<module>"),
    ("no scope", "", ".tran 1p 20p", ["+ams_netlist"],
     "0: supply +ams_netlist=<path> and +ams_scope=<module>"),
    ("missing scope", "", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top.missing"],
     "0: module scope not found: top.missing"),
    ("missing signal", "Adac [missing] [n2] dac\nR2 n2 0 1k", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top"],
     "0: no signal top.missing"),
    ("vector pin", "Adac [bus] [n2] dac\nR2 n2 0 1k", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top"],
     "0: bridge pin must be one bit: bus"),
    ("net as A/D output", "Aadc [n1] [w] adc", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top"],
     "0: A/D output must be a writable variable: w"),
    ("NaN drive at time zero", "", ".tran 1p 20p",
     ["+ams_netlist", "+ams_scope=top", "+ams_drive=V1:level", "+nan_at_start"],
     "0: HDL source voltage must be finite"),
    ("infinite drive later", "", ".tran 1p 20p",
     ["+ams_netlist", "+ams_scope=top", "+ams_drive=V1:level", "+infinite"],
     "10: HDL source voltage must be finite"),
    ("drive without a colon", "", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top", "+ams_drive=V1"],
     "0: supply +ams_drive=<voltage-source>:<real-variable>"),
    ("probe of a reg", "", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top", "+ams_probe=n1:d"],
     "0: voltage probe requires a real variable: d"),
    ("two probes of one variable", "", ".tran 1p 20p",
     ["+ams_netlist", "+ams_scope=top", "+ams_probe=n1:level", "+ams_probe=0:LEVEL"],
     "0: multiple voltage probes drive LEVEL"),
    # 5000 s is 5e15 ticks of 1 ps, past the 2^52 that doubles tell apart.
    ("end beyond the ticks", "", ".tran 1 5000", ["+ams_netlist", "+ams_scope=top"],
     "0: time exceeds the range of distinguishable analog ticks"),
    ("no .tran", "", "", ["+ams_netlist", "+ams_scope=top"],
     "0: a session requires one .TRAN without a sweep"),
    ("two A/D drivers", "Aadc1 [n1] [q] adc\nAadc2 [n1] [q] adc", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top"],
     "0: multiple A/D drivers for q"),
    ("ITL5 reached", "", ".options itl5=5\n.tran 1p 20p", ["+ams_netlist", "+ams_scope=top"],
     "5: transient step failed; rollback before retry"),
    ("undefined model", "Adac [d] [n2] nomodel\nR2 n2 0 1k", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top"],
     "0: Error parsing device 'Adac': Undefined bridge model: nomodel"),
    ("A element without brackets", "Adac d n2 dac\nR2 n2 0 1k", ".tran 1p 20p", ["+ams_netlist", "+ams_scope=top"],
     "0: Error parsing device 'Adac': Expected Aname [inputs] [outputs] model"),
    ("unequal inputs and outputs", "Adac [d d] [n2] dac\nR2 n2 0 1k", ".tran 1p 20p",
     ["+ams_netlist", "+ams_scope=top"],
     "0: Error parsing device 'Adac': Expected Aname [inputs] [outputs] model"),
    ("model not a bridge", "Adac [d] [n2] dmod\nR2 n2 0 1k\n.model dmod d", ".tran 1p 20p",
     ["+ams_netlist", "+ams_scope=top"],
     "0: Error parsing device 'Adac': Adac: expected matching input and output vectors and a bridge model"),
    ("bridges of one name", "Adac [d] [n2] dac\nADAC [d] [n3] dac\nR2 n2 0 1k\nR3 n3 0 1k", ".tran 1p 20p",
     ["+ams_netlist", "+ams_scope=top"],
     "0: Error parsing device 'ADAC': ADAC: duplicate bridge"),
]


def check_misuses(args):
    commands = host_commands(args, "misuse")
    for index, (title, elements, tran, plusargs, message) in enumerate(MISUSES):
        deck = args.output / f"misuse-{index}.cir"
        deck.write_text(MISUSE_DECK.format(title=title, elements=elements, tran=tran))
        options = ["+ams_netlist=" + str(deck) if arg == "+ams_netlist" else arg for arg in plusargs]
        for host, command in commands.items():
            log = args.output / f"misuse-{host}-{index}.log"
            result = execute(command + options, log)
            assert result.returncode >= 0, (title, log)
            assert "kirimasim-ams: error at tick " + message in result.stdout.splitlines(), (title, log)
    print(f"Misuse: both hosts printed each of the {len(MISUSES)} expected error lines")


def run_case(args, case):
    deck_name = DECKS.get(case, case)
    deck = TESTS / (deck_name + ".cir")
    commands = host_commands(args, case)
    traces = []
    for host, command in commands.items():
        averages = []
        for attempt in range(args.repeat):
            log = args.output / f"{case}-{host}-{attempt}.log"
            result = execute(command + ["+ams_netlist=" + str(deck), "+ams_scope=top", "+ams_stats"], log)
            if case in DIAGNOSTICS:
                assert DIAGNOSTICS[case] in result.stdout, log
                assert result.returncode >= 0, (log, result.returncode)
                break
            assert result.returncode == 0 and "kirimasim-ams: error" not in result.stdout, log
            events = [(tag, int(tick), value) for tag, tick, value in
                      re.findall(r"^(sample|code) (\d+) (\w+)$", result.stdout, re.M)]
            if case == "early_finish":
                assert "finish 1777 0" in result.stdout, log
            else:
                reference(deck_name, events)
            traces.append(events)
            stats = re.search(r"^ams_stats syncs=(\d+) retakes=(\d+) late=(\d+) op=(\d+) callback_us=([.\d]+)$",
                              result.stdout, re.M)
            assert stats, log
            syncs, retakes, late, op = map(int, stats.groups()[:4])
            assert late == 0 and syncs > 0, log
            if case == "sar":
                assert retakes > 0, log
            if deck_name == "oscillator":
                assert op > 1, log
            if case == "early_finish":
                assert retakes == syncs == 1, log
            averages.append(float(stats[5]) / syncs)
        if averages:
            print(f"{case} {host} syncs={syncs} retakes={retakes} "
                  f"median_callback_us_per_sync={statistics.median(averages):.3f}")
    assert all(trace == traces[0] for trace in traces), f"{case}: HDL outputs differ"
    if case in DIAGNOSTICS:
        print(f"{case}: both hosts reported the expected diagnostic")


def real_drive_trace(log):
    rows = [line.split()[1:] for line in log.splitlines() if line.startswith("rc ")]
    trace = [(int(t), float(cap), float(source)) for t, cap, source in rows]
    # 1k * 1n = 1 us. The input changes at 12,345 ps and 712,345 ps.
    ta, tb, tau = 12345, 712345, 1e6
    at_second_edge = -.25 + math.exp(-(tb - ta) / tau)
    assert trace[0] == (0, .75, .75) and trace[-1][0] == 1_600_000
    assert len(trace) > 300 and all(a[0] < b[0] for a, b in zip(trace, trace[1:]))
    for t, cap, source in trace:
        if t <= ta:
            drive, expected = .75, .75
        elif t <= tb:
            drive, expected = -.25, -.25 + math.exp(-(t - ta) / tau)
        else:
            drive = 1.5
            expected = drive + (at_second_edge - drive) * math.exp(-(t - tb) / tau)
        # dt/tau=.005. Budget the first-order startup after each edge
        # and the trapezoidal error throughout each smooth interval.
        assert source == drive and abs(cap - expected) < 4e-5, (t, cap, expected)
    return trace


def paired_drive_trace(log):
    rows = [line.split()[1:] for line in log.splitlines() if line.startswith("pair ")]
    trace = [(int(t), float(cap), float(a), float(b)) for t, cap, a, b in rows]
    # Two 2 kΩ feeds give Rth = 1 kΩ and Vth = (a+b)/2. The 1 nF
    # capacitor approaches that voltage with a 1 µs time constant.
    ta, tb, tau = 12345, 712345, 1e6
    at_release = 2.0 - 1.75 * math.exp(-(tb - ta) / tau)
    assert trace and trace[0] == (0, 0.25, 0.75, -0.25), trace[:1]
    assert trace[-1][0] == 1_500_000 and all(u[0] < v[0] for u, v in zip(trace, trace[1:]))
    assert any(ta < t < tb for t, *_ in trace)
    for t, cap, a, b in trace:
        if t <= ta:
            sources, expected = (0.75, -0.25), 0.25
        elif t <= tb:
            sources, expected = (2.5, 1.5), 2.0 - 1.75 * math.exp(-(t - ta) / tau)
        else:
            sources, expected = (1.0, -1.0), at_release * math.exp(-(t - tb) / tau)
        # The leading error of the first BE step after an input change is
        # |ΔV| (h/τ)^2 / 2. Allow twice that with |ΔV| bounded by 2 V.
        assert (a, b) == sources and abs(cap - expected) < 2.0 * (5000 / tau)**2, (t, cap, a, b)
    return trace


def gpio_trace(log):
    events = [(kind, int(t), value) for kind, t, value in
              re.findall(r"^(pad|sense) (\d+) ([01xz])$", log, re.M)]
    pad = [(t, value) for kind, t, value in events if kind == "pad"]
    sense = [(t, value) for kind, t, value in events if kind == "sense"]
    assert [v for _, v in pad] == ["1", "0", "1"] and pad[:2] == [(0, "1"), (12345, "0")]
    assert [v for _, v in sense] == ["1", "0", "1"] and sense[0] == (0, "1")
    # While driving, two 1k resistors give .5 V and tau=.5 us. On
    # release, the other leg is 1k + Rz and the external pull-up charges C.
    high = (1e12 + 1e3) / (1e12 + 2e3)
    v_release = .5 + (high - .5) * math.exp(-4)
    falling = 12345 + .5e6 * math.log((high - .5) / (.65 - .5))
    rising = 2012345 + high * 1e6 * math.log((high - v_release) / (high - .75))
    # 2 ns steps, shorter tau=.5 us: dt²/tau=8 ps, plus localization/quantization.
    assert abs(sense[1][0] - falling) <= 10 and abs(sense[2][0] - rising) <= 10, sense
    assert pad[2] == sense[2]
    return pad, sense


def compare_io(args):
    for case, scope, mappings, reference_trace in [
        ("real_drive", "top", ["+ams_drive=vbias:stimulus", "+ams_probe=cap:cap", "+ams_probe=src:source"],
         real_drive_trace),
        ("paired_drives", "top", ["+ams_drive=Va:drive_a", "+ams_drive=Vb:drive_b",
                                  "+ams_probe=a:sense_a", "+ams_probe=b:sense_b", "+ams_probe=cap:cap"],
         paired_drive_trace),
        ("gpio", "top.io", [], gpio_trace),
    ]:
        sources = [TESTS.parent / "rtl" / "kirimasim_ams_gpio.sv"] if case == "gpio" else []
        traces = []
        for host, command in host_commands(args, case, *sources).items():
            log = args.output / f"{case}-{host}.log"
            result = execute(command + ["+ams_scope=" + scope, "+ams_netlist=" + str(TESTS / (case + ".cir")),
                                        "+ams_stats", *mappings], log)
            assert result.returncode == 0 and "kirimasim-ams: error" not in result.stdout, log
            assert "retakes=2 late=0" in result.stdout, log
            traces.append(reference_trace(result.stdout))
        assert traces[0] == traces[1], (case, "host trace difference")
        print(f"{case}: both hosts matched the analytic reference and each other")
    # A probe into a drive variable would overwrite the value the drive reads.
    for host, command in host_commands(args, "real_drive").items():
        log = args.output / f"drive-probe-{host}.log"
        result = execute(command + ["+ams_scope=top", "+ams_netlist=" + str(TESTS / "real_drive.cir"),
                                    "+ams_drive=Vbias:stimulus", "+ams_probe=cap:stimulus"], log)
        assert "voltage probe writes a real drive variable: stimulus" in result.stdout, log


def grid_trace(log):
    rows = [line.split()[1:] for line in log.splitlines() if line.startswith("grid ")]
    trace = [(int(t), float(cap)) for t, cap in rows]
    # 0.1 ns steps on 1 ps ticks. A step can end a few ulps past its tick:
    # 11 × 1e-10 s is above 1100 × 1e-12 s. Taken for the next tick, such a
    # point leaves the grid by 1 ps and costs a second analog step (issue #1).
    # The capacitor moves at every point from the first after the D/A change
    # to the stop time, 53 ns, which is itself a few ulps past its tick.
    assert [t for t, _ in trace] == list(range(1_100, 53_001, 100)), trace[:4]
    # 10k * 1p = 10 ns. The D/A output ramps for 1 ns from each input change,
    # at 1,000 ps, 43,800 ps and 52,000 ps. The response to an input
    # u0 + slope * dt is u0 + slope * (dt - tau) + (v0 - u0 + slope * tau) * exp(-dt / tau).
    tau = 10_000
    corners = [(0, 0.0), (1_000, 0.0), (2_000, 1.0), (43_800, 1.0), (44_800, 0.0), (52_000, 0.0), (53_000, 1.0)]
    for t, cap in trace:
        expected = 0.0
        for (t0, u0), (t1, u1) in zip(corners, corners[1:]):
            slope, dt = (u1 - u0) / (t1 - t0), min(t, t1) - t0
            expected = u0 + slope * (dt - tau) + (expected - u0 + slope * tau) * math.exp(-dt / tau)
            if t <= t1:
                break
        # The leading error of the first BE step of a ramp is
        # slope * h^2 / (2 tau), 0.5 mV here. Allow twice that.
        assert abs(cap - expected) < 2 * (1 / 1_000) * 100**2 / (2 * tau), (t, cap, expected)
    return trace


def compare_grid(args):
    flags = ["+ams_netlist=" + str(TESTS / "grid.cir"), "+ams_scope=top", "+ams_probe=cap:cap", "+ams_stats"]
    traces = []
    for host, command in host_commands(args, "grid").items():
        log = args.output / f"grid-{host}.log"
        result = execute(command + flags, log)
        assert result.returncode == 0 and "kirimasim-ams: error" not in result.stdout, log
        # One synchronization per 0.1 ns step of the 53 ns.
        assert "syncs=530 retakes=0 late=0" in result.stdout, log
        traces.append(grid_trace(result.stdout))
    assert traces[0] == traces[1], "grid: host trace difference"
    print("grid: all 530 points stayed on the step grid in both hosts")


def coarse_trace(log):
    rows = [line.split()[1:] for line in log.splitlines() if line.startswith("coarse ")]
    trace = [(int(t), float(cap)) for t, cap in rows]
    # 100 ps ticks and 2.5 ps steps: 40 steps make each synchronization.
    # The capacitor moves at every tick from the first after the D/A change.
    assert [t for t, _ in trace] == list(range(600, 3_001, 100)), trace[:4]
    # 1k * 1p = 1 ns. The D/A ramps for 1 ns from the change at 500 ps.
    tau = 1_000
    corners = [(0, 0.0), (500, 0.0), (1_500, 1.0), (3_000, 1.0)]
    for t, cap in trace:
        expected = 0.0
        for (t0, u0), (t1, u1) in zip(corners, corners[1:]):
            slope, dt = (u1 - u0) / (t1 - t0), min(t, t1) - t0
            expected = u0 + slope * (dt - tau) + (expected - u0 + slope * tau) * math.exp(-dt / tau)
            if t <= t1:
                break
        # The first BE step of each ramp corner errs by slope * h^2 / (2 tau),
        # 3.1 µV. Allow twice that. A step of a few ulps to reach a tick
        # loses the capacitor's current and gave 136 µV.
        assert abs(cap - expected) < 2 * (1 / 1_000) * 2.5**2 / (2 * tau), (t, cap, expected)
    return trace


def compare_coarse(args):
    flags = ["+ams_netlist=" + str(TESTS / "coarse.cir"), "+ams_scope=top", "+ams_probe=cap:cap", "+ams_stats"]
    traces = []
    for host, command in host_commands(args, "coarse").items():
        log = args.output / f"coarse-{host}.log"
        result = execute(command + flags, log)
        assert result.returncode == 0 and "kirimasim-ams: error" not in result.stdout, log
        # One synchronization per 100 ps tick of the 3 ns.
        assert "syncs=30 retakes=0 late=0" in result.stdout, log
        traces.append(coarse_trace(result.stdout))
    assert traces[0] == traces[1], "coarse: host trace difference"
    print("coarse: 40 analog steps per 100 ps tick matched the exact response in both hosts")


def unknown_trace(log):
    start = re.findall(r"^unknown start ([01xz]) (\S+)$", log, re.M)
    events = [(int(t), value) for t, value in re.findall(r"^unknown q (\d+) ([01xz])$", log, re.M)]
    levels = [(int(t), float(v)) for t, v in re.findall(r"^unknown level (\d+) (\S+)$", log, re.M)]
    # The D/A output is a straight line between its levels: 0, 1 and the
    # midpoint 0.5 for X. A full swing takes 1 ns. d is X from the start,
    # and the D/A moves at 1,000, 3,000, 5,000 and 7,000 ps.
    corners = [(0, .5), (1_000, .5), (1_500, 0.0), (3_000, 0.0), (4_000, 1.0), (5_000, 1.0),
               (5_500, .5), (7_000, .5), (7_500, 0.0), (9_000, 0.0)]

    def line(t):
        for (t0, v0), (t1, v1) in zip(corners, corners[1:]):
            if t <= t1:
                return v0 + (v1 - v0) * (t - t0) / (t1 - t0)

    # Only rounding of the solve separates the node from the ramp: allow
    # 1e-12 V, about 4,500 ulps of 1 V. X read as 0 or Z would leave it.
    assert len(start) == 1 and start[0][0] == "x" and abs(float(start[0][1]) - .5) < 1e-12, start
    assert levels and all(abs(v - line(t)) < 1e-12 for t, v in levels), levels
    # The A/D gives 1 at or above 0.75 V, 0 at or below 0.25 V and X
    # between. Each threshold is crossed 250 ps or 750 ps after a D/A
    # change. A crossing lies in a 0.1 ps bracket and is due at the next tick.
    expected = [(0, "x"), (1_250, "0"), (3_250, "x"), (3_750, "1"), (5_250, "x"), (7_250, "0")]
    assert [v for _, v in events] == [v for _, v in expected], events
    assert all(0 <= t - analytic <= 1 for (t, _), (analytic, _) in zip(events, expected)), events
    return start, events, levels


def compare_unknown(args):
    flags = ["+ams_netlist=" + str(TESTS / "unknown.cir"), "+ams_scope=top", "+ams_probe=level:level", "+ams_stats"]
    traces = []
    for host, command in host_commands(args, "unknown").items():
        log = args.output / f"unknown-{host}.log"
        result = execute(command + flags, log)
        assert result.returncode == 0 and "kirimasim-ams: error" not in result.stdout, log
        # One synchronization per 10 ps step of the 9 ns, and one for each
        # of the four crossings that falls between two steps.
        assert "syncs=904 retakes=0 late=0" in result.stdout, log
        traces.append(unknown_trace(result.stdout))
    assert traces[0] == traces[1], "unknown: host trace difference"
    print("unknown: X crossed the bridge both ways at the analytic times in both hosts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--kirimasim", default="kirimasim")
    parser.add_argument("--iverilog", default="iverilog")
    parser.add_argument("--vvp", default="vvp")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    args.plugin = args.plugin.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    args.output = args.output.resolve()
    for binary, flag in [(args.kirimasim, "--version"), (args.iverilog, "-V"), (args.vvp, "-V")]:
        version = subprocess.run([binary, flag], text=True, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, check=True).stdout.splitlines()[0]
        print(version)
        if flag == "-V" and not re.search(r"\b13\.0\b.*\(stable\)", version):
            parser.error("the reference comparison requires the stable Icarus Verilog 13.0 toolchain")
    probe_vpi(args)
    probe_shell(args)
    compare_real_probes(args)
    compare_delta_scales(args)
    check_misuses(args)
    compare_io(args)
    compare_grid(args)
    compare_coarse(args)
    compare_unknown(args)
    for case in (*CASES, "logic_vars", "early_finish", *DIAGNOSTICS):
        run_case(args, case)


if __name__ == "__main__":
    main()
