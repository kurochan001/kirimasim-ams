# kirimasim-ams extension plan

[日本語](extension-plan.ja.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

This plan was written on 2026-12-05 from kirimasim-ams `2376826`, kirimaspice `60c52d5` and kirimasim `81e6e9f2`. Milestones are numbered from M6, continuing M1–M5 of kirimaspice's [mixed-signal co-simulation plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md).

## Contents

- [Summary](#summary)
- [Where the bridge stands](#where-the-bridge-stands)
- [Direction](#direction)
- [Roadmap](#roadmap)
- [Milestones in detail](#milestones-in-detail)
- [Testing and verification](#testing-and-verification)
- [Risks and open decisions](#risks-and-open-decisions)
- [Next steps](#next-steps)
- [Sources](#sources)

## Summary

kirimasim-ams grows from a bridge that connects one block of ideal elements one bit at a time into a bridge that connects several blocks, transistors included, through hierarchy and vectors as they are, and that can run in regression. The work is in eight milestones, M6–M13.

- M6 (foundation and release 0.1.0) comes first. M7 (wider connections) and M8 (checking transistor circuits) after it widen what the bridge can be used for the most.
- M6–M9 and M12 need nothing outside this repository. M10 and M11 need additions to kirimaspice's API, and M13 needs kirimasim's P5.6, P9, P11 and P13.
- Every feature is done when it agrees with an analytic solution or an independent run, and when kirimasim and Icarus Verilog 13.0 agree.

## Where the bridge stands

kirimasim-ams is a VPI bridge to kirimaspice's transient sessions. Its body is the 518 lines of [`src/bridge.cpp`](../../src/bridge.cpp). It implements M3–M5 of the kirimaspice plan and was verified with kirimasim 0.4.0 and Icarus Verilog 13.0 on 2026-12-03.

### What works today

| Feature | How | Verified result (from the [README](../../README.md)) |
| --- | --- | --- |
| One logic bit → analog node | `dac_bridge` in the netlist | A 3-bit SAR ADC gives all 8 codes |
| Analog node → one logic bit | `adc_bridge` in the netlist | Sine crossings within 1.1 ps of the analytic times |
| `real` → independent DC voltage source | `+ams_drive=<source>:<variable>` | Largest RC response error 3.51 µV |
| Node voltage → `real` | `+ams_probe=<node>:<variable>` and `+ams_delta` | FST values equal the C API's at all 11 committed times |
| Bidirectional GPIO | [`rtl/kirimasim_ams_gpio.sv`](../../rtl/kirimasim_ams_gpio.sv) | Rising edge at 2,687,008 ps (analytic 2,687,006.74 ps) |

The tests are the 11 cases of [`tests/compare.py`](../../tests/compare.py) and the FST readback. CI runs on Ubuntu 24.04 x86-64 and macOS 26 arm64, and Nightly follows the current `main` of kirimasim and kirimaspice.

### Current limits

These limits were confirmed by reading `src/bridge.cpp`, the README and kirimaspice's C API (`transient.h`). The rest of the plan refers to them by number.

| # | Limit | Evidence |
| --- | --- | --- |
| 1 | One run connects one netlist and one scope | `Bridge::instance()` is a single object; `+ams_netlist` and `+ams_scope` are taken once each |
| 2 | Only one-bit objects directly in the scope can be connected | `pin()` rejects `vpiSize != 1`. `sar.sv` splits its vector into `wire b2 = trial[2]` and so on |
| 3 | An A/D output must be a writable variable (`reg`) | `pin()` rejects anything other than `vpiReg` |
| 4 | Only node voltages can be observed | The C API returns `branch_currents`, which the bridge does not use |
| 5 | Only constant independent voltage sources can be driven from a real, and changes are steps | The only drive API used is `kirimaspice_transient_drive_voltage` |
| 6 | `+ams_delta` is one absolute value shared by all probes | There is one `delta` member |
| 7 | The analog side uses fixed steps and synchronizes with the HDL at every step | The README measured 262–8,007 syncs at 5.8–35.9 µs each |
| 8 | Plusargs are the only configuration | The command line grows with every connection |
| 9 | Only R, C and ideal elements have been verified | `tests/*.cir` has no transistors or diodes |
| 10 | No install step, version number or release tag | `CMakeLists.txt` has no `install()` or `VERSION`, and the remote has no tags |
| 11 | Linux and macOS only | The README badges and the CI matrix |
| 12 | Reaching the analog stop time also ends the HDL run | `read_only()` calls `vpi_control(vpiFinish, 0)` at the `.tran` stop time |
| 13 | A mistyped plusarg starting with `+ams_` is ignored, not reported | `start()` checks six fixed names and skips everything else |
| 14 | `+ams_delta` does not accept SPICE scale suffixes such as `250m` | It is read with `std::stod`, and any characters left after the number are an error |
| 15 | The host's exit status can be 0 even after a bridge error | kirimasim handles `vpiFinish` by the rules of `$finish` (the VPI contract), and `$finish` exits with 0 (section 5 of the CLI specification). The tests judge by the diagnostic in the log, not by the exit status |

## Direction

The goal is to connect real mixed-signal circuits without rewriting the testbench, run them fast, and make failures traceable. The work is in eight milestones, M6–M13.

### Goals

- Connections: connect a signal anywhere in the hierarchy, vectors included, and run several analog blocks in one run (limits 1–3, 8).
- Circuits: run circuits with transistors and check them against an independent run (limit 9).
- Quantities: currents, differential voltages and threshold crossings available to the HDL (limits 4–6).
- Speed: fewer synchronizations, with targets set only after measuring (limit 7).
- Operation: installable, versioned, reporting misuse and failures reliably, and connected to regression and debugging tools (limits 10, 13–15).

### Principles kept

The extensions keep the existing design and verification practice.

1. Only the bridge knows both simulators. kirimasim and kirimaspice do not depend on each other.
2. The digital side never goes back in time. The analog side goes back, and only to its last committed point.
3. Results depend only on the inputs: one thread, no wall-clock time.
4. Each feature has a test against an analytic solution or an independent run. kirimasim and Icarus Verilog 13.0 agree to one tick.
5. Host VPI behavior is checked with a small probe before it is relied on. Gaps become kirimasim issues.
6. Performance targets come after measurements, and each measurement records its environment and versions.
7. No GPL or LGPL code is taken in. Icarus Verilog and ngspice are only run as external tools.

### Out of scope

- The Verilog-AMS language, analog behavior written in HDL, and automatic insertion of connect modules by discipline.
- VHDL and commercial simulators.
- Two processes over a socket, and kirimaspice hosting kirimasim. The bridge stays in process through VPI.
- Connecting analog blocks to each other as circuits. Blocks exchange values through HDL signals.

## Roadmap

M6–M9 and M12 need only this repository; M10 and M11 wait for kirimaspice API additions and M13 for kirimasim phases. Work starts with M6, after which M7 and M8 can run in parallel.

```mermaid
flowchart TB
  subgraph bridge["Bridge only"]
    M6["M6 Foundation and 0.1.0"] --> M7["M7 Wider connections"]
    M7 --> M9["M9 Several blocks"]
    M6 --> M8["M8 Record and replay"]
    M7 --> M12["M12 Debug output"]
  end
  subgraph spice["kirimaspice API first"]
    M10["M10 Real drives and events"]
    M11["M11 Fewer synchronizations"]
  end
  subgraph sim["kirimasim phases first"]
    M13["M13 New kirimasim features"]
  end
  M7 --> M10
  M8 --> M11
```

An arrow means "must be finished first". The lower two groups wait for work in other repositories.

| | Milestone | Content | Limits removed | Needs | Size |
| --- | --- | --- | --- | --- | --- |
| M6 | Foundation and release 0.1.0 | Split the bridge so that several can exist; add installation and a version; catch mistyped plusargs, accept scale factors in `+ams_delta`, and investigate the exit status after errors | 10, 13, 14 | Nothing | M |
| M7 | Wider connections | Configuration file, hierarchical names, vectors, current and differential probes, per-probe thresholds | 2, 4, 6, 8, 12 | M6 | L |
| M8 | Record, replay and transistor circuits | Record D/A changes and replay them in standalone kirimaspice and ngspice-47 to compare | 9 | M6 | L |
| M9 | Several analog blocks | Any number of netlist and scope pairs in one run | 1 | M7 | M |
| M10 | Real-valued connections and analog events | Current-source drives, ramped drives, crossing events on any node, parameter overrides | 5 | M7, kirimaspice API additions | L |
| M11 | Fewer synchronizations | Breakdown measurement, multi-step lookahead, variable steps | 7 | M8; variable steps need kirimaspice session support | L |
| M12 | Debug and regression output | Generated probes, a synchronization trace, JSON statistics, failing exit status | 15 | M7 | M |
| M13 | New kirimasim features | Running alongside cocotb, P9 pause, P11 save and restore, P13 waveform viewing | 3 | kirimasim P5.6, P9, P11, P13 | L |

Sizes are S for a day or less, M for a few days and L for a week or more. They are estimates on the same scale as kirimaspice's TODO, not measurements. Limit 11 (operating systems) is in no milestone.

## Milestones in detail

Each milestone pairs its work with its completion criteria. As in M1–M5, the criteria are checks against an analytic solution or an independent run.

### M6: Foundation and release 0.1.0

Before adding features, restructure the bridge so that several can exist, and make it installable at a known version. The split itself does not change behavior. After it, fix the behaviors users are likely to trip over, then release v0.1.0.

Work:

1. Split `src/bridge.cpp` into configuration reading, signal binding, the synchronization procedure and VPI calls. Replace the single `Bridge::instance()` with bridge objects, so that there can be more than one.
2. Make the synchronization procedure testable on its own with a fake VPI: rollback, the time-zero iteration and rounding up to ticks. Run the unit tests with ASan and UBSan too.
3. Add `install()` and a version to CMake. Install the plugin, `rtl/` and the documentation.
4. Add a `+ams_version` plusarg that prints the version.
5. Add a CHANGELOG and a design note on synchronization. Move user-facing examples from `tests/` to `examples/`.
6. Make an unknown plusarg starting with `+ams_` an error (limit 13), with the closest valid name suggested in the message. State in the reference manual and the CHANGELOG that the bridge reserves plusargs starting with `+ams_`.
7. Read `+ams_delta` by kirimaspice's scale factor rule ([NETLIST_CONVENTIONS, rule 1](https://github.com/kurochan001/kirimaspice/blob/main/docs/spec/NETLIST_CONVENTIONS.md#1-scale-factors)) (limit 14). `250m` is 0.25 and `1meg` is 10<sup>6</sup>, and letters after a scale factor are ignored, so `250mV` is also 0.25. kirimaspice's C API has no function that reads numbers, so implement the same rule in the bridge and use NETLIST_CONVENTIONS's examples as its tests. M7's configuration file reads numbers with the same function.
8. Investigate, with a VPI probe on both hosts, the exit status after a bridge error (limit 15). Record the status after `vpi_control(vpiFinish, 1)`, and if a host offers a way to make it non-zero, use it for bridge errors. In kirimasim, `vpi_control(vpiStop)` follows `--stop`, so also look at combining it with `--stop=error`. Icarus Verilog's `vvp` enters interactive mode on `$stop`, so do not use `vpiStop` there. Anything that needs kirimasim's cooperation is agreed in M12.
9. Update the reference manual, the user manual and the FAQ for items 6–8.
10. Tag v0.1.0, with the kirimasim and kirimaspice revisions used for verification in the release notes.

Done when:

- The existing 11 cases and the FST test give the same transition times and the same double values before and after the split.
- Unit tests cover rollback and the time-zero iteration without a host.
- The README examples run with only the plugin installed by `cmake --install`.
- A typo such as `+ams_prob=cap:cap` is an error on both hosts, suggesting the valid name.
- `+ams_delta=250m` and `+ams_delta=250mV` give the same probe values as `+ams_delta=0.25` on both hosts. A value that does not start with a number is still an error.
- For both hosts, the README states the exit status after a bridge error and whether there is a way to make it non-zero.

### M7: Wider connections

Add a configuration file, and connect signals anywhere in the hierarchy, vectors included.

Work:

1. Add a configuration file, `+ams_config=<file>`, holding the netlist, scope, bindings, probes and drives in one place. Keep the existing plusargs, and make it an error to give the same item both ways.
2. Add a binding table that maps netlist digital node names to HDL hierarchical names with bit selects. The limit to objects directly in the scope goes away.
3. Allow whole vectors. D/A inputs read the whole vector and take its bits. How to write an A/D output into one bit of a vector is decided after a VPI probe on both hosts.
4. Add current probes `i(<voltage source>)` and differential probes `v(a,b)`, using the C API's `branch_currents` and `kirimaspice_transient_branch_name`.
5. Give each probe its own `delta`, absolute or relative.
6. Make the behavior at the analog stop time selectable: the current one (the HDL ends too), or holding the last values while the HDL continues.

A draft of the configuration format. The `[block.<name>]` form already accommodates M9's several blocks.

```toml
# ams.toml (draft format)
[block.adc0]
netlist = "sar.cir"
scope   = "top.dut.u_adc"
stop    = "hold"            # default "finish"

[block.adc0.digital]
"b[2:0]" = "top.dut.u_adc.trial[2:0]"
above    = "top.dut.u_adc.cmp_out"

[[block.adc0.probe]]
quantity = "v(vin,dac_out)"
variable = "top.tb.err"
delta    = 1e-3

[[block.adc0.probe]]
quantity = "i(Vin)"
variable = "top.tb.iin"
```

Done when:

- The SAR ADC test gives the same codes 0–7 without splitting the vector into `wire b2 = trial[2]`.
- An RC oscillator connected to signals two levels down the hierarchy gives the same period as today.
- A current probe through a resistor equals V/R, and a differential probe equals the difference of two probes.
- With the hold setting, the HDL runs on to `$finish` after the analog stop time, and probes keep their last values.
- A missing hierarchical name, a width mismatch and a duplicate setting each give a diagnostic.
- All of the above give the same observations in kirimasim and Icarus Verilog 13.0.

### M8: Record, replay and transistor circuits

Circuits with transistors have no analytic solution, so build the way to check them first. Record the D/A changes of a co-simulation, and compare its waveforms with a standalone analog run that applies the same changes as sources.

Work:

1. Add `+ams_record=<file>`, writing committed D/A changes and real drives with their times as a netlist fragment of PWL sources. How to represent Z intervals is decided in the design.
2. Add a script that builds a replay netlist by replacing the bridge elements with the recorded sources.
3. Add three example circuits with MOSFET models that kirimaspice supports: a CMOS inverter, a ring oscillator stopped by a digital enable, and a SAR ADC with a transistor comparator.
4. Improve diagnostics for failed solves: the time, the node and the last D/A change.

Done when:

- For the existing RC circuits (`real_drive`, `gpio`), the replayed standalone run agrees with the co-simulation probes. The tolerance is set after measuring, with its reasoning in the test.
- For the three transistor circuits, A/D transition times agree to one tick between the two hosts.
- The same three circuits are replayed in ngspice-47, and the differences in transition times and voltages are recorded. Pass bounds are set after recording.
- A circuit that does not converge ends with an error that names the time and the node.

### M9: Several analog blocks

Run any number of netlist and scope pairs in one run. kirimaspice sessions share no state (a completion criterion of the plan's M1), so the work is in the bridge alone.

Work:

1. Allow several `[block.<name>]` sections in the configuration file. Each block has its own session, pacing callback and statistics.
2. Allow one netlist to be bound to several scopes, for example the eight channels of an ADC.
3. Iterate at time zero over all blocks together, since one block's A/D can change another's D/A. The limit of 64 counts across all blocks.
4. Fix the order in which blocks committing at the same time are processed to their order in the configuration file, and document it.
5. Add block names to `+ams_stats` and to diagnostics.

Done when:

- Two RC oscillators with different periods run together, each with the same transition times as when run alone.
- One netlist bound to two scopes gives separate responses to separate inputs.
- Block A's A/D output driving block B's D/A through the HDL agrees with the analytic solution.
- A failure in one block stops the run with a diagnostic naming the block.

### M10: Real-valued connections and analog events

M10 needs new functions in kirimaspice's C API. Open one kirimaspice issue per feature, and implement the bridge side after the API lands.

| Bridge feature | kirimaspice API needed | Done when |
| --- | --- | --- |
| Drive an independent current source from a `real` | Setting a current source's value (a current counterpart of `drive_voltage`) | A capacitor charged by a constant current follows I·t/C |
| Ramped drives (a linear change over a given time instead of a step) | A drive taking a target and a transition time, with breakpoints at both ends | A ramp-driven RC agrees with the analytic solution |
| Crossing events on any node, reported to the HDL | Registering a crossing watch and reading the located crossing time | Sine crossing times equal those of the existing `adc_bridge` test |
| Override `.param` values from the configuration file | Parameters given when a session begins | Overriding R changes the RC time constant to the analytic value |

One piece of work does not wait for the API. Add the system functions `$ams_v("node")` and `$ams_i("source")`, which read committed values inside expressions and assertions without declaring probe variables. It is done when both hosts return the same values as probe variables at the same times.

### M11: Fewer synchronizations

Measure the breakdown first, then work in order of effect. In the README's measurements, the same RC oscillator spends 24.6 µs of callback time per sync in kirimasim and 5.8 µs in Icarus, about four times as much. The analog solve is the same in both, so the difference is thought to be on the VPI side; this is a guess and has not been measured.

Work:

1. Break down `+ams_stats` into the analog solve, VPI reads and writes, and callback registration and removal. This can move forward to just after M6.
2. Choose benchmark circuits, including M8's transistor circuits and a long run with more than 100,000 syncs, and record results with their environment and versions.
3. If slow VPI calls are found in kirimasim, open kirimasim issues with reproduction steps.
4. Add multi-step lookahead: advance the analog side tentatively to the first A/D crossing, probe threshold excursion or stop time, and place a pacing callback only there. Make the maximum number of lookahead steps configurable.
5. Ask kirimaspice to make the library's variable step available through the session API. The bridge only receives the error-controlled points.

Lookahead has conditions. Probes without `delta` are written at every point, so lookahead does not help them, and a D/A change in the middle lengthens the interval to solve again.

Done when:

- The measured breakdown is documented, and targets are set after it.
- With lookahead on, every test gives the same digital transitions and the same written probe values, and late writes (`late`) stay at 0.
- Changes in sync counts and run times are recorded for each benchmark circuit.

### M12: Debug and regression output

Add ways to trace why a run failed, and to hand results to kirimasim-regress.

Work:

1. Generate probes: a script that writes, from a netlist, a SystemVerilog module with `real` variables for all or chosen nodes, and the matching configuration file. The host still writes the waveforms.
2. Add a synchronization trace, `+ams_trace=<file>`, one line per commit, rollback and A/D report.
3. Write statistics as JSON as well, in a form kirimasim-regress can aggregate.
4. Report failures reliably (limit 15). kirimasim ends a run stopped by `vpiFinish` with status 0. Propose to kirimasim, as part of P5.6's VPI work, a way for a plugin to report failure so that the run ends with status 1, and to have it recorded in the `--result` file. Choose the way for Icarus Verilog from what M6 found.
5. Add the configuration format and the new diagnostics to the user documentation (the [user manual](../USER_MANUAL.md), the [reference manual](../REFERENCE_MANUAL.md) and the [FAQ](../FAQ.md)).

Done when:

- Generated probes put every node into the FST, with values equal to the C API's (the method of the existing FST test).
- The synchronization trace of one circuit is identical line by line in kirimasim and Icarus, or each differing line has a documented reason.
- A run that ends with a bridge error counts as a failure in kirimasim-regress.

### M13: New kirimasim features

Start each item when the kirimasim phase it needs has landed. In kirimasim's README on 2026-12-05, P9 and P11 are proposed and not approved, and P13 is approved and not started.

| Item | Waits for | Bridge work | Done when |
| --- | --- | --- | --- |
| Running alongside cocotb | Nothing; kirimasim is verified with cocotb 2.1.0 | An example and a test loading a cocotb test and the bridge together | Python moves a D/A-side signal and the probed `real` agrees with the analytic solution |
| A/D writes into nets | P5.6 (part-select and delayed writes to nets) | Allow nets as A/D outputs (limit 3) | A circuit returning to a net without a `reg` gives the same transition times as today |
| Pause and resume | P9 | Keep the analog side still while paused, and check that probes can be read by name | A run paused and resumed gives the same observations as one that was not |
| Save and restore | P11 M5, and a kirimaspice API to save session state | Save and restore session state in VPI save and restart callbacks | A restored run gives the same transition times and voltages as an uninterrupted one |
| Waveform viewing | P13 | A procedure to open a failed case in Surfer with its probes alongside | Digital transitions and analog probes open in one view |

## Testing and verification

Every milestone repeats the verification used for M3. Three things are new: unit tests, record and replay, and performance records.

| Stage | What | Status |
| --- | --- | --- |
| VPI probe | Check each newly used VPI operation on both hosts first, in the form of `tests/probe.c` | Existing |
| Unit tests | Run the synchronization procedure with a fake VPI and check boundary times | New in M6 |
| Analytic checks | Write the formula and the reasoning for the tolerance into each circuit's test | Existing |
| Host comparison | Compare kirimasim and Icarus Verilog 13.0 observations to one tick | Existing |
| Record and replay | Compare a co-simulation with standalone kirimaspice and ngspice-47 runs | New in M8 |
| Misuse diagnostics | Check the expected message for each configuration error | Existing |
| Performance records | Keep `+ams_stats` results in the documentation with environment and versions | Extended in M11 |

CI keeps its two environments (Ubuntu 24.04 x86-64 and macOS 26 arm64). The kirimasim and kirimaspice revisions pinned by CI move with each release, and Nightly catches upstream changes first.

## Risks and open decisions

The largest risk is that M10 and later stall while waiting for other repositories. That is why M6–M9 and M12, which need only the bridge, come first.

### Risks

| Risk | Effect | Response |
| --- | --- | --- |
| Hosts treat bit selects or vectors differently through VPI | M7's vector connections fail on one host | Probe before implementing; open kirimasim issues for differences |
| kirimaspice API additions are late | M10 and M11's variable steps stall | Do M6–M9 and M12 first; open the issues during M6 |
| Lookahead lengthens the intervals solved again | Circuits whose D/A changes often get slower | Make the step limit configurable and report the share of re-solving in the statistics |
| Very short analog steps just before a tick | Storage elements lose their derivatives; today `read_only()` avoids this with a special case | Put boundary times into M6's unit tests |
| kirimasim evaluates parts that VPI touches on its normal path rather than fused | The digital side may run slower (not measured) | Measure whole-run time, not only callback time |
| kirimasim's P9 and P11 are not approved | M13's timing is unknown | Keep M13's items independent and start each when it can |
| Reserving plusargs starting with `+ams_` | A user's own plusargs starting with `+ams_` become errors from M6 | State the reservation in the reference manual and the CHANGELOG, and explain it in the error message |

### Decisions

| | Decision | Options | Recommendation |
| --- | --- | --- | --- |
| E1 | Where this plan lives | kirimasim-ams `docs/notes/`, or an addition to the kirimaspice plan | Decided 2026-12-05: kirimasim-ams `docs/notes/`, English canonical with a Japanese translation |
| E2 | Configuration format | TOML (a parser becomes a new dependency), or a custom line format with no dependency | TOML: it allows comments and matches kirimasim-regress. Check the parser's license and pin its version |
| E3 | Default behavior at the analog stop time | End the HDL too, as now, or hold values and continue | Keep today's default and add a setting |
| E4 | Pass bounds for transistor circuits | Set bounds on the ngspice-47 differences first, or measure first | Measure first |
| E5 | More operating systems and hosts (Windows, Verilator and so on) | Add them, or not now | Not now; the kirimaspice plan also leaves hosts other than kirimasim and Icarus out of scope |
| E6 | How to ask kirimaspice for API | One plan note for all, or one issue per feature | One issue per feature, one row of the M10 table each |
| E7 | Unknown `+ams_` plusargs | Stop with an error, or warn and continue | An error, so that a typo cannot silently run to the end with unintended settings |

## Next steps

The first checkpoint is M6 done and v0.1.0 tagged. In parallel, finish the probes and issues early so that later milestones do not wait.

- [x] Put this plan in `docs/notes/` (2026-12-05)
- [ ] Decide E2–E7
- [ ] Split `src/bridge.cpp` and add unit tests with a fake VPI (M6)
- [ ] Catch unknown `+ams_` plusargs, accept scale factors in `+ams_delta`, and investigate the exit status after errors on both hosts (M6)
- [ ] Add `install()`, a version and a CHANGELOG, and tag v0.1.0 (M6)
- [ ] Add bit-select and vector reads and writes to `tests/probe.c` and check both hosts (preparing M7)
- [ ] Open kirimaspice issues for M10's four APIs and for variable steps in sessions
- [ ] Break down `+ams_stats` and measure the current three circuits (preparing M11)

## Sources

The `main` branches of the three repositories were read on 2026-12-05. The commit read is in parentheses.

- kirimasim-ams (`2376826`): [README](../../README.md), [src/bridge.cpp](../../src/bridge.cpp), [tests/compare.py](../../tests/compare.py), [CI definition](../../.github/workflows/build-test.yml)
- kirimaspice (`60c52d5`): [mixed-signal co-simulation plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md), [MIXED_SIGNAL](https://github.com/kurochan001/kirimaspice/blob/main/docs/MIXED_SIGNAL.md), [transient.h](https://github.com/kurochan001/kirimaspice/blob/main/include/kirimaspice/transient.h), [TODO](https://github.com/kurochan001/kirimaspice/blob/main/TODO.md)
- kirimasim (`81e6e9f2`): [README](https://github.com/kurochan001/kirimasim/blob/main/README.md), [VPI execution scope](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/vpi-execution.md), [P5 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p5-plan.md), [P9 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p9-simulation-control-plan.md), [P11 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p11-checkpoint-triage-plan.md), [P13 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p13-waveform-viewer-plan.md)
