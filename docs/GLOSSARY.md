# Glossary

[日本語](GLOSSARY.ja.md) · [Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

Terms used in kirimasim-ams's [README](../README.md), [user manual](USER_MANUAL.md), [reference manual](REFERENCE_MANUAL.md) and other documents, and what they mean here. Written on 2026-12-05 for commit `df22dc8`, and checked again against commit `8a3a80d` on 2026-12-06. For practical questions, see the [FAQ](FAQ.md).

- [Overall structure](#overall-structure) · [Connections](#connections) · [Time and synchronization](#time-and-synchronization) · [Output and verification](#output-and-verification)

## Overall structure

| Term | Meaning |
| --- | --- |
| <a id="mixed-signal"></a>Mixed-signal simulation | Simulating digital and analog circuits together on one time axis |
| <a id="co-simulation"></a>Co-simulation | Running separate simulators together, kept in step with each other. In kirimasim-ams, an HDL simulator and kirimaspice |
| <a id="bridge"></a>Bridge | The component that exchanges values and times between the two simulators: this repository's `kirimasim_ams.vpi`. Only the bridge knows both simulators |
| <a id="vpi"></a>VPI | Verilog Procedural Interface, the IEEE 1800 API through which a C program reads and writes signals inside a SystemVerilog simulator and receives callbacks on times and value changes |
| <a id="plugin"></a>Plugin | A VPI library the host loads at startup. It exports `vlog_startup_routines` |
| <a id="host"></a>Host | The simulator that loads the plugin and runs the HDL: kirimasim or Icarus Verilog 13.0 (`vvp`) |
| kirimasim | A SystemVerilog simulator, one of the hosts ([repository](https://github.com/kurochan001/kirimasim)) |
| kirimaspice | A SPICE simulator. The bridge advances its transient analysis through its C API ([repository](https://github.com/kurochan001/kirimaspice)) |
| Icarus Verilog | An open-source Verilog simulator, the other host and the comparison reference, at the 13.0 stable release |
| <a id="session"></a>Session | A handle to one transient analysis returned by kirimaspice's C API. It advances in pieces and can roll back to its last committed point |
| C API | The C functions in kirimaspice's `include/kirimaspice/transient.h`, prefixed `kirimaspice_transient_` |

## Connections

| Term | Meaning |
| --- | --- |
| <a id="netlist"></a>Netlist | A SPICE text file describing the analog circuit and its analysis, given with `+ams_netlist` |
| <a id="plusarg"></a>Plusarg | A run-time simulation argument starting with `+`. All bridge settings are plusargs starting with `+ams_` |
| <a id="scope"></a>Scope | The module instance given with `+ams_scope`. The netlist's digital signal names are matched against the names directly in it |
| <a id="boundary-element"></a>Boundary element | An `A` element in the netlist, placed where digital meets analog, using a `dac_bridge` or `adc_bridge` model |
| <a id="dac"></a>D/A | The digital → analog boundary element (`dac_bridge`). It turns 0, 1, X and Z into voltages; Z releases the node through a high resistance |
| <a id="adc"></a>A/D | The analog → digital boundary element (`adc_bridge`). It compares a node voltage with thresholds and gives 0, 1 or X |
| <a id="analog-node"></a>Analog node | A point where netlist elements connect. Names ignore case; `0` and `gnd` are ground |
| <a id="digital-signal"></a>Digital signal | The name of a one-bit HDL signal written in a boundary element's brackets. Digital names are separate from analog node names |
| <a id="threshold"></a>Threshold | The voltages at which an A/D decides 0 and 1: `in_low` and `in_high` |
| <a id="hysteresis"></a>Hysteresis | An A/D's behavior when `in_low` is larger than `in_high`: between the two thresholds it holds its previous value |
| <a id="crossing"></a>Crossing | An analog voltage passing a threshold. kirimaspice narrows the crossing time to `cross_tol` and ends its step there |
| <a id="propagation-delay"></a>Propagation delay | The time from an A/D crossing to the HDL value changing: `rise_delay` and `fall_delay` |
| <a id="probe"></a>Probe | Writing an analog node's voltage into an HDL `real` variable, given with `+ams_probe` |
| <a id="real-drive"></a>Real drive | Setting an independent DC voltage source from an HDL `real` variable, given with `+ams_drive` |
| <a id="gpio-helper"></a>GPIO helper | The module in `rtl/kirimasim_ams_gpio.sv`. It splits an `inout` pin into D/A drive and analog readback under an output enable |
| <a id="four-state"></a>Four-state | The HDL logic values 0, 1, X (unknown) and Z (high impedance) |

## Time and synchronization

| Term | Meaning |
| --- | --- |
| <a id="tick"></a>Tick | The bridge's unit of time: the finest time precision in the whole design. Every committed analog point lies on a tick or at the analog stop time |
| <a id="time-slot"></a>Time slot | In HDL simulation, the processing of all events at one time; the IEEE 1800 time slot |
| <a id="settled-value"></a>Settled value | A signal's value at the end of a time slot (`cbReadOnlySynch`). Only settled values are passed to the analog side |
| <a id="sync"></a>Synchronization | Committing one analog point and bringing the host to the same time. The point is one analog step on, or several where the time precision is coarser than the step. Counted by `syncs` in `+ams_stats` |
| <a id="tentative"></a>Tentative computation | Analog computation not yet committed. It is discarded if an input changes before the host reaches its time |
| <a id="commit"></a>Commit | Making a tentative computation final. There is no going back before a committed point |
| <a id="rollback"></a>Rollback | Discarding the tentative computation and returning to the last committed point, device history included |
| <a id="retake"></a>Re-solve | After a rollback, solving with the old inputs up to the time an input changed and committing there. Counted by `retakes` in `+ams_stats`. The README also calls it a replay |
| <a id="pacing"></a>Pacing | Registering a `cbAfterDelay` at the next analog point so that the host runs up to it |
| <a id="operating-point"></a>Operating point | The DC solution of the circuit at time zero. It needs the D/A inputs and determines the A/D values, so at time zero it is solved up to 64 times until both settle |
| <a id="fixed-step"></a>Fixed step | Integration that advances the analog side by the `.tran` step. Bridge sessions are fixed-step only |
| <a id="step-grid"></a>Step grid | The times a whole number of `.tran` steps after time zero. With a step of a whole number of ticks, analog points stay on it, except where a D/A change, an A/D crossing or a source breakpoint adds a point |
| <a id="itl5"></a>ITL5 | kirimaspice's limit on the analog steps of one transient, 100,000 by default. `.options itl5=<n>` changes it |
| <a id="late-write"></a>Late write | An A/D event whose tick had already passed when it was committed. Counted by `late` in `+ams_stats`; it should be 0. The README also calls it a late deposit |
| `cbReadWriteSynch` | A VPI callback in a phase where values can be written. Used for the time-zero operating point and for re-solves |
| `cbReadOnlySynch` | A callback in the read-only phase at the end of a time slot. Used to read settled values |
| `cbAfterDelay` | A callback after a given delay. Used for pacing |
| `cbValueChange` | A callback when a signal's value changes. Used to see D/A input and real drive changes |

## Output and verification

| Term | Meaning |
| --- | --- |
| <a id="waveform"></a>Waveform file | The VCD or FST file the host writes. Probe `real` variables go into it too |
| FST | GTKWave's compressed waveform format. kirimasim writes it when the `--wave` file ends in `.fst` |
| Surfer | An open-source waveform viewer that can show digital and analog signals in one view |
| <a id="analytic-solution"></a>Analytic solution | The correct answer from a formula. Tests compare simulation results with it |
| <a id="host-comparison"></a>Host comparison | The test that runs one plugin in kirimasim and Icarus Verilog and checks that their observations are identical (`tests/compare.py`) |
| <a id="vpi-probe"></a>VPI probe | A small plugin that checks the host performs the VPI operations the bridge uses as expected (`tests/probe.c`; `tests/shell_probe.c` for what M7's shells rely on) |
| CI, Nightly | GitHub Actions workflows. CI runs both test suites against pinned revisions of kirimasim and kirimaspice, and checks the documents and the formatting of the C and C++ sources; Nightly runs the suites against their current `main` |
| <a id="milestone"></a>Milestone | A stage of development. M1–M5 are in kirimaspice's [mixed-signal plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md), M6–M16 in this repository's [extension plan](notes/extension-plan.md) |
