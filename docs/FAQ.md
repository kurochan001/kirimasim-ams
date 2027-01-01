# FAQ

[Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one. · [日本語](FAQ.ja.md)

Before using a result as evidence, check the conditions in [open-source tools and approved uses](OPEN_SOURCE_TOOLS.md).

Written on 2026-12-05 for commit `df22dc8`, and checked again against commit `8a3a80d` on 2026-12-06. The answers describe kirimasim-ams as it is now. Details are in the [user manual](USER_MANUAL.md) and the [reference manual](REFERENCE_MANUAL.md), and terms in the [glossary](GLOSSARY.md).

- [Before you start](#before-you-start)
- [Connections](#connections)
- [Results and time](#results-and-time)
- [Speed](#speed)
- [The project](#the-project)

## Before you start

### What can kirimasim-ams do?

It runs a SystemVerilog testbench and design together with an analog circuit written as a SPICE netlist, on one time axis. Digital outputs drive analog nodes, and analog voltages that cross a threshold come back as digital values. A `real` variable can drive a voltage source, and another can read a node voltage. The tests include a sine comparator, an RC oscillator, a 3-bit SAR ADC and a bidirectional GPIO ([README](../README.md#verify-the-bridge)).

### Does Verilog-AMS code run?

No. The analog side is a SPICE netlist read by kirimaspice. The Verilog-AMS language, analog behavior written in HDL and automatic connect module insertion are also out of scope in the [extension plan](notes/extension-plan.md#out-of-scope).

### Which simulators can I use it with?

kirimasim and Icarus Verilog 13.0 are checked. Other simulators with VPI have not been tried. Commercial simulators are neither run nor compared.

### Why does it use VPI and not DPI-C?

A DPI-C function runs only when SystemVerilog code calls it, and the bridge must also act when none does. Through VPI callbacks it notices each change of a D/A input, reads the values at the end of a time slot once its events have settled, and wakes at the tick where the analog side must synchronize, such as a threshold crossing. It finds the connected signals by name and writes A/D results with a delay, so the design needs no imports or calls. Icarus Verilog 13.0 does not accept DPI-C imports either: on 2026-12-06, `iverilog -g2012` reported a syntax error for one. With VPI the same plugin runs in both hosts, and every case compares the two.

![With VPI the host calls the bridge: cbValueChange when a D/A input changes at Tₓ, cbReadOnlySynch once the slot has settled, and cbAfterDelay at T₁, an analog point with no HDL event. With DPI-C, C runs only when code in the design calls it: no SystemVerilog process runs once the slot has settled, and at T₁ SystemVerilog code must wait for the time and call C.](diagrams/vpi-vs-dpi.svg)

### Would using DPI-C alongside VPI help?

Little, for now. The VPI callbacks stay in any case, since they keep the two simulators in step; DPI-C could only add another way to pass values. Where it could help, VPI already does the job in both hosts, and what DPI-C would cost is larger.

| | What DPI-C could add | With VPI |
| --- | --- | --- |
| Reading analog values in the HDL | A typed function such as `ams_v("n1")`, called like any other function | M10 plans the system functions `$ams_v("node")` and `$ams_i("source")`, which run in both hosts |
| Arrays and structures | An open array passed to C in one call | One `vpi_put_value` per element: more code, the same result |
| Cost of a call | A direct C call, often lighter than VPI's access to values | Not measured. M11's breakdown will show what share of a synchronization that access takes |
| Finding signals | The design passes values as arguments, so signals need not be visible by name. In some simulators, keeping them visible limits optimization | The bridge finds signals with `vpi_handle_by_name`, so they must stay visible |

What DPI-C would cost:

- Icarus Verilog 13.0 rejects DPI-C imports, so whatever used DPI-C would run in kirimasim alone, and its cases could not be compared between two hosts.
- An imported function runs while a process runs, before the time slot has settled. Values passed from `always @(sig)` can include intermediate values and glitches, which the bridge avoids by reading at `cbReadOnlySynch`, and they could cause re-solves that it now avoids.
- C can call an exported SystemVerilog function only while an imported context function is running (IEEE 1800, clause 35), so a VPI callback cannot use one to notify the design.
- Values would have two ways into the bridge, each to be kept and tested.

DPI-C is worth considering again as an optional layer for kirimasim alone, if M11's breakdown shows that VPI's access to values takes a large share of each synchronization, or if users need a simulator where keeping signals visible is a problem. How much of DPI-C kirimasim supports, such as open arrays and context functions, has not been checked.

### Which operating systems does it run on?

Linux and macOS. The table gives where both test suites passed, and how.

| OS and CPU | How |
| --- | --- |
| Ubuntu 24.04 x86-64 | CI on each push, and Nightly, with GCC |
| macOS 26 arm64 | CI on each push, and Nightly, with Apple clang |
| macOS 27.2.1 arm64 | By hand on 2026-12-03, and on 2026-12-05 with Apple clang 21.0.0 |
| Ubuntu 24.04.5 aarch64 | By hand on 2026-12-03 |
| Ubuntu 24.04.5 x86-64 | By hand on 2026-12-05 with GCC 13.3.0 ([review note](notes/review-2026-12-05.md#environment)) |
| Ubuntu 24.04.5 x86-64 | By hand on 2026-12-06 with GCC 13.3.0, at CI's revisions ([README](../README.md#linux-x86-64-verification-on-2026-12-06)) |
| Windows | Not tried |

### Can I use an ngspice netlist?

Boundary elements use ngspice's `A` element with `dac_bridge` and `adc_bridge` models, with ngspice's parameter names and defaults. kirimaspice reads the rest of the netlist; for dialect differences see kirimaspice's [porting from ngspice](https://github.com/kurochan001/kirimaspice/blob/main/docs/PORTING.md).

## Connections

What connects now, and where the [extension plan](notes/extension-plan.md) puts the rest. The questions below give the details.

| To connect | Now | Planned |
| --- | --- | --- |
| A one-bit signal directly in the scope | Yes | |
| A vector, or a signal inside the DUT | Through one-bit `wire`s in the scope | M7: a SPICE subcircuit in place of a module |
| An A/D result to a net or a DUT input | Through a `reg` and `assign` | |
| A node voltage to a `real` | Yes, with `+ams_probe` | |
| A current | From the voltages across a series resistor | M7: current probes |
| A `real` to a DC voltage source | Yes, with `+ams_drive`, in steps | |
| A current source, or a ramped drive | No | M10, after kirimaspice API additions |
| Several analog blocks | In one netlist and one scope | M9 |

### How do I connect a vector, or a signal deep inside the DUT?

Only one-bit signals directly in the `+ams_scope` module can be connected. Split vectors into one `wire` per bit in the scope, and connect to the DUT through ports or continuous assignments ([user manual](USER_MANUAL.md#prepare-the-hdl)). Replacing a SystemVerilog module with a SPICE subcircuit and connecting its ports automatically from global TOML settings is planned in M7 of the extension plan.

### How do I pass an A/D result to a net or a DUT input?

An A/D output must be a writable variable (`reg`). Receive it in a `reg` and pass it to the net with `assign`.

### Can I see currents?

Only node voltages can be probed for now. Put a small series resistor in the circuit, probe the voltage on both ends, and divide the difference by the resistance in the HDL. Current probes are planned in M7 of the extension plan.

### Can I drive a current source or a PWL source from the HDL?

Only independent DC voltage sources without a transient waveform can be driven, and their value changes in steps. Current sources and ramped drives wait for kirimaspice API additions (M10 of the extension plan).

### Can I connect two or more analog blocks?

One run uses one netlist and one scope. For now, put the blocks in one netlist and gather the connected signals in one scope. Several blocks are planned in M9 of the extension plan.

### Are names case-sensitive?

No. The netlist's `sense` connects to the HDL's `Sense`. If two names in the scope differ only in case and that name is used, the run ends with an error.

## Results and time

### How are the results checked?

Circuits with a closed-form answer are compared with it, and the FST test compares probe values with a direct run of kirimaspice's C API. The remaining cases check the diagnostics, statistics and VPI behaviour they expect. In every case kirimasim and Icarus Verilog 13.0 must give identical observations. For example, the sine comparator test checks that each crossing is reported no more than 1.1 ps after the analytic time. Results are in the README, from the [results from 2026-12-03](../README.md#results-from-2026-12-03) to the [speed on 2026-12-06](../README.md#speed-on-2026-12-06). No test has transistors yet.

### Why does an A/D change appear slightly after the crossing?

The bridge writes it to the HDL at the crossing time plus the propagation delay, rounded up to the tick of the design's time precision. Rounding adds less than one tick, and locating the crossing adds an error within `cross_tol`. The sine comparator test, with 1 ps precision and `cross_tol=.1p`, checks that the lag is within 1.1 ps. For finer times, use a finer `timeprecision`.

![The analog voltage crosses in_high at tc, between two ticks, located to within cross_tol. The analog point is committed at T₁, the next tick. The event is due at tc plus rise_delay, rounded up to a tick: Tₑ. At T₁ the bridge writes it with a transport delay of Tₑ − T₁, and the HDL sees the new value at Tₑ.](diagrams/ad-event-timing.svg)

### How does finding a crossing differ from MATLAB/Simulink's zero-crossing detection?

Both find a crossing by comparing the two ends of a step, and then narrow its time inside the step. They differ in what is watched, how the time is narrowed and what keeps chattering in check. The MATLAB/Simulink column sums up its documentation, the pages on [zero-crossing detection](https://www.mathworks.com/help/simulink/ug/zero-crossing-detection.html) and [its algorithms](https://www.mathworks.com/help/simulink/ug/zero-crossing-algorithms.html) read on 2026-12-06; MATLAB/Simulink was not run. The other column is from `src/solvers/transient_session.cpp` of kirimaspice `60c52d5`, which CI uses.

| | MATLAB/Simulink | kirimasim-ams with kirimaspice |
| --- | --- | --- |
| What is watched | Zero-crossing signals that blocks with discontinuities register, such as Saturation, Switch, Relay and Hit Crossing | The input voltage of each `adc_bridge` against its thresholds. Crossings on any node are planned in M10 |
| What shows a crossing | A signal's sign differs at the two ends of a step | An A/D output differs at the two ends of an analog step |
| Steps | Variable-step solvers, and fixed-step solvers with an option | The fixed `.tran` step. Variable steps are planned in M11 |
| Narrowing the time | Interpolating the two end values estimates the time, and smaller and smaller steps bracket it. The documentation does not give the method | Bisection: the circuit is solved again from the start of the step to the midpoint, until the bracket is no wider than `cross_tol`, 1 ps by default. M11 plans a search that interpolates |
| The time used | Not given in the documentation | The later end of the bracket, at most `cross_tol` after the crossing. The HDL sees the change at that time plus the delay, rounded up to a tick |
| Chattering | The adaptive algorithm can stop bracketing inside a signal threshold. When crossings follow one another closer than a relative time tolerance, 1,000 times by default, a diagnostic ends the run, or warns if so set | Hysteresis, with `in_low` above `in_high`. Nothing reports chattering yet; M12 plans a warning (E19) |
| Missed crossings | Possible when the error tolerances are too large. A smaller maximum step is among the remedies | Two crossings inside one step leave the ends alike and are missed. Keep the `.tran` step short against the signal |
| Turning it off | For each block, or for the whole model | Not possible: only `adc_bridge` elements are watched |

![Two panels show one signal crossing its threshold inside one step from tₖ to tₖ₊₁. MATLAB/Simulink, from its documentation: the sign differs at the two ends, interpolating the end values estimates the time, and smaller steps bracket it by a method the documentation does not give. kirimaspice: the A/D output differs at the two ends, and bisection solves again from tₖ to each midpoint, keeping the half that crosses, until the bracket is no wider than cross_tol; the step ends at its later end.](diagrams/crossing-search.svg)

MATLAB and Simulink are registered trademarks of The MathWorks, Inc.

### Why does a probe look like a staircase?

Probes are written only when an analog point is committed, so they hold their values between points. `+ams_delta` reduces the writes further; it takes a voltage such as `0.01` or, with a scale factor as in a netlist, `10m`. For a smoother trace, use a smaller `.tran` step.

![In the voltage probe case the probe of the capacitor takes the value of each committed analog point, at every 1 s step and at the D/A changes at 2.5 s and 6.5 s, and holds it until the next: a staircase under the PWL source. With +ams_delta=0.25 it is written only twice, at 0 and 3 s.](diagrams/probe-writes.svg)

### Why does the HDL end at the analog stop time?

When the analog stop time is reached, the bridge asks the host to end the run. To run the HDL longer, make the `.tran` stop time long enough. A setting that keeps the HDL running while holding the values is planned in M7 of the extension plan.

### Why do I get `operating point did not settle in 64 iterations`?

At time zero, an A/D output changes a D/A input through the HDL, that D/A changes the A/D again, and the loop never settles. `tests/unsettled.sv`, for example, feeds the inverted A/D result back to the D/A, so there is no stable operating point. Check the HDL's initial values or the circuit.

### Does the same input always give the same result?

Yes, for one build on one kind of CPU. The bridge runs in one thread and does not use wall-clock time. Only `callback_us` in `+ams_stats` is wall time and varies between runs. Builds for different CPUs can differ in the last bit of a solve: the one-drive RC case prints one more line on arm64 than on x86-64, because the arm64 builds fuse multiplies and adds ([README](../README.md#cross-platform-verification-on-2026-12-05)).

### Why is the host's exit status 0 after an error?

On an error the bridge asks the host to end through VPI, but the host may still exit normally. In scripts, look for `kirimasim-ams: error` in the log, as the tests do.

### Why does a long run stop with `transient step failed; rollback before retry`?

kirimaspice stops a transient after ITL5 analog steps, 100,000 by default, and prints `Transient analysis exceeded ITL5 limit` just before the bridge's error. Add `.options itl5=<n>` to the netlist, with `n` above the number of analog steps: the `.tran` stop time divided by the step, plus a step for each D/A change, end of a D/A ramp, A/D crossing and source breakpoint ([user manual](USER_MANUAL.md#look-at-speed)).

## Speed

### How fast is it?

The bridge synchronizes with the host at every analog step, or once per tick where the time precision is coarser than the step. In the 2026-12-06 measurements at CI's revisions, callback time per synchronization was 1.4–8.4 µs on macOS arm64 and 3.0–11.6 µs on Linux x86-64, and kirimasim was not slower than Icarus Verilog: for the RC oscillator, 1.39 µs against 1.95 µs on macOS. The 2026-12-03 measurements, at older revisions, had 24.6 µs against 5.8 µs for the same circuit; what caused that gap is not confirmed. The conditions are in the README under [speed on 2026-12-06](../README.md#speed-on-2026-12-06).

### How do I make it faster?

Use as large a `.tran` step as accuracy allows, and do not connect signals the analog side does not need to a D/A ([user manual](USER_MANUAL.md#look-at-speed)). Lookahead to reduce synchronizations is planned in M11 of the extension plan.

### Why is a long run with probes slow on kirimasim?

On kirimasim, a probe write takes longer the longer the run has gone on ([kirimasim#198](https://github.com/kurochan001/kirimasim/issues/198)). On Icarus Verilog the time stays in proportion to the number of synchronizations. Until that issue is fixed, add `+ams_delta` or use fewer probes for long runs on kirimasim. A measurement is in the [user manual](USER_MANUAL.md#look-at-speed).

### Can the analog step be variable?

No. Bridge sessions are fixed-step only. Variable steps will be used once kirimaspice sessions support them (M11 of the extension plan).

## The project

### How does it relate to kirimasim and kirimaspice?

kirimasim is a SystemVerilog simulator and kirimaspice a SPICE simulator, and neither depends on the other. kirimasim-ams connects them as the only component that knows both. This repository implements M3–M5 of kirimaspice's [mixed-signal plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md).

### How will it grow?

The [extension plan](notes/extension-plan.md) lists milestones M6–M16 with their completion criteria.

### Does it use GPL code?

No. Icarus Verilog is only run as an external program in the tests. At run time the plugin loads kirimaspice's shared library, which links SuiteSparse's shared libraries from the system. Of those, KLU and BTF are LGPL-2.1-or-later (kirimaspice's [THIRD_PARTY_NOTICES](https://github.com/kurochan001/kirimaspice/blob/main/THIRD_PARTY_NOTICES.md)).

### What is the license?

Apache License 2.0 with LLVM Exceptions (`Apache-2.0 WITH LLVM-exception`). See [LICENSE](../LICENSE) and its [bilingual reading copies](../LICENSE.md).

### How do I report a problem?

Open a GitHub issue from one of the [issue forms](../.github/ISSUE_TEMPLATE/), and include what the [user manual lists](USER_MANUAL.md#reporting-a-problem). A problem that also occurs in kirimasim without the bridge, or in kirimaspice run alone, belongs to that project. Report a security vulnerability privately as the [security policy](../SECURITY.md) describes, not in an issue.

### May I include commercial simulator output in an issue?

No. Keep it out of issue bodies, comments and attachments: output, logs, screenshots, waveforms and diagnostics of commercial HDL, SPICE and mixed-signal simulators, including anonymized excerpts, summaries and results run by someone else. The same holds for sources, netlists, models and documents distributed with a commercial tool or under a non-disclosure agreement, such as foundry model parameters. Do not run a commercial simulator for a report, and do not ask another contributor to.

Describe the expected behavior in your own words, with a section of the [reference manual](REFERENCE_MANUAL.md), an IEEE 1800-2023 clause or an analytic solution, SystemVerilog and a netlist you wrote yourself and, where it helps, the result of an open-source simulator with its version, such as kirimasim, Icarus Verilog, kirimaspice or ngspice. If such material is posted, do not quote, summarize or use it; ask its author or the maintainers to remove it.

All four issue forms show this policy and require a confirmation before posting, and blank issues are disabled. These controls do not inspect the content, and they do not cover issues opened through the API or the command line, or later comments and attachments.
