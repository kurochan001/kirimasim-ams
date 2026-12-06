# kirimasim-ams extension plan

[日本語](extension-plan.ja.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

This plan was written on 2026-12-05 from kirimasim-ams `2376826`, kirimaspice `60c52d5` and kirimasim `81e6e9f2`. The FMI milestones M14–M16 were added the same day from kirimasim-ams `5dc9757`, kirimaspice `60c52d5` and kirimasim `ea4c35ed`. Limit 17, M11's work item 6, M12's work item 4 and E19 were added on 2026-12-06 from kirimasim-ams `a727dac` and kirimaspice `60c52d5`. The items on kirimasim-fmi, the series' importer, were added on 2026-12-06 from kirimasim-ams `bb9722b`. Milestones are numbered from M6, continuing M1–M5 of kirimaspice's [mixed-signal co-simulation plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md).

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

kirimasim-ams grows from a bridge that connects one block of ideal elements one bit at a time into a bridge that, from global settings in TOML alone, replaces SystemVerilog modules with SPICE subcircuits, connects them automatically, and runs several blocks, transistors included, in regression. It also packages analog blocks, digital designs and mixed-signal blocks as FMI 3 FMUs that other simulation tools can run. The work is in eleven milestones, M6–M16.

- M6 (foundation and release 0.1.0) comes first. M7 (module replacement and automatic connection) and M8 (checking transistor circuits) after it widen what the bridge can be used for the most.
- M14–M16 package an analog block, a digital design and a mixed-signal block as FMI 3 Co-Simulation FMUs, one kind per milestone.
- M6–M9, M12 and M14–M16 need nothing outside this repository. M10 and M11 need additions to kirimaspice's API, and M13 needs kirimasim's P5.6, P9, P11 and P13.
- Every feature is done when it agrees with an analytic solution or an independent run, and when kirimasim and Icarus Verilog 13.0 agree. An FMU must also give the same results in two importers, the tools that load and run FMUs.

## Where the bridge stands

kirimasim-ams is a VPI bridge to kirimaspice's transient sessions. Its body is the 611 lines of [`src/bridge.cpp`](../../src/bridge.cpp). It implements M3–M5 of the kirimaspice plan and was verified with kirimasim 0.5.0 and Icarus Verilog 13.0 on 2026-12-05.

### What works today

| Feature | How | Verified result (from the [README](../../README.md)) |
| --- | --- | --- |
| One logic bit → analog node | `dac_bridge` in the netlist | A 3-bit SAR ADC gives all 8 codes |
| Analog node → one logic bit | `adc_bridge` in the netlist | Sine crossings within 1.1 ps of the analytic times |
| `real` → independent DC voltage source | `+ams_drive=<source>:<variable>` | Largest RC response error 3.51 µV |
| Node voltage → `real` | `+ams_probe=<node>:<variable>` and `+ams_delta` | FST values equal the C API's at the operating point and all ten committed times |
| Bidirectional GPIO | [`rtl/kirimasim_ams_gpio.sv`](../../rtl/kirimasim_ams_gpio.sv) | Rising edge at 2,687,008 ps (analytic 2,687,006.74 ps) |

The tests are the 19 cases of [`tests/compare.py`](../../tests/compare.py) and the FST readback. CI builds and runs them on Ubuntu 24.04 x86-64 and macOS 26 arm64 at pinned revisions (kirimasim `v0.5.0`, `ec31382c`, and kirimaspice `60c52d5`), and checks the documents' links and the formatting of the C and C++ sources (clang-format 23.1.5). Nightly follows the current `main` of kirimasim and kirimaspice.

### Current limits

These limits were confirmed by reading `src/bridge.cpp`, the README and kirimaspice's C API (`transient.h`). The rest of the plan refers to them by number.

| # | Limit | Evidence |
| --- | --- | --- |
| 1 | One run connects one netlist and one scope | `Bridge::instance()` is a single object; `+ams_netlist` and `+ams_scope` are taken once each |
| 2 | Only one-bit objects directly in the scope can be connected | `pin()` rejects `vpiSize != 1`. `sar.sv` splits its vector into `wire b2 = trial[2]` and so on |
| 3 | An A/D output must be a writable variable (`reg`) | `pin()` rejects anything other than `vpiReg` |
| 4 | Only node voltages can be observed | The C API returns `branch_currents`, which the bridge does not use |
| 5 | Only constant independent voltage sources can be driven from a real, and changes are steps | The only API the bridge drives a source from a `real` with is `kirimaspice_transient_drive_voltage`; `kirimaspice_transient_drive` sets the D/A inputs |
| 6 | `+ams_delta` is one absolute value shared by all probes | There is one `delta` member |
| 7 | The analog side uses fixed steps and synchronizes with the HDL at every step | The README measured 262–8,007 syncs at 1.4–8.4 µs each on macOS arm64 and 3.0–11.6 µs on Linux x86-64 (2026-12-06) |
| 8 | Plusargs are the only configuration | The command line grows with every connection |
| 9 | Only R, C and ideal elements have been verified | `tests/*.cir` has no transistors or diodes |
| 10 | No install step, version number or release tag | `CMakeLists.txt` has no `install()` or `VERSION`, and the remote has no tags |
| 11 | Linux and macOS only | The README badges and the CI matrix |
| 12 | Reaching the analog stop time also ends the HDL run | `read_only()` calls `vpi_control(vpiFinish, 0)` at the `.tran` stop time |
| 13 | A mistyped plusarg starting with `+ams_` is ignored, not reported | `start()` checks six fixed names and skips everything else |
| 14 | Removed on 2026-12-05: `+ams_delta` did not accept SPICE scale suffixes such as `250m` | It was read with `std::stod`, and any characters left after the number were an error. M6's work item 7 now reads it by kirimaspice's scale factor rule |
| 15 | The host's exit status can be 0 even after a bridge error | kirimasim handles `vpiFinish` by the rules of `$finish` (the VPI contract), and `$finish` exits with 0 (section 5 of the CLI specification). The tests judge by the diagnostic in the log, not by the exit status |
| 16 | Only an HDL host can run a block through VPI. Tools that import FMUs cannot use it | The plugin's only entry point is `vlog_startup_routines`, and there is no FMI interface |
| 17 | An A/D output that chatters is not reported | The bridge writes every A/D change that the session reports, and counts only late writes (`late`). If the input of a comparator without hysteresis stays at its threshold, the output can change at every point without notice |

## Direction

The goal is to connect real mixed-signal circuits without rewriting the testbench, run them fast, and make failures traceable. The work is in eleven milestones, M6–M16.

### Goals

- Connections: from global settings in TOML alone, replace a SystemVerilog module with a SPICE subcircuit and connect its ports automatically, with no per-signal declarations; run several analog blocks in one run (limits 1–3, 8).
- Circuits: run circuits with transistors and check them against an independent run (limit 9).
- Quantities: currents, differential voltages and threshold crossings available to the HDL (limits 4–6).
- Speed: fewer synchronizations, with targets set only after measuring (limit 7).
- Operation: installable, versioned, reporting misuse and failures reliably, and connected to regression and debugging tools (limits 10, 12–15, 17).
- Other tools: run an analog block, a digital design or a mixed-signal block from any tool that imports FMI 3 Co-Simulation FMUs (limit 16). [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi), the importer of the kirimasim series, is to run the FMUs of M14–M16 together with other FMUs.

### Principles kept

The extensions keep the existing design and verification practice.

1. Only the bridge knows both simulators. kirimasim and kirimaspice do not depend on each other.
2. The digital side never goes back in time. The analog side goes back, and only to its last committed point.
3. Results depend only on the inputs: one thread, no wall-clock time.
4. Each feature has a test against an analytic solution or an independent run. kirimasim and Icarus Verilog 13.0 agree to one tick.
5. Host VPI behavior is checked with a small probe before it is relied on. Gaps become kirimasim issues.
6. Performance targets come after measurements, and each measurement records its environment and versions.
7. No GPL or LGPL code is taken in. Icarus Verilog and ngspice are only run as external tools, and so will be OMSimulator (AGPL-3.0 or OSMC-PL 1.8), which CI is to run as a third importer from M14 (E18). FMUs carry the shared libraries that kirimaspice links, the LGPL ones included, unchanged and with their license texts. They never carry Icarus Verilog (E16).
8. Users write only global settings. Connections decided automatically are checked in both directions before the run and kept in a readable form.

### Out of scope

- The Verilog-AMS language, analog behavior written in HDL, and automatic insertion of connect modules by discipline. Boundary elements are inserted from TOML rules and port directions instead of disciplines (M7).
- VHDL and commercial simulators.
- Two processes over a socket, and kirimaspice hosting kirimasim. The bridge stays in process through VPI. The FMUs of M15 and M16 run the HDL host as a child process of the importer. kirimasim and kirimaspice still meet only through the bridge, in that one process.
- Connecting analog blocks to each other as circuits. Blocks exchange values through HDL signals.
- FMI Model Exchange, Scheduled Execution, clocks, FMI 2, FMI's layered standards (FMI-LS-BUS, FMI-LS-XCP, FMI-LS-STRUCT and so on), and loading FMUs into an HDL run (E12, E13).
  - Reconsider FMI-LS-STRUCT when an FMU is to expose parameters shaped as tables. Two examples: kirimaspice gains an element characterized by a table, or M10's parameter overrides become FMU parameters that an importer can tune. Its 1.0.0 (2026-11-24) defines only sampled maps (lookup tables).
- Running FMUs in other processes or on other machines, and coupling several FMUs. That is the work of importers, such as kirimasim-fmi, not of this repository.

## Roadmap

M6–M9, M12 and M14–M16 need only this repository. M10 and M11 wait for kirimaspice API additions, and M13 waits for kirimasim phases. Work starts with M6. After it, M7 and M8 can run in parallel, and after M7, so can M14 and M15.

```mermaid
flowchart TB
  subgraph bridge["Bridge only"]
    M6["M6 Foundation and 0.1.0"] --> M7["M7 Replacement and auto-connection"]
    M7 --> M9["M9 Several blocks"]
    M6 --> M8["M8 Record and replay"]
    M7 --> M12["M12 Debug output"]
    M7 --> M14["M14 Analog FMU"]
    M7 --> M15["M15 Digital FMU"]
    M14 --> M16["M16 Mixed-signal FMU"]
    M15 --> M16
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
| M7 | Module replacement and automatic connection | Replace a SystemVerilog module with a SPICE subcircuit from global TOML settings alone and connect its ports automatically; current and differential probes, per-quantity thresholds, behavior at the stop time | 2, 3, 4, 6, 8, 12 | M6 | L |
| M8 | Record, replay and transistor circuits | Record D/A changes and replay them in standalone kirimaspice and ngspice-47 to compare | 9 | M6 | L |
| M9 | Several analog blocks | Several modules, and several instances of one module, each instance in its own session | 1 | M7 | M |
| M10 | Real-valued connections and analog events | Current-source drives, ramped drives, crossing events on any node, parameter overrides | 5 | M7, kirimaspice API additions | L |
| M11 | Fewer synchronizations | Breakdown measurement, multi-step lookahead, variable steps, a faster search for A/D crossings | 7 | M8; variable steps need kirimaspice session support, and the crossing search a kirimaspice change | L |
| M12 | Debug and regression output | A synchronization trace, JSON statistics, failing exit status, a warning for a chattering A/D | 15, 17 | M7 | M |
| M13 | New kirimasim features | Running alongside cocotb, P9 pause, P11 save and restore, P13 waveform viewing | 3 (manual connection) | kirimasim P5.6, P9, P11, P13 | L |
| M14 | Analog FMU (FMI 3) | Package a module replaced in M7 as an FMI 3 Co-Simulation FMU that runs its subcircuit in kirimaspice, in process. Build the parts the three FMUs share: variable rules, `modelDescription.xml`, packaging, and tests in two importers | 16 (analog blocks) | M7 | L |
| M15 | Digital FMU (FMI 3) | Package a SystemVerilog design as an FMU that runs kirimasim in a child process through a VPI plugin | 16 (digital designs) | M7 | L |
| M16 | Mixed-signal FMU (FMI 3) | Package a design with replaced modules as one FMU that runs kirimasim, the bridge and kirimaspice. D/A and A/D inside it keep the bridge's timing | 16 | M14, M15 | M |

Sizes are S for a day or less, M for a few days and L for a week or more. They are estimates on the same scale as kirimaspice's TODO, not measurements. Limit 11 (operating systems) is in no milestone, and FMUs are built for the same two platforms (E17).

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
7. Read `+ams_delta` by kirimaspice's scale factor rule ([NETLIST_CONVENTIONS, rule 1](https://github.com/kurochan001/kirimaspice/blob/main/docs/spec/NETLIST_CONVENTIONS.md#1-scale-factors)) (limit 14). `250m` is 0.25 and `1meg` is 10<sup>6</sup>, and letters after a scale factor are ignored, so `250mV` is also 0.25. kirimaspice's C API has no function that reads numbers, so implement the same rule in the bridge and use NETLIST_CONVENTIONS's examples as its tests. M7's configuration file reads numbers with the same function. Done on 2026-12-05: the `+ams_delta` check of `tests/compare.py` runs those examples in both hosts.
8. Investigate, with a VPI probe on both hosts, the exit status after a bridge error (limit 15). Record the status after `vpi_control(vpiFinish, 1)`, and if a host offers a way to make it non-zero, use it for bridge errors. In kirimasim, `vpi_control(vpiStop)` follows `--stop`, so also look at combining it with `--stop=error`. Icarus Verilog's `vvp` enters interactive mode on `$stop`, so do not use `vpiStop` there. Anything that needs kirimasim's cooperation is agreed in M12.
9. Update the reference manual, the user manual and the FAQ for items 6–8.
10. Tag v0.1.0, with the kirimasim and kirimaspice revisions used for verification in the release notes.

Done when:

- The existing 19 cases and the FST test give the same transition times and the same double values before and after the split.
- Unit tests cover rollback and the time-zero iteration without a host.
- The README examples run with only the plugin installed by `cmake --install`.
- A typo such as `+ams_prob=cap:cap` is an error on both hosts, suggesting the valid name.
- `+ams_delta=250m` and `+ams_delta=250mV` give the same probe values as `+ams_delta=0.25` on both hosts. A value that does not start with a number is still an error.
- For both hosts, the README states the exit status after a bridge error and whether there is a way to make it non-zero.

### M7: Module replacement and automatic connection

From global settings written in TOML alone, replace a SystemVerilog module with a SPICE subcircuit and connect its ports automatically. Users write no per-signal declarations. The automatic decisions are gathered in a generator, and the bridge at run time keeps its current mechanism (matching names inside a scope). The generated files are themselves the list of resolved connections, so they can be read and checked.

```mermaid
flowchart LR
  T["ams.toml<br/>global settings"] --> G["Generator"]
  S["Original SV module<br/>(ports only)"] --> G
  N["User's netlist<br/>(subcircuit)"] --> G
  G --> SH["Shell SV module"]
  G --> W["Wrapper netlist"]
  SH --> H["Host<br/>kirimasim, Icarus"]
  W --> B["Bridge"]
  T --> B
  B <--> H
```

Users give the host the shell in place of the original module's file and run with `+ams_config=ams.toml`. With generation in the build, it is redone automatically every time.

Work:

1. Add a TOML configuration file and `+ams_config=<file>` (E2). It holds only global settings: how to read the original module, which modules to replace, the netlist and subcircuit, supplies, boundary element rules, quantities to record, and behavior at the stop time. Keep the existing plusargs and the manual connection with `A` elements written in the netlist (E11), and make it an error to give the same item both ways.
2. Add a generator (`tools/kirimasim-ams-gen`). It reads the TOML, the original SystemVerilog module and the subcircuit, and writes a shell SystemVerilog module and a wrapper netlist. It reads the original module's ports with pyslang (E8).
3. Generate the shell. The shell has the original module's name, parameters and ports, and only its body is generated: a `wire` per input port bit (D/A inputs), a `reg` and a continuous assignment per output port bit (A/D outputs), `real` variables for recording, and a marker variable for finding the instance. Generated names carry a reserved prefix. Every variable in the shell (the marker and recorded `real`s) gets an initializer, and real input ports are declared `input var real`, because Icarus Verilog removes variables with neither an initializer nor a reference, and cannot pass an `input real` without `var` on to a lower module ([probe record](m7-shell-probe.md)).
4. Generate the wrapper netlist. It `.include`s the user's netlist, places the subcircuit, and adds an `A` element and `.model` per port, voltage sources for supplies, and voltage sources for `real` ports. The user's subcircuit has no `A` elements. To change the boundary element rules for particular ports, write overrides under `[connect.ports.<port>]` (optional).
5. Match ports to pins by name, ignoring case, expanding vectors by the per-bit pin naming rule (E9). The port direction chooses the boundary element:
    - `input` → D/A
    - `output` → A/D
    - `input real` → an independent voltage source driving the pin
    - `output real` → a probe of the pin voltage
    - `inout` → connected in the GPIO helper's form, only when the TOML names the input port used as its output enable

    A pin matching no port is tied to a supply voltage if the TOML lists it as a supply, and is an error otherwise.
6. The bridge finds the instance holding the marker variable in the design and connects it as its scope, by the current mechanism. The VPI operations this uses (iterating modules and listing variables) are ones the bridge already uses on both hosts. In M7 one instance is replaced; two or more found is an error (several come in M9).
7. List the quantities to record under `[record]`: node voltages `v(n)`, all nodes `v(*)`, differential `v(a,b)` and voltage source currents `i(V)`, each with its own `delta` (absolute or relative). The shell gets a `real` for each, which goes into the host's waveform file. Currents use the C API's `branch_currents`.
8. Make the behavior at the stop time selectable under `[run]` (E3): the current one (the HDL ends too), or holding the last values while the HDL continues.
9. Check and list. The generator checks port and pin names, directions and widths in both directions and stops after listing every mismatch. It writes the resolved table as a comment at the top of the shell. The shell and the wrapper netlist embed a hash of the contents of the files they were generated from; at run time the bridge compares it with the current files and, if they are stale, stops with an error asking for regeneration.
10. Document the TOML format and the generator's use in the user manual and the reference manual.

A draft of the configuration format:

```toml
# ams.toml (draft format)
[sv]                          # how the generator reads the original module
files   = ["rtl/sar_adc.sv"]
include = ["rtl/include"]

[analog.sar_adc]              # the SystemVerilog module to replace
netlist = "spice/sar_adc.cir" # the user's netlist (no A elements)
subckt  = "sar_adc"
supply  = { vdd = 1.8, vss = 0.0 }
inout   = { pad = "pad_oe" }  # an inout port and the input port enabling its output

[connect]                     # rules for the inserted D/A and A/D
out_low  = 0.0
out_high = 1.8
in_low   = 0.54
in_high  = 1.26
t_rise   = 100e-12
t_fall   = 100e-12

[record]
quantities = ["v(vin)", "v(vin,dac_out)", "i(vdd)"]
delta      = 1e-3

[run]
stop = "hold"                 # default "finish"
```

A draft of a generated shell, for an original module `module sar_adc(input wire [2:0] trial, output wire above);`:

```systemverilog
// Generated shell (draft format)
module sar_adc(input wire [2:0] trial, output wire above);
  reg ams__cell = 0;                 // the marker the bridge looks for
  wire ams__trial_2 = trial[2];      // D/A inputs, one per bit
  wire ams__trial_1 = trial[1];
  wire ams__trial_0 = trial[0];
  reg  ams__above;                   // A/D output
  assign above = ams__above;
  real ams__v_vin = 0.0;             // recorded for [record] (needs an initializer)
endmodule
```

Done when:

- From a subcircuit made by removing the `A` elements from today's `tests/sar.cir`, plus a TOML file, a SAR ADC module placed down the hierarchy gives the same codes 0–7 on both hosts.
- An RC oscillator module replaced at an instance two levels down gives the same period as today.
- `input real` and `output real` ports give the same RC response as today's `real_drive`.
- An `inout` port gives the same release time as today's `gpio`, 2,687,008 ps.
- A current probe equals V/R, a differential probe equals the difference of two voltages, and `[record]` values equal the C API's at the same times (the method of the existing FST test).
- With the hold setting, the HDL runs on to `$finish` after the analog stop time, and probes keep their last values.
- Name, direction and width mismatches, a setting given both in TOML and as a plusarg, and stale generated files each give an error with a list.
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

Run any number of replaced modules and their instances in one run. kirimaspice sessions share no state (a completion criterion of the plan's M1), so the work is in the bridge alone.

Work:

1. Allow several `[analog.<module>]` sections in the TOML.
2. Run several instances of one module, such as the eight channels of an ADC. Each instance has its own session, pacing callback and statistics (E10).
3. Iterate at time zero over all instances together, since one instance's A/D can change another's D/A. The limit of 64 counts across all instances.
4. Fix the order in which instances committing at the same time are processed to the order of their hierarchical names, and document it. The order of module iteration differs between hosts ([probe record](m7-shell-probe.md)).
5. Add instance hierarchical names to `+ams_stats` and to diagnostics.

Done when:

- Two RC oscillators with different periods run together, each with the same transition times as when run alone.
- Two instances of one module give separate responses to separate inputs.
- Instance A's A/D output driving instance B's D/A through the HDL agrees with the analytic solution.
- A failure in one instance stops the run with a diagnostic naming its hierarchical name.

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

Measure the breakdown first, then work in order of effect. On 2026-12-03 the README measured 24.6 µs of callback time per sync in kirimasim and 5.8 µs in Icarus for the same RC oscillator. Measured again on 2026-12-06 at CI's revisions, it took 1.39 µs and 1.95 µs on macOS arm64 and 3.15 µs and 3.02 µs on Linux x86-64, so neither host is much slower now. On the same Mac, kirimasim 0.4.0 took about as long as 0.5.0, so the gap of 2026-12-03 did not come from the change between them; its cause is not confirmed. How the time divides between the analog solve and the VPI calls has not been measured.

Work:

1. Break down `+ams_stats` into the analog solve, VPI reads and writes, and callback registration and removal. This can move forward to just after M6.
2. Choose benchmark circuits, including M8's transistor circuits and a long run with more than 100,000 syncs, and record results with their environment and versions.
3. If slow VPI calls are found in kirimasim, open kirimasim issues with reproduction steps.
4. Add multi-step lookahead: advance the analog side tentatively to the first A/D crossing, probe threshold excursion or stop time, and place a pacing callback only there. Make the maximum number of lookahead steps configurable.
5. Ask kirimaspice to make the library's variable step available through the session API. The bridge only receives the error-controlled points.
6. If the breakdown shows that the search for A/D crossings takes a large share, ask kirimaspice to search by a bracketing method that interpolates, such as the Illinois variant of regula falsi, in place of bisection. Each bisection step solves the whole circuit again from the start of the analog step, so a 4 ns step and a `cross_tol` of 0.1 ps take ⌈log₂(4 ns / 0.1 ps)⌉ = 16 solves per crossing, and one more when the last midpoint falls before the crossing; this is counted from the code, not measured. The bracket is kept, so the result stays within `cross_tol`, but the located time moves inside it and double values can change.

Lookahead has conditions. Probes without `delta` are written at every point, so lookahead does not help them, and a D/A change in the middle lengthens the interval to solve again.

Done when:

- The measured breakdown is documented, and targets are set after it.
- With lookahead on, every test gives the same digital transitions and the same written probe values, and late writes (`late`) stay at 0.
- Changes in sync counts and run times are recorded for each benchmark circuit.
- If the crossing search changes, the A/D transition times of every case are unchanged, or each change is recorded with its reason, and the solves per crossing are recorded before and after.

### M12: Debug and regression output

Add ways to trace why a run failed, and to hand results to kirimasim-regress. Generated probes are now part of M7's `[record]` and shell.

Work:

1. Add a synchronization trace, `+ams_trace=<file>`, one line per commit, rollback and A/D report.
2. Write statistics as JSON as well, in a form kirimasim-regress can aggregate.
3. Report failures reliably (limit 15). kirimasim ends a run stopped by `vpiFinish` with status 0. Propose to kirimasim, as part of P5.6's VPI work, a way for a plugin to report failure so that the run ends with status 1, and to have it recorded in the `--result` file. Choose the way for Icarus Verilog from what M6 found.
4. Warn about an A/D that chatters (limit 17, E19). When one A/D output changes at N consecutive committed points, print a warning that names the element, its node and its thresholds, and suggests hysteresis (`in_low` above `in_high`). Count the warnings in `+ams_stats`.
5. Add the new output formats and diagnostics to the user documentation (the [user manual](../USER_MANUAL.md), the [reference manual](../REFERENCE_MANUAL.md) and the [FAQ](../FAQ.md)).

Done when:

- The synchronization trace of one circuit is identical line by line in kirimasim and Icarus, or each differing line has a documented reason.
- A run that ends with a bridge error counts as a failure in kirimasim-regress.
- A comparator without hysteresis whose input crosses its threshold at every step warns at the same tick in both hosts. With hysteresis it does not warn, and no existing case warns.

### M13: New kirimasim features

Start each item when the kirimasim phase it needs has landed. In kirimasim's README on 2026-12-05, P9 and P11 are proposed and not approved, and P13 is approved and not started.

| Item | Waits for | Bridge work | Done when |
| --- | --- | --- | --- |
| Running alongside cocotb | Nothing; kirimasim is verified with cocotb 2.1.0 | An example and a test loading a cocotb test and the bridge together | Python moves a D/A-side signal and the probed `real` agrees with the analytic solution |
| A/D writes into nets | P5.6 (part-select and delayed writes to nets) | Allow nets as A/D outputs in manual connection (limit 3; not needed with M7's shells) | A circuit returning to a net without a `reg` gives the same transition times as today |
| Pause and resume | P9 | Keep the analog side still while paused, and check that probes can be read by name | A run paused and resumed gives the same observations as one that was not |
| Save and restore | P11 M5, and a kirimaspice API to save session state | Save and restore session state in VPI save and restart callbacks | A restored run gives the same transition times and voltages as an uninterrupted one |
| Waveform viewing | P13 | A procedure to open a failed case in Surfer with its probes alongside | Digital transitions and analog probes open in one view |

### FMUs: what M14–M16 share

M14–M16 package three kinds of blocks as FMI 3 FMUs (Functional Mock-up Units). Then not only HDL simulators but also tools that import FMUs, called importers, can run them. The FMUs follow the latest release of FMI 3, 3.0.2 (2024-11-27), and its maintenance releases as they come (E12).

Every FMU is a Co-Simulation FMU (E13). kirimaspice integrates on its own and the HDL is event driven, so neither fits Model Exchange.

| FMU | Runs | Variables from | Process | Milestone |
| --- | --- | --- | --- | --- |
| Analog | kirimaspice, from the FMU's library | The ports and `[record]` quantities of a module replaced in M7 | The importer's | M14 |
| Digital | kirimasim, with a VPI plugin of this repository | The ports of the design's top module | A child process | M15 |
| Mixed-signal | kirimasim, with that plugin, the bridge and kirimaspice | The ports of the top module, with modules inside it replaced as in M7 | A child process | M16 |

kirimasim-fmi, the importer of the kirimasim series, is to run these FMUs together with other FMUs; its [plan](https://github.com/kurochan001/kirimasim-fmi/blob/main/docs/notes/plan.md) gives the milestones. Two points follow for this repository:

- Whether an FMU passes is decided with FMPy and fmusim (part 6 below), never with kirimasim-fmi: tools by the same author checking each other would not be an independent check.
- These FMUs declare `canGetAndSetFMUState="false"` (part 3 below), so an importer that couples several FMUs cannot roll them back to align their events exactly. When two or more of the coupled FMUs might return early, an event can reach another FMU up to one communication step late (E20).

The three share the following parts. They are built in M14 and reused in M15 and M16.

1. An `[fmu]` section in the TOML, and a generator command that writes `modelDescription.xml` and the FMU archive.
2. Rules that make ports into FMU variables. The generator writes the resolved table into the FMU's documentation.

    | Port | FMU variable | Causality |
    | --- | --- | --- |
    | One-bit `input` or `output` | `Boolean` (E14) | input or output |
    | Vector `input` or `output` of up to 64 bits | An integer type of matching width and signedness (E14) | input or output |
    | `input real` or `output real` | `Float64` | input or output |
    | `[record]` quantity | `Float64` | output |
    | `inout`, in the analog FMU only | A `Boolean` input for the driven value and a `Boolean` output for the sensed value. The input port named in the TOML enables the drive, as in M7 | input and output |

    An FMI variable has one direction, so an `inout` port of the top module in M15 or M16 is an error at generation.
3. Capabilities declared in `modelDescription.xml`:

    | Attribute of `<CoSimulation>` | Value | Reason |
    | --- | --- | --- |
    | `canHandleVariableCommunicationStepSize` | `true` | The importer can place communication points at its own events |
    | `mightReturnEarlyFromDoStep` | `true` | An output change inside a step is reported at its own time (early return) |
    | `hasEventMode` | `true` | The importer can handle that change at the same time, in Event Mode |
    | `canGetAndSetFMUState` | `false` | It needs state saving: a kirimaspice API for the analog side and kirimasim's P11 for the digital side, as for M13's save and restore |
    | `canBeInstantiatedOnlyOncePerProcess` | `false` | Each instance has its own session or child process |
    | `needsExecutionTool` | `false` | The FMU carries kirimasim and the libraries it needs (E16) |

4. The archive holds:
    - `modelDescription.xml`
    - binaries for `x86_64-linux` and `aarch64-darwin` (E17)
    - in `resources/`, the netlists, the generated files, the design sources and the TOML
    - in `documentation/licenses/`, the license texts of kirimasim-ams, kirimaspice, kirimasim and every bundled library. FMI 3 defines this directory for them.
5. Diagnostics from kirimaspice, kirimasim and the bridge go to the importer through `logMessage`. A failure returns `fmi3Error`, with the diagnostic in the log.
6. Tests run every FMU in two independent importers, FMPy and fmusim (both BSD-2-Clause), with early return and Event Mode each on and off. The two importers must agree, as the two HDL hosts must for the bridge. `modelDescription.xml` is checked against the XML schema of FMI 3.0.2. OpenModelica's OMSimulator runs the same cases as a third importer, but its results are only recorded and do not decide pass or fail, because OpenModelica lists its FMI 3.0.2 support as experimental (E18).

### M14: Analog FMU

Package a module replaced in M7 as an FMU. The FMU's own library runs the module's subcircuit in kirimaspice. There is no HDL host: the importer sets the D/A inputs and real drives, and reads the A/D outputs and the recorded quantities. Times are exact, with no ticks.

Work:

1. Build the shared parts listed above.
2. Implement the Co-Simulation functions of FMI 3 on kirimaspice's session API (`transient.h`):
    - `fmi3ExitInitializationMode` begins the session with `kirimaspice_transient_begin_file_configured`. It passes the inputs set in Initialization Mode, so that the operating point sees them.
    - `fmi3DoStep` first applies the inputs set at the communication point, with `drive` and `drive_voltage`. Then it repeats `advance` and `commit` to the end of the step.
3. Report A/D changes at their own times. A change takes effect at the crossing time plus the transport delay, which may fall in a later step.
    - Advance no further than the earliest pending change. When a step passes it, roll back, advance to that time and commit. Then return early, with that time as `lastSuccessfulTime`.
    - When the importer does not allow early return, the step runs to its end and the change appears there. The FMU logs that the change's time moved.
4. A step beyond the `.tran` stop time ends with `terminateSimulation`. With `[run] stop = "hold"`, the last values are held instead (E3).
5. `fmi3Reset` ends the session and goes back to the state after instantiation.
6. Link the library with `libkirimaspice_c`. The FMU carries it and SuiteSparse's shared libraries in `binaries/<platform>/`, where they are found through `$ORIGIN` or `@loader_path` (E16).
7. Add to the user manual and the reference manual how to make and use the FMU, and its variable rules.
8. Add OMSimulator to CI as a third importer (E18). Do not install it through pip: fetch its pinned archive with certificate checks on, check the archive's SHA-256 and cache it. Run the same cases in a separate job that holds no secrets, and record the results and any differences from FMPy and fmusim without failing the build.
9. Make the FMUs that CI builds usable outside this repository:
    - Keep the FMUs built by CI on `main` as workflow artifacts, one per platform, and attach them to the release of each tag. Give each a SHA-256.
    - Write the commits or versions of kirimasim-ams, kirimaspice and kirimasim that went into an FMU in `generationTool` and `version` of its `modelDescription.xml`, or in its `documentation/`.

Done when:

- The FMU's `modelDescription.xml` passes the schema of FMI 3.0.2, and the FMU runs in FMPy and fmusim on both CI platforms.
- A step in a `Float64` input gives the RC response of today's `real_drive`, within that test's tolerance.
- Sine crossings, reported by early return, agree with the analytic times within the tolerance of today's `adc_bridge` test.
- The same D/A changes give the same node voltages at the same times, whether the importer applies them or the bridge does in an HDL run.
- FMPy and fmusim give the same outputs at the same times, with early return and Event Mode each on and off. With early return on, every A/D change is reported at its own time.
- Two instances in one importer process give separate responses to separate inputs.
- The FMU runs on a CI runner where SuiteSparse is not installed.
- An FMU taken from CI's artifacts runs in FMPy and fmusim.
- OMSimulator's results for the same cases are recorded with its version, whether or not they agree with FMPy and fmusim: on Linux, and on macOS once an archive of the pinned version exists for it (E18).

### M15: Digital FMU

Package a SystemVerilog design as an FMU that runs kirimasim. kirimasim is an executable and has no library to embed yet. Library export is in its P6, and that specification has only headings so far.

So the FMU's library starts kirimasim as a child process, with a VPI plugin of this repository, and the two exchange requests over a pipe (E15). The child answers one request at a time, so results still depend only on the inputs (principle 3).

Work:

1. Before relying on the host, check two things with a VPI probe on both hosts (principle 5):
    - A callback can block while it waits for a request.
    - When a value written after stopping at the end of a time slot takes effect. VPI allows no writes in the read-only region, so an input set at an early-return point may take effect one tick later at the earliest.

    Fix the rule from the result and document it.
2. Add the VPI plugin:
    - At start, it finds the top module's ports. Then it answers requests: set inputs, run to a time, read outputs.
    - It runs to the end of a step with `cbAfterDelay`, and watches the outputs with `cbValueChange`.
    - An output change before the end stops the run at the end of that time slot (`cbReadOnlySynch`). The plugin answers with an early return at that time.
3. Add the FMU library:
    - `fmi3InstantiateCoSimulation` starts `kirimasim` from `binaries/<platform>/`, with the design in `resources/`.
    - `fmi3Terminate` ends the run, and `fmi3FreeInstance` waits for the child.
    - The plugin ends kirimasim when the pipe closes, so no child outlives its importer.
4. Communication points become ticks of the design's time precision, rounded up. The FMU logs a point that is not on a tick. Early-return times are ticks.
5. `$finish` ends the FMU's run with `terminateSimulation`. A design that does not compile fails `fmi3InstantiateCoSimulation`, with kirimasim's diagnostic in the log.
6. Add a setting, used only by the tests, that runs the same design and plugin on Icarus Verilog 13.0. Icarus Verilog is never put in an FMU (E16).
7. When kirimasim's P9 lands, consider replacing the plugin and the pipe with P9's control protocol (E15). It has running to a time, reading and writing values, and value-change events.

Done when:

- A counter and a state machine give the same outputs at the same times as when run directly in kirimasim. This holds in FMPy and fmusim, with early return and Event Mode each on and off.
- With early return on, an output change inside a step is reported at its own tick.
- The same tests give the same observations with kirimasim and with Icarus Verilog 13.0.
- `$finish` inside a step ends the run with `terminateSimulation`. A design with a syntax error fails instantiation, with the diagnostic in the log.
- Two instances run side by side, each in its own child process. No child is left after `fmi3FreeInstance`, or after the importer is killed.

### M16: Mixed-signal FMU

Combine M14 and M15. The child process runs kirimasim with M15's plugin and the bridge, and the design's modules are replaced by M7's shells.

D/A and A/D inside the FMU keep the bridge's timing, rollback included. Only the FMU's own ports wait for communication points or early returns.

Work:

1. Have the generator put M7's shells, wrapper netlists and TOML in `resources/`. It puts the bridge plugin and kirimaspice's libraries in `binaries/<platform>/`.
2. Check with a VPI probe on both hosts that M15's plugin and the bridge, loaded together, do not disturb each other's callbacks at the same time.
3. Make the analog stop time end the FMU's run with `terminateSimulation` (limit 12). With `[run] stop = "hold"`, the HDL continues instead (E3).
4. After M9, allow several replaced modules and instances in one FMU.
5. Add a comparison case built from the same sources as M14 and M15. Split today's SAR ADC (`tests/sar.sv`, `tests/sar.cir`) into its digital part, a module whose ports are the interface to the analog side; the analog module, which M7 replaces with a subcircuit; and a top that connects the two. Make the three FMUs of M14, M15 and M16 from those sources. Today's `sar.sv` has the SAR logic and its stimulus in one `initial` block of `top`, and the input voltage is a PWL source in the netlist, so splitting it in place would change the existing case: add the split design as a new test and keep `sar` as it is.
6. Write in the reference manual, in English and Japanese, rules for where and how the results of M14 and M15 coupled by an importer can differ from those of M16. For example, M15 rounds communication points up to ticks of the time precision; an input set at an early-return time may take effect one tick later, by the rule that M15's work item 1 fixes; and inside M16 the bridge keeps its timing. An importer's comparison explains its differences by these rules and by the delays that the importer recorded. This comparison does not decide whether kirimasim-ams passes: its tests run each FMU alone in FMPy and fmusim, so comparisons that couple several FMUs are made on the importer's side.

Done when:

- Today's SAR ADC, made a block with an `input real` for the input voltage and its 3-bit code as an output, gives the same codes at the same times as a direct run in kirimasim. This holds in FMPy and fmusim.
- With the FMU's inputs held constant, transition times inside the FMU are the same for communication steps of 1 ns and 1 µs, and equal those of a direct run.
- The same tests give the same observations with kirimasim and with Icarus Verilog 13.0.

## Testing and verification

Every milestone repeats the verification used for M3. Five things are new: unit tests, checks of generated files, record and replay, performance records and FMU checks.

| Stage | What | Status |
| --- | --- | --- |
| VPI probe | Check each newly used VPI operation on both hosts first, in the form of `tests/probe.c` | Existing |
| Unit tests | Run the synchronization procedure with a fake VPI and check boundary times | New in M6 |
| Generated files | Compare the shells and wrapper netlists the generator writes with expected files | New in M7 |
| Analytic checks | Write the formula and the reasoning for the tolerance into each circuit's test | Existing |
| Host comparison | Compare kirimasim and Icarus Verilog 13.0 observations to one tick | Existing |
| Record and replay | Compare a co-simulation with standalone kirimaspice and ngspice-47 runs | New in M8 |
| Misuse diagnostics | Check the expected message for each configuration error | Existing |
| Performance records | Keep `+ams_stats` results in the documentation with environment and versions | Extended in M11 |
| FMU checks | Check `modelDescription.xml` against the schema of FMI 3.0.2. Run each FMU in FMPy and fmusim with early return and Event Mode each on and off, and on a runner without its libraries installed. Record OMSimulator's results without using them for pass or fail (E18) | New in M14 |

CI keeps its two environments (Ubuntu 24.04 x86-64 and macOS 26 arm64), and FMUs are built for those two platforms, `x86_64-linux` and `aarch64-darwin` (E17). The kirimasim and kirimaspice revisions pinned by CI move with each release, and Nightly catches upstream changes first. FMPy, fmusim and OMSimulator are pinned to versions in the same way.

## Risks and open decisions

The largest risk is that M10, M11 and M13 stall while waiting for other repositories. That is why M6–M9 and M12, which need only the bridge, come first.

### Risks

| Risk | Effect | Response |
| --- | --- | --- |
| A host optimizes the marker variable away | The bridge cannot find the replaced instance | Checked on both hosts on 2026-12-05 (Linux): an initialized marker is found even without a reference. Icarus Verilog removes a `real` with neither an initializer nor a reference, so every variable in the shell gets an initializer ([record](m7-shell-probe.md)) |
| Hosts treat `real` ports differently | `input real` or `output real` ports fail on one host | Checked on both hosts on 2026-12-05 (Linux): reads, writes and change notification work for `input var real` and `output real`. Icarus Verilog rejects passing an `input real` without `var` on to a lower module, so shells declare `input var real` and the restriction is documented ([record](m7-shell-probe.md)) |
| Shells and wrapper netlists disagree with the TOML or the original module | A stale generation runs with unintended connections | Embed a hash of the sources and check it at run time, stopping with an error |
| pyslang cannot read the original module (port declarations that depend on macros or includes) | No shell can be generated | Allow include paths and macro definitions under `[sv]` |
| kirimaspice API additions are late | M10, and M11's variable steps and crossing search, stall | Do M6–M9 and M12 first; open the issues during M6 |
| Lookahead lengthens the intervals solved again | Circuits whose D/A changes often get slower | Make the step limit configurable and report the share of re-solving in the statistics |
| An interpolating crossing search moves located crossings within `cross_tol` | Double values of existing cases change, and a transition near the boundary of a tick can move by one tick | Compare the transition times of every case before and after, and record each changed value with its reason |
| Very short analog steps next to a tick | Storage elements lose their derivatives, and a point taken for the next tick leaves the step grid ([issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1)). Today `read_only()` solves a point within rounding of a tick at the tick itself, and the `grid` and `instant` cases check it. `reach()` takes a point that several steps leave just short of a tick as the tick, and the `coarse` case checks it | Put boundary times into M6's unit tests |
| kirimasim evaluates parts that VPI touches on its normal path rather than fused | The digital side may run slower (not measured) | Measure whole-run time, not only callback time |
| kirimasim's P9 and P11 are not approved | M13's timing is unknown | Keep M13's items independent and start each when it can |
| Reserving plusargs starting with `+ams_` | A user's own plusargs starting with `+ams_` become errors from M6 | State the reservation in the reference manual and the CHANGELOG, and explain it in the error message |
| Importers use early return and Event Mode differently | An FMU behaves differently from tool to tool | Test in two independent importers with each mode on and off, and document what happens without early return |
| An importer process already holds other versions of libraries that an FMU carries, such as SuiteSparse | The wrong versions are used, or the process crashes | kirimaspice's C API already exports only its own symbols. Load the bundled libraries by path, and test two different FMUs in one importer process |
| VPI allows no writes in the read-only region | An input set at an early-return point takes effect a tick late | Check with a probe on both hosts at the start of M15, and document the rule |
| A child process outlives its importer | Stray kirimasim processes remain | The plugin ends kirimasim when the pipe closes. M15 tests this |
| Many importers are used on Windows | The FMUs cannot be used there | E17 |
| OMSimulator's pip package downloads a nightly build when installed, with certificate checks turned off. On 2026-12-05 the macOS directory had no archive for 3.0.0.post241, and its newest was 3.0.0.post200 of 2026-10-12 | Tampered or missing binaries in CI, and no records on macOS | Fetch the pinned archive ourselves with certificate checks on, check its SHA-256 and cache it. Run it in a job that holds no secrets and does not decide the build. Record on Linux, and on macOS once an archive exists (E18) |
| A new FMI release (3.0.3 and 3.1 are open milestones on GitHub) | The FMUs must follow it | 3.0.x releases are maintenance releases with no new features. FMUs made by 3.0.2 are valid by 3.0 and 3.0.1, and the other way round. Follow them, and decide on 3.1 when it is released (E12) |
| Importers that couple several FMUs cannot roll these FMUs back | Events between two or more FMUs that might return early can be seen up to one communication step late | Document it in the reference manual, and add state saving under E20 |
| Changes to the variable rules or the capability flags | Importers' configurations break, such as kirimasim-fmi's connections written by variable name | Treat the variable rules and the capability flags as an interface, and record every change in the CHANGELOG |

### Decisions

| | Decision | Options | Recommendation |
| --- | --- | --- | --- |
| E1 | Where this plan lives | kirimasim-ams `docs/notes/`, or an addition to the kirimaspice plan | Decided 2026-12-05: kirimasim-ams `docs/notes/`, English canonical with a Japanese translation |
| E2 | Configuration format | TOML (a parser becomes a new dependency), or a custom line format with no dependency | Decided 2026-12-05: TOML, holding only global settings, with signal bindings decided automatically. The candidate C++ parser is toml++ (MIT, already used by kirimasim through slang), at a pinned version |
| E3 | Default behavior at the analog stop time | End the HDL too, as now, or hold values and continue | Keep today's default and add a setting |
| E4 | Pass bounds for transistor circuits | Set bounds on the ngspice-47 differences first, or measure first | Measure first |
| E5 | More operating systems and hosts (Windows, Verilator and so on) | Add them, or not now | Not now; the kirimaspice plan also leaves hosts other than kirimasim and Icarus out of scope |
| E6 | How to ask kirimaspice for API | One plan note for all, or one issue per feature | One issue per feature, one row of the M10 table each |
| E7 | Unknown `+ams_` plusargs | Stop with an error, or warn and continue | An error, so that a typo cannot silently run to the end with unintended settings |
| E8 | How to read the original module's ports | pyslang (a new dependency of the generator only), kirimasim P8's `kirimasim inspect` (not approved), or ports written in the TOML | pyslang: the same slang front end as kirimasim, and kirimasim's P8 plan has already checked pyslang 12.2.0. Consider switching once P8 lands |
| E9 | Per-bit pin names for vectors | `d<3>`, `d_3`, `d[3]` and so on | Decide after checking which characters kirimaspice and ngspice accept in node names. Avoid `[ ]`, which would be confused with boundary element brackets |
| E10 | Sessions for several instances | One per instance, or one for all | One per instance (M9). With one session, any single D/A change re-solves everything |
| E11 | Whether to keep manual connection (plusargs and `A` elements in the netlist) | Keep it, or drop it in M7 | Keep it: the existing tests and README examples use it, and it is handy for small experiments |
| E12 | FMI version | FMI 3 only, or FMI 2.0.5 as well | Decided 2026-12-05: FMI 3, at its latest release, 3.0.2 (2024-11-27), following its maintenance releases. Recommendation for FMI 2: not now |
| E13 | FMI interface types and features | Co-Simulation, Model Exchange, Scheduled Execution, clocks | Co-Simulation only, with early return and Event Mode. kirimaspice integrates on its own and the HDL is event driven. Consider clocks and Scheduled Execution after M16 |
| E14 | Logic values and vectors at the FMU boundary | `Boolean`, an enumeration of 0, 1, X and Z, Boolean arrays, or integers for vectors | `Boolean` for one bit, and integers for vectors of up to 64 bits. An X or Z on an output keeps the previous value and is logged with its time and port. An enumeration of 0, 1, X and Z can be added later for chosen ports |
| E15 | How the digital and mixed-signal FMUs run the HDL host | A VPI plugin and a pipe now; kirimasim's P9 protocol (not approved); in process once kirimasim exports a library (P6) | The plugin and a pipe now, with a protocol private to this repository. Move to P9 when it lands |
| E16 | What an FMU carries | Every library it needs, or libraries installed on the importer's machine | Every library, so that the FMU runs on a machine where only the importer is installed. FMI 3.0.2 recommends linking dependencies statically, but static linking of LGPL code adds obligations. So KLU and BTF (LGPL-2.1-or-later) go in unchanged, as shared libraries, with their license texts. Never carry Icarus Verilog |
| E17 | Windows binaries in FMUs | Add them, or not now | Not now (E5). Many importers are used on Windows, so after M14, consider the analog FMU first, because it does not need kirimasim. kirimasim itself supports Linux and macOS |
| E18 | Importers besides FMPy and fmusim | OMSimulator deciding pass or fail with them; OMSimulator with its results only recorded; MATLAB/Simulink | Decided 2026-12-05: OMSimulator, with its results only recorded. OpenModelica's User's Guide lists FMI 3.0.2 as experimental, so a difference may come from the importer. Reconsider when it is no longer experimental. MATLAB/Simulink is not used for checks: a Home license is for personal use only, so its results would not be published, and it cannot run in CI. The FMUs follow FMI 3.0.2, so Simulink users can try them with their own licenses |
| E19 | A chattering A/D (M12) | A warning, or an error; the count N | A warning, because a circuit may change an A/D at every point on purpose. N can be set by a plusarg and in M7's TOML. Choose its default after running the existing cases |
| E20 | FMU state saving (`canGetAndSetFMUState`, `canSerializeFMUState`) | Keep `false`; add it to the analog FMU once kirimaspice offers a session snapshot API; add it to the digital and mixed-signal FMUs once kirimasim's P11 lands | Ask kirimaspice for a session snapshot API in one issue, as E6 does, and add state saving to the analog FMU first, because it does not need kirimasim. Add it to M15 and M16 after P11 lands. Until then, importers that couple several FMUs, such as kirimasim-fmi, run them without rollback |

## Next steps

The first checkpoint is M6 done and v0.1.0 tagged. In parallel, finish the probes and issues early so that later milestones do not wait.

- [x] Put this plan in `docs/notes/` (2026-12-05)
- [x] Settle on TOML for settings, with signal bindings decided automatically (E2, 2026-12-05)
- [x] Package analog, digital and mixed-signal blocks as FMI 3 FMUs, at FMI 3.0.2 (E12, 2026-12-05)
- [x] Run OMSimulator as a third importer with its results only recorded, and do not use MATLAB/Simulink for checks (E18, 2026-12-05)
- [ ] Decide E3–E11, E13–E17 and E19
- [ ] Split `src/bridge.cpp` and add unit tests with a fake VPI (M6)
- [x] Accept scale factors in `+ams_delta` (M6 work item 7, 2026-12-05)
- [ ] Catch unknown `+ams_` plusargs, and investigate the exit status after errors on both hosts (M6)
- [ ] Add `install()`, a version and a CHANGELOG, and tag v0.1.0 (M6)
- [x] Check, with a VPI probe on both hosts, finding an instance by a marker variable and `real` ports (preparing M7; checked on Linux on 2026-12-05, [record](m7-shell-probe.md); CI checks it every time since)
- [x] Keep analog points on the step grid when a step ends within rounding of a tick ([issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1), 2026-12-05, [review](review-2026-12-05.md))
- [x] Take up the proposals of the [review of 2026-12-05](review-2026-12-05.md#proposals) (2026-12-05, [follow-up](review-2026-12-05.md#follow-up))
- [ ] Check which characters kirimaspice and ngspice accept in node names (E9, preparing M7)
- [ ] Open kirimaspice issues for M10's four APIs and for variable steps in sessions
- [x] Ask kirimaspice for a status or message that names why a step failed, such as ITL5 ([kirimaspice#1](https://github.com/kurochan001/kirimaspice/issues/1)), and to count the end of a D/A ramp within rounding of the current time as reached ([kirimaspice#2](https://github.com/kurochan001/kirimaspice/issues/2)) (2026-12-05)
- [ ] Name the cause of a failed step, such as ITL5, in the bridge's error line once kirimaspice#1 gives it ([issue #2](https://github.com/kurochan001/kirimasim-ams/issues/2))
- [ ] Break down `+ams_stats` and measure the current three circuits (preparing M11)
- [ ] Run the Reference FMUs in FMPy and fmusim on both CI platforms (preparing M14)
- [ ] Run the Reference FMUs in OMSimulator from its pinned Linux archive, and check whether it uses early return and Event Mode in FMI 3 Co-Simulation (preparing M14)
- [ ] Check, with a VPI probe on both hosts, blocking in a callback, and when a write made after the read-only region takes effect (preparing M15)
- [ ] Decide E20
- [ ] Open a kirimaspice issue for a session snapshot API (E20)
- [ ] Keep CI-built FMUs as artifacts and release assets (M14)
- [x] Link to kirimasim-fmi's plan once that repository is public (2026-12-06)

## Sources

The `main` branches of the three repositories were read on 2026-12-05. The commit read is in parentheses. For M14–M16 they were read again the same day, and the FMI sources below were read on GitHub. For limit 17 and E19, kirimasim-ams and kirimaspice were read again on 2026-12-06. For the items on kirimasim-fmi, kirimasim-ams and the FMI 3.0.2 specification were read on 2026-12-06.

- kirimasim-ams (`2376826`): [README](../../README.md), [src/bridge.cpp](../../src/bridge.cpp), [tests/compare.py](../../tests/compare.py), [CI definition](../../.github/workflows/build-test.yml)
- kirimaspice (`60c52d5`): [mixed-signal co-simulation plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md), [MIXED_SIGNAL](https://github.com/kurochan001/kirimaspice/blob/main/docs/MIXED_SIGNAL.md), [transient.h](https://github.com/kurochan001/kirimaspice/blob/main/include/kirimaspice/transient.h), [TODO](https://github.com/kurochan001/kirimaspice/blob/main/TODO.md)
- kirimasim (`81e6e9f2`): [README](https://github.com/kurochan001/kirimasim/blob/main/README.md), [VPI execution scope](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/vpi-execution.md), [P5 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p5-plan.md), [P8 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p8-design-introspection-plan.md), [P9 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p9-simulation-control-plan.md), [P11 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p11-checkpoint-triage-plan.md), [P13 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p13-waveform-viewer-plan.md), [THIRD_PARTY_NOTICES](https://github.com/kurochan001/kirimasim/blob/main/THIRD_PARTY_NOTICES.md)
- For M14–M16: kirimasim-ams (`5dc9757`) [src/bridge.cpp](../../src/bridge.cpp); kirimaspice (`60c52d5`) [transient.h](https://github.com/kurochan001/kirimaspice/blob/main/include/kirimaspice/transient.h) and the SuiteSparse section of [CMakeLists.txt](https://github.com/kurochan001/kirimaspice/blob/main/CMakeLists.txt); kirimasim (`ea4c35ed`) [README](https://github.com/kurochan001/kirimasim/blob/main/README.md), [P9 plan](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p9-simulation-control-plan.md), [LIB_EXPORT_SPEC](https://github.com/kurochan001/kirimasim/blob/main/docs/spec/LIB_EXPORT_SPEC.md), [THIRD_PARTY_NOTICES](https://github.com/kurochan001/kirimasim/blob/main/THIRD_PARTY_NOTICES.md)
- For limit 17, M11's work item 6, M12's work item 4 and E19: kirimasim-ams (`a727dac`) [src/bridge.cpp](../../src/bridge.cpp); kirimaspice (`60c52d5`) `locate_crossing` in `src/solvers/transient_session.cpp`
- For the items on kirimasim-fmi: kirimasim-ams (`bb9722b`) [tests/sar.sv](../../tests/sar.sv) and [tests/sar.cir](../../tests/sar.cir); the [FMI 3.0.2 specification](https://fmi-standard.org/docs/3.0.2/), section 2.2.1 on threads and processes, and section 4.2.1 on `fmi3DoStep`, early return and `lastSuccessfulTime`
- FMI: the [FMI 3.0.2 specification](https://fmi-standard.org/docs/3.0.2/) (its schema and section 2.5 on distribution) and [releases](https://github.com/modelica/fmi-standard/releases), where 3.0.3 and 3.1 are open milestones; [FMPy](https://github.com/CATIA-Systems/FMPy) 0.3.32; [fmusim](https://github.com/modelica/fmusim) 0.17.0; [Reference FMUs](https://github.com/modelica/Reference-FMUs) 0.0.42; the layered standards [FMI-LS-BUS](https://github.com/modelica/fmi-ls-bus) 1.0.0, [FMI-LS-XCP](https://github.com/modelica/fmi-ls-xcp) 1.0.0 and [FMI-LS-STRUCT](https://github.com/modelica/fmi-ls-struct) 1.0.0
- OpenModelica, read on 2026-12-05: the [FMI page of the OpenModelica User's Guide](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/fmitlm.html), which lists 3.0.2 as experimental; [OMSimulator](https://github.com/OpenModelica/OMSimulator); [OMSimulator on PyPI](https://pypi.org/project/OMSimulator/) 3.0.0.post241 (2026-12-04), whose source package was read for how it installs and for its license; the nightly builds for [Linux](https://build.openmodelica.org/omsimulator/nightly/linux-amd64/) and [macOS](https://build.openmodelica.org/omsimulator/nightly/osx/); the [OMSimulator talk at the OpenModelica Workshop 2026](https://openmodelica.org/images/M_images/OpenModelicaWorkshop_2026/Lennart_Arun_OMSimulator_talk_OM_2026.pdf)
