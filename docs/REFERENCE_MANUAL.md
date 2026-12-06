# kirimasim-ams reference manual

[日本語](REFERENCE_MANUAL.ja.md) · [Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

A reference for the VPI plugin `kirimasim_ams.vpi`: its plusargs, its requirements on the netlist and the HDL, its synchronization rules, its output, its diagnostics and its build options. It was written on 2026-12-05 from the source at commit `df22dc8`, revised on 2026-12-05 and 2026-12-06 for the step-grid fix ([issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1)), ITL5, scale factors in `+ams_delta`, the new diagnostics, their tests and the figures, and checked again against the source at commit `8a3a80d` on 2026-12-06. Boundary element defaults follow kirimaspice `60c52d5`'s [NETLIST_CONVENTIONS](https://github.com/kurochan001/kirimaspice/blob/main/docs/spec/NETLIST_CONVENTIONS.md#6-mixed-signal-boundary-elements). Items read from the code but not checked by a test say so.

The [user manual](USER_MANUAL.md) is the guide to using the bridge, and the [glossary](GLOSSARY.md) defines its terms.

## Contents

- [Loading the plugin](#loading-the-plugin)
- [Plusargs](#plusargs)
- [Netlist requirements](#netlist-requirements)
- [Boundary elements](#boundary-elements)
- [HDL requirements](#hdl-requirements)
- [GPIO helper module](#gpio-helper-module)
- [Time and synchronization rules](#time-and-synchronization-rules)
- [VPI callbacks](#vpi-callbacks)
- [Statistics output](#statistics-output)
- [Diagnostics](#diagnostics)
- [Build options](#build-options)
- [Test scripts](#test-scripts)
- [Source files](#source-files)

## Loading the plugin

The plugin is a VPI library exporting `vlog_startup_routines`, in a file named `kirimasim_ams.vpi`. At startup it registers `cbStartOfSimulation` and `cbEndOfSimulation`.

| Host | How to load |
| --- | --- |
| kirimasim | `kirimasim --vpi=<plugin path> <sources>... <plusargs>...` |
| Icarus Verilog 13.0 | `iverilog -g2012 -s <top> -o <file>.vvp <sources>...`, then `vvp -M<plugin directory> -mkirimasim_ams <file>.vvp <plusargs>...` |

Plusargs are read with `vpi_get_vlog_info`. On macOS, thread-local destructors run after `vvp` unloads plugins, so the bridge keeps kirimaspice's library mapped until the process exits.

## Plusargs

| Plusarg | Required | Value | When given more than once |
| --- | --- | --- | --- |
| `+ams_netlist=<path>` | Yes | A kirimaspice netlist file. `.include` resolves relative to the netlist | The last one is used |
| `+ams_scope=<hierarchical name>` | Yes | A module instance containing every connected signal, such as `top` or `top.io` | The last one is used |
| `+ams_probe=<node>:<variable>` | No | Writes a node voltage into a `real` variable | One probe each; a second probe into the same variable, or a probe into a `+ams_drive` variable, is an error |
| `+ams_delta=<voltage>` | No | The rewrite threshold for probes in volts; a finite number of zero or more, with an optional scale factor such as `250m` | The last one is used |
| `+ams_drive=<voltage source>:<variable>` | No | Drives an independent DC voltage source from a `real` variable | One source each; a second drive of the same source is an error |
| `+ams_stats` | No | None; prints statistics at the end | — |

- `+ams_probe` and `+ams_drive` split their value at the last `:`. The left part is a case-insensitive name.
- `+ams_delta` is read by kirimaspice's [scale factor rule](https://github.com/kurochan001/kirimaspice/blob/main/docs/spec/NETLIST_CONVENTIONS.md#1-scale-factors): a number, then letters only. A scale factor at the start of the letters (`T`, `G`, `MEG`, `K`, `MIL`, `M`, `U`, `N`, `P`, `F` or `A`, in any case) multiplies the number, and the other letters are a unit and ignored. `M` is milli and `MEG` mega, so `250m`, `250mV` and `0.25` are the same value. The number is read with C++ `std::from_chars`, which does not depend on the locale. A value that does not start with a number, or has anything but letters after it, is an error; so are hexadecimal numbers, `inf` and `nan`.
- Plusargs starting with `+ams_` other than these six are not read. A typo is ignored, not reported.
- `+ams_stats` takes effect only as exactly that string.

## Netlist requirements

kirimaspice reads the netlist and opens it as a transient session.

- One fixed-step `.tran` is required. A missing `.tran`, a `.STEP` sweep or several temperatures end the run with `a session requires one .TRAN without a sweep`.
- kirimaspice's adaptive stepping would end the run with `a session requires fixed-step integration`. Only kirimaspice's C++ API turns it on: in kirimaspice `60c52d5` and `9d2218c` no netlist statement or option does, so a netlist given to the bridge does not reach this message.
- The analog step is the `.tran` step. Shorter steps can occur at D/A changes, the ends of D/A ramps, A/D crossings, source breakpoints and to land on the host's ticks.
- kirimaspice allows ITL5 analog steps in one run, 100,000 by default, and `.options itl5=<n>` changes that. Every step counts, the shorter ones above included. A step that is rolled back does not. A run that reaches the limit ends with `transient step failed; rollback before retry`.
- `uic` can be used (`tests/oscillator.cir`). No test uses a `.tran` with a start time.
- Running a netlist with `A` elements in `kirimaspice` alone gives the input error `<element> requires a mixed-signal session`.

## Boundary elements

A boundary element is written `A<name> [<inputs>...] [<outputs>...] <model>`, with `.model` choosing `dac_bridge` or `adc_bridge`. Both brackets hold non-empty lists of the same length, paired in order. Digital signal names ignore case and are kept apart from analog node names.

### `dac_bridge` (digital → analog)

Inputs are digital signals and outputs are analog nodes.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `out_low` | 0 V | Voltage for 0 |
| `out_high` | 1 V | Voltage for 1 |
| `out_undef` | Midpoint of `out_low` and `out_high` | Voltage for X |
| `t_rise` | 1 ns | Full-swing rise time |
| `t_fall` | 1 ns | Full-swing fall time |
| `input_load` | 1 pF | Input load of the digital terminal |
| `r_z` | 1 TΩ | Resistance from the output to ground for Z (kirimaspice extension) |

An input change during a ramp starts from the voltage at that moment, with the same slope as a full swing.

### `adc_bridge` (analog → digital)

Inputs are analog nodes and outputs are digital signals.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `in_low` | 0.1 V | Threshold for 0 |
| `in_high` | 0.9 V | Threshold for 1 |
| `rise_delay` | 1 ns | Propagation delay added to a change to 1 |
| `fall_delay` | 1 ns | Propagation delay added to a change to 0 |
| `cross_tol` | 1 ps | Width of the interval bracketing a crossing time (kirimaspice extension) |

- With `in_low` < `in_high`: 1 at or above `in_high`, 0 at or below `in_low`, X between.
- With equal thresholds: an input equal to them gives 1.
- With `in_low` > `in_high`: hysteresis. The output switches to 1 at or above the larger threshold and to 0 at or below the smaller one, and holds its previous value between. An input that starts between gives 0.

![The A/D output against the input voltage. With in_low below in_high, as in the X both ways case, it is 0 at or below in_low, X between and 1 at or above in_high. With equal thresholds, as in the sine comparator, an input equal to them gives 1. With in_low above in_high, as in the RC oscillator, it switches to 1 at or above the larger threshold and to 0 at or below the smaller one, and holds its value between.](diagrams/adc-thresholds.svg)

Two A/D outputs on one digital signal end the run with `multiple A/D drivers for <signal>`.

![The X both ways case over 9 ns. The D/A input d is X, then 0 at 1 ns, 1 at 3 ns, X at 5 ns and 0 at 7 ns. Its node starts at out_undef, 0.5 V, and moves at the slope of a full swing in t_rise or t_fall, 1 ns. The A/D output q, with thresholds 0.25 and 0.75 V, is X between them: X at 0, 0 at 1.25 ns, X at 3.25 ns, 1 at 3.75 ns, X at 5.25 ns and 0 at 7.25 ns.](diagrams/boundary-x.svg)

## HDL requirements

### Scope

The `+ams_scope` name is looked up with `vpi_handle_by_name`, and its type must be a module (`vpiModule`). Other instances, such as interfaces, cannot be used.

The bridge collects the following kinds of object directly in the scope and indexes them by name folded to ASCII lower case.

| VPI kind | Typical declarations |
| --- | --- |
| `vpiReg` | `reg` and `logic`. `vpiLogicVar` has the same value as `vpiReg` (kirimasim's `sv_vpi_user.h`) |
| `vpiNet` | `wire`, `tri` and so on |
| `vpiRealVar` | `real` |

Other kinds (`bit`, `integer` and so on) are not collected and give `no signal`. Two names differing only in case end the run with `ambiguous case-insensitive name` when that name is used.

### Connected objects

| Use | Required object | How it is read or written |
| --- | --- | --- |
| D/A input | One-bit `vpiReg` or `vpiNet` | Read as 0, 1, X or Z with `vpiScalarVal` |
| A/D output | One-bit `vpiReg` | Written with `vpi_put_value`, with no delay or with a transport delay (`vpiPureTransportDelay`) |
| Probe | `vpiRealVar`; one variable per probe, not a real drive's variable | `vpiRealVal` written with no delay |
| Real drive | `vpiRealVar` | Read with `vpiRealVal`; the value must be finite |

The tests connect boundary elements and probes to `reg`, `wire`, `logic` and `real`. Both hosts report a `logic` variable as a `vpiReg`, which the `logic_vars` case checks for a D/A input and an A/D output.

## GPIO helper module

The module in `rtl/kirimasim_ams_gpio.sv`:

```systemverilog
module kirimasim_ams_gpio(inout wire pad, input wire output_enable);
```

| Internal signal | Role |
| --- | --- |
| `drive` | The D/A input: `pad` while `output_enable` is 1, Z while it is 0 |
| `sense` | The `reg` receiving the A/D output; it drives `pad` at `(weak1, weak0)` strength |

- Give the module's instance as `+ams_scope`, and use the names `drive` and `sense` in the netlist.
- The enable must cover every digital driver of `pad`. A driving driver needs at least normal strength.
- The module declares `timeunit 1s` and `timeprecision 1s`, so it does not change the design's time precision.

## Time and synchronization rules

### Ticks

The bridge's unit of time, the tick, is the finest of `vpi_get(vpiTimePrecision, NULL)` and every module's time precision. An analog time is a tick count times that precision. The precision is taken as the decimal literal of its power of ten, from `1e-15` (1 fs) to `1e2` (100 s), not computed.

- Every committed analog point lies on a tick, to within rounding, or at the analog stop time.
- An analog time within 4 machine epsilons of a tick, relative to the time (4 to 8 ulps), and less than half a tick from it, counts as that tick. A step that ends there is solved again to end at the tick itself. An A/D event there is due at that tick, and a stop time there ends the run at that tick. With a `.tran` step of a whole number of ticks, the points therefore stay on the step grid.
- When several analog steps make one tick, their sum can fall short of it by more than that: 80 steps of 2.5 ps ended 10 ulps before 2 × 10<sup>−10</sup> s. A point short of the tick by at most 10<sup>−9</sup> of the step that reached it is taken as the tick. No step of that length is added, because it would lose the derivatives of capacitors and inductors.
- The analog stop time must be below 2<sup>52</sup> ticks, about 4,503 seconds at 1 ps precision. Beyond that, the run ends with `time exceeds the range of distinguishable analog ticks`.

### Time zero

In the writable phase at time zero (`cbReadWriteSynch`), the bridge reads the HDL's D/A inputs and real drives, opens the netlist and solves the operating point. Where an A/D value differs from the HDL's current value, it is written with no delay. If that changes a D/A input or a real drive, the operating point is solved again at the same time. If the values are still changing after 64 solves, the run ends with `mixed-signal operating point did not settle in 64 iterations`.

### One synchronization

1. At the end of time slot T0 (`cbReadOnlySynch`), the bridge passes the settled D/A inputs and real drives that changed to the analog side.
2. It advances the analog side one tentative step and rounds the time reached up to a tick, T1. It computes tentatively up to T1 and registers a `cbAfterDelay` T1 − T0 later.
3. If no D/A input or real drive changes before T1, the interval is committed at T1, A/D events are written and probes are updated.
4. If one changes at Tx before T1, the `cbReadWriteSynch` that follows the `cbValueChange` at Tx removes the T1 callback, rolls back to T0, solves up to Tx with the old values and commits Tx. The new values are passed in Tx's `cbReadOnlySynch`.

A change that returns to its old value within the same slot causes no re-solve.

![HDL time moves forward from T₀. In cbReadOnlySynch the bridge drives the settled values and tries the analog session up to T₁. When a D/A input changes at Tₓ first, cbReadWriteSynch removes the callback at T₁, replays T₀ to Tₓ with the old drive and commits. cbReadOnlySynch at Tₓ then drives the new value.](diagrams/bridge-sync.svg)

### A/D events

A/D changes are found during the tentative computation and written at commit. The analog side narrows the crossing time to `cross_tol` and ends its step there. The event's tick is the crossing time plus `rise_delay` or `fall_delay`, rounded up to a tick. A change located within rounding after the tick whose slot has just settled is due at the next tick.

- If that tick is after the commit time, the event is written with the difference as a transport delay.
- If it equals the commit time, it is written with no delay.
- If it is already past, it is written with no delay and counted in `late`. In the tests, `late` is always 0.

![The analog voltage crosses in_high at tc, between two ticks, located to within cross_tol. The analog point is committed at T₁, the next tick. The event is due at tc plus rise_delay, rounded up to a tick: Tₑ. At T₁ the bridge writes it with a transport delay of Tₑ − T₁, and the HDL sees the new value at Tₑ.](diagrams/ad-event-timing.svg)

### Probe writes

Probes are written at every operating point solve and at every committed analog point. With `+ams_delta`, a write at commit happens only when the absolute difference from the last written value exceeds it; operating point writes always happen. Each probe keeps its own last value.

### Ending

- In the `cbReadOnlySynch` of the slot that reaches the analog stop time, the bridge calls `vpi_control(vpiFinish, 0)`.
- If the HDL ends first, `cbEndOfSimulation` solves the tentative interval again up to that time, commits it and writes the probes. A/D events from it are not written. The `+ams_stats` line follows and the session closes.
- On an error, the bridge prints `kirimasim-ams: error at tick <tick>: <message>`, closes the session and calls `vpi_control(vpiFinish, 1)`. Later callbacks do nothing. The host's exit status can still be 0.
- If the host refuses one of the two callbacks the bridge registers when it is loaded, the bridge prints `kirimasim-ams: error at startup: <message>`, and none of its callbacks does anything in that run.

## VPI callbacks

| Callback | When | What the bridge does |
| --- | --- | --- |
| `cbStartOfSimulation` | Once before time zero | Reads plusargs, finds the scope and watches each `+ams_drive` variable |
| `cbReadWriteSynch` at time zero | After the HDL's drives settle | Reads and watches D/A inputs, solves the operating point and writes A/D values. Solves again, up to 64 times, while drives change |
| `cbReadOnlySynch` | At the end of each synchronized slot | Passes settled D/A and real drive values to the analog side, advances tentatively and registers `cbAfterDelay` at the next analog point |
| `cbAfterDelay` | At that time | Commits the analog interval, writes A/D events with transport delays and updates probes |
| `cbValueChange`, then `cbReadWriteSynch` | When a D/A input or real drive changes before that time | Removes the `cbAfterDelay`, rolls back, solves with the old drives up to the current time and commits it |
| `cbEndOfSimulation` | When the HDL ends | Commits any uncommitted interval to the end time, updates probes, prints `+ams_stats` and closes the session |

## Statistics output

With `+ams_stats`, one line is printed when the session closes:

```text
ams_stats syncs=<n> retakes=<n> late=<n> op=<n> callback_us=<µs>
```

| Field | Meaning |
| --- | --- |
| `syncs` | Number of committed analog points |
| `retakes` | Number of [re-solves](GLOSSARY.md#retake) after a rollback: an input that changes before the next analog point, or an HDL that ends mid-interval. The rollback that solves a step again to end exactly on a tick is not counted |
| `late` | Number of A/D events whose tick had already passed at commit |
| `op` | Number of operating point solves at time zero |
| `callback_us` | Total wall time inside the bridge's callbacks, in µs. Includes the analog solve, scheduling and initialization, not the host's execution between callbacks |

`callback_us` is wall time and varies between runs of the same input. The other four depend only on the inputs.

## Diagnostics

Every bridge error has the form `kirimasim-ams: error at tick <tick>: <message>`, except a callback refused while the plugin loads, which prints `kirimasim-ams: error at startup: <message>` (checked by hand with a modified plugin; no test can make a host refuse). Rows marked (no test) were read from the code only.

### Plusargs

| Message | Cause |
| --- | --- |
| `supply +ams_netlist=<path> and +ams_scope=<module>` | One of the two plusargs is missing |
| `supply +ams_probe=<analog-node>:<real-variable>` | No `:`, or an empty side |
| `supply +ams_drive=<voltage-source>:<real-variable>` | Likewise |
| `multiple real drives for <source>` | Two `+ams_drive` for one source (ignoring case) |
| `+ams_delta requires a finite nonnegative voltage` | Not starting with a number, followed by anything but letters, negative, or not finite |

### HDL

| Message | Cause |
| --- | --- |
| `module scope not found: <scope>` | The scope name was not found or is not a module instance |
| `no signal <scope>.<name>` | No `reg`, net or `real` of that name directly in the scope |
| `ambiguous case-insensitive name: <name>` | Two or more names differ only in case |
| `bridge pin must be one bit: <name>` | A boundary element's signal is `real` or not one bit wide |
| `A/D output must be a writable variable: <name>` | An A/D output is not a `vpiReg` |
| `voltage drive requires a real variable: <variable>` | A `+ams_drive` variable is not `real` |
| `voltage probe requires a real variable: <variable>` | A `+ams_probe` variable is not `real` |
| `multiple voltage probes drive <variable>` | Two probes write one variable |
| `voltage probe writes a real drive variable: <variable>` | A probe would write a `+ams_drive` variable and overwrite the value the drive reads |
| `unknown analog probe node: <node>` | The netlist has no such node |
| `HDL source voltage must be finite` | A real drive is NaN or infinite |

### Analog side

Messages returned by kirimaspice are printed as they are. An error in one netlist element starts with `Error parsing device '<element>': `. The common ones:

| Message | Cause |
| --- | --- |
| `a session requires one .TRAN without a sweep` | No `.tran`, a `.STEP`, or several temperatures |
| `a session requires fixed-step integration` | kirimaspice's adaptive stepping is on. Only its C++ API turns it on, so no netlist reaches this message (no test) |
| `transient step failed; rollback before retry` | kirimaspice could not take a step. When ITL5 was reached, kirimaspice's own line `[error] Transient analysis exceeded ITL5 limit (max_timesteps=<n>)` comes just before it |
| `a constant independent voltage source is required: <source>` | The `+ams_drive` source does not exist or has a transient waveform |
| `Error parsing device '<element>': Undefined bridge model: <model>` | An `A` element's model is not defined |
| `Error parsing device '<element>': Expected Aname [inputs] [outputs] model` | An `A` element's brackets are missing or empty, or its input and output lists differ in length |
| `Error parsing device '<element>': <element>: expected matching input and output vectors and a bridge model` | An `A` element's model is not `dac_bridge` or `adc_bridge` |
| `Error parsing device '<element>': <element>: duplicate bridge` | Two boundary elements have the same name, ignoring case |
| `multiple A/D drivers for <signal>` | Two A/D outputs drive one digital signal |
| `mixed-signal operating point did not settle in 64 iterations` | D/A–A/D feedback does not settle at time zero (a bridge message) |
| `time exceeds the range of distinguishable analog ticks` | An analog time exceeds 2<sup>52</sup> ticks (a bridge message) |

### Internal inconsistencies

These messages indicate a defect in the host or the bridge. Please report them with what [Reporting a problem](USER_MANUAL.md#reporting-a-problem) lists.

- `VPI command line unavailable`
- `VPI refused callback <reason number>`
- `could not cancel pending analog callback`
- `invalid VPI scalar value`
- `analog session did not reach a valid next point`
- `analog callback fired at the wrong tick`
- `digital and analog time differ`
- `next analog point did not advance a tick`
- `session API failure`
- `could not locate the analog runtime`, `could not retain the analog runtime` (macOS only)
- `time precision outside 1 fs to 100 s: 1e<n> s`

## Build options

| CMake variable | Default | Meaning |
| --- | --- | --- |
| `KIRIMASPICE_INCLUDE_DIR` | Searched (required) | Directory containing `kirimaspice/transient.h` |
| `KIRIMASPICE_LIBRARY` | Searched (required) | The `kirimaspice_c` shared library |
| `VPI_INCLUDE_DIR` | Searched (required) | Directory containing `vpi_user.h` |
| `CMAKE_CXX_STANDARD` | 23 | 23 or 26; other values are an error |
| `KIRIMASIM_AMS_WERROR` | OFF | Makes the warnings of `-Wall -Wextra -Wpedantic` errors in this repository's code, as CI does. The headers of kirimaspice and of the host are included as system headers |
| `BUILD_TESTING` | ON | Builds `probe.vpi`, `shell_probe.vpi` and the other test programs and registers the CTest suites |
| `KIRIMASIM_EXECUTABLE` | Searched on `PATH` | kirimasim for the tests |
| `IVERILOG_EXECUTABLE`, `VVP_EXECUTABLE` | Searched on `PATH` | Icarus Verilog for the tests |
| `FST_INCLUDE_DIR` | Searched | Directory containing `fstapi.h` |
| `FST_LIBRARY` | Searched | The `fst` or `kirimasim_fstapi` library |

On macOS, the plugin links with `-undefined dynamic_lookup` and takes the VPI functions from the host.

| CTest suite | Runs | Registered when found |
| --- | --- | --- |
| `mixed_signal_comparison` | `tests/compare.py` | Python 3, `KIRIMASIM_EXECUTABLE`, `IVERILOG_EXECUTABLE`, `VVP_EXECUTABLE` |
| `mixed_signal_fst` | `tests/waveforms.py` | Python 3, `KIRIMASIM_EXECUTABLE`, `FST_INCLUDE_DIR`, `FST_LIBRARY`, zlib |

## Test scripts

| Script | Options | What it does |
| --- | --- | --- |
| `tests/compare.py` | `--plugin` (required), `--output` (required), `--kirimasim`, `--iverilog`, `--vvp`, `--repeat` (1 or more, default 1) | Runs each case in both hosts and checks it against the analytic solution and the other host. Stops unless Icarus Verilog is the 13.0 stable release |
| `tests/waveforms.py` | `--plugin`, `--kirimasim`, `--reader`, `--reference`, `--output` (all required) | Compares the doubles recorded in kirimasim's FST with an independent run through the C API |

The cases are listed in the README under [Verify the bridge](../README.md#verify-the-bridge).

## Source files

| Path | Content |
| --- | --- |
| `src/bridge.cpp` | The whole bridge |
| `rtl/kirimasim_ams_gpio.sv` | The bidirectional GPIO helper module |
| `tests/*.sv`, `tests/*.cir` | Test benches and netlists |
| `tests/probe.c`, `tests/probe.sv` | Probe of the VPI operations the bridge uses |
| `tests/shell_probe.c`, `tests/shell_probe.sv`, `tests/real_port_net.sv` | Probe of the VPI operations and `real` ports M7's shells rely on |
| `tests/compare.py` | Comparison between hosts and with analytic solutions |
| `tests/waveforms.py`, `tests/fst_values.c`, `tests/wave_reference.c` | Comparison of FST values |
| `tests/wave.sucl` | Surfer command file |
| `.github/workflows/` | CI and Nightly |
| `docs/` | Documentation and diagrams |
