# kirimasim-ams

We use AI to assist development. People decide specifications and acceptance. [AI policy](AI_POLICY.md)

[日本語](README.ja.md)

[Documentation guide](docs/README.md) · [User manual](docs/USER_MANUAL.md) · [Reference manual](docs/REFERENCE_MANUAL.md) · [Glossary](docs/GLOSSARY.md) · [FAQ](docs/FAQ.md) · [Extension plan](docs/notes/extension-plan.md)

[![CI](https://github.com/kurochan001/kirimasim-ams/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-ams/actions/workflows/ci.yml?query=branch%3Amain)
[![Nightly](https://github.com/kurochan001/kirimasim-ams/actions/workflows/nightly.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-ams/actions/workflows/nightly.yml?query=branch%3Amain)
[![C++23](https://img.shields.io/badge/C%2B%2B-23-00599C?logo=cplusplus&logoColor=white)](#build)
[![Linux](https://img.shields.io/badge/OS-Linux-FCC624?logo=linux&logoColor=black)](#build)
[![macOS](https://img.shields.io/badge/OS-macOS-000000?logo=apple&logoColor=white)](#build)
[![License: Apache-2.0 WITH LLVM-exception](https://img.shields.io/badge/license-Apache--2.0%20WITH%20LLVM--exception-blue)](LICENSE)

### Use of commercial simulators and other commercial EDA tools

Commercial software licenses may restrict reverse engineering, use of a product to develop competing products, and publication of comparisons and evaluation results.

To avoid license violations, keep development independent and make verification reproducible, this project prohibits the following activities regardless of the license terms of any individual product.

- Running commercial simulators or other commercial electronic design automation (EDA) tools for the purpose of development, investigation, comparison, or verification within this project
- Comparing behavior, performance or results with those of these products
- Reverse engineering these products or investigating how they work internally
- Asking a third party to perform any of the above activities
- Using or posting output or diagnostics from these products

This prohibition also covers third-party results, anonymized excerpts and summaries. Sharing this material through file attachments or external links is also prohibited.

Base implementation and verification on published standards and specifications, minimal examples you create to reproduce the behavior, analytical solutions, independent reference models and [open-source tools approved by the project](docs/OPEN_SOURCE_TOOLS.md).

## Project overview

A VPI bridge between a digital simulator and a kirimaspice transient session. A SystemVerilog signal drives each analog D/A input, and a variable receives each A/D result. The same plugin runs in kirimasim and Icarus Verilog 13.0. This repository implements milestones M3–M5 of the [mixed-signal development plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md): the bridge, one waveform, and real-valued and two-way connections.

[![M1–M5 complete: M1 and M2 in kirimaspice, and M3–M5, the bridge, in this repository, verified with kirimasim 0.5.0 (the v0.5.0 tag, ec31382c) and Icarus Verilog 13.0. All 19 comparison cases passed in both hosts, on Ubuntu 24.04 x86-64 and macOS 26 arm64 in CI, and so did the FST readback test. M6 is in progress, with 1 of its 10 work items done. M7–M16 are planned, including the FMI 3 FMUs of M14–M16.](docs/diagrams/development-progress.svg)](docs/notes/extension-plan.md)

![The digital host, kirimasim or Icarus Verilog, loads kirimasim_ams.vpi. One-bit HDL signals named in the netlist drive dac_bridge inputs and receive adc_bridge outputs. A real variable can drive an independent DC source, and another can receive a node voltage. The host writes the waveforms.](docs/diagrams/bridge-overview.svg)

## Build

Build kirimaspice with its C API and install the `transient-api` component. The bridge uses the voltage-source API introduced in [kirimaspice 4160b11](https://github.com/kurochan001/kirimaspice/commit/4160b11). Use the VPI declarations supplied by kirimasim. For sibling source directories and an existing kirimaspice build, run these commands from this repository.

```sh
cmake --build ../kirimaspice/build --target kirimaspice_c
cmake --install ../kirimaspice/build --component transient-api --prefix "$PWD/build/spice"
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$PWD/build/spice" \
  -DVPI_INCLUDE_DIR="$PWD/../kirimasim/src/kernel/include"
cmake --build build
```

![kirimaspice, kirimasim-ams and kirimasim side by side. kirimaspice_c is built in kirimaspice, and its transient-api component is installed into kirimasim-ams/build/spice. CMake finds that through CMAKE_PREFIX_PATH and the vpi_user.h of kirimasim through VPI_INCLUDE_DIR, and builds build/kirimasim_ams.vpi. At run time kirimasim or vvp loads the plugin, which loads libkirimaspice_c and SuiteSparse.](docs/diagrams/build-layout.svg)

The host's dynamic loader must be able to find the shared libraries used by the kirimaspice build, including SuiteSparse. CMake looks for the bridge's inputs under these cache entries, which can also be set directly.

| Cache entry | Points to |
| --- | --- |
| `KIRIMASPICE_INCLUDE_DIR` | The directory that contains `kirimaspice/transient.h` |
| `KIRIMASPICE_LIBRARY` | The built `kirimaspice_c` shared library |
| `VPI_INCLUDE_DIR` | The directory that contains `vpi_user.h` |

The bridge is compiled as C++23, like kirimasim and kirimaspice. Set `-DCMAKE_CXX_STANDARD=26` to try the next standard. The build warns with `-Wall -Wextra -Wpedantic`, and `-DKIRIMASIM_AMS_WERROR=ON` makes the warnings errors, as in CI.

## Run the sine comparator

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/sine.sv \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats

iverilog -g2012 -s top -o build/sine.vvp tests/sine.sv
vvp -Mbuild -mkirimasim_ams build/sine.vvp \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats
```

The netlist contains one fixed-step `.tran`. The digital node names on its `dac_bridge` and `adc_bridge` elements select one-bit objects directly inside the module named by `+ams_scope`. Matching ignores ASCII case and reports an error for an ambiguous name. A D/A input can read a net or a `reg` (`logic`) variable. An A/D output needs a writable `reg` (`logic`) variable. Its four-state value can reach other logic through an ordinary HDL assignment.

At time zero the bridge reads the actual HDL drives before solving the analog operating point. A/D deposits and subsequent D/A changes repeat the solve in the same time slot. Feedback that still changes after 64 solves ends the run with a diagnostic.

During the transient, the analog session advances tentatively. A pacing callback keeps the digital simulator running through the next analog point. An earlier D/A change cancels that callback and replays the analog interval to the digital tick. Replay runs during a writable phase so a newly found A/D change can still be delivered in that slot. The D/A takes its settled value at the end of the slot. A/D events are published only after commit, with transport delay and delivery rounded up to a digital tick. An analog time within a few ulps of a tick counts as that tick, so a `.tran` step of a whole number of ticks keeps its points on the step grid. The analog stop time or an earlier HDL finish ends the experiment.

![HDL time moves forward from T₀. In cbReadOnlySynch the bridge drives the settled values and tries the analog session up to T₁. When a D/A input changes at Tₓ first, cbReadWriteSynch removes the callback at T₁, replays T₀ to Tₓ with the old drive and commits. cbReadOnlySynch at Tₓ then drives the new value.](docs/diagrams/bridge-sync.svg)

The bridge does its work in these VPI callbacks.

| Callback | When | What the bridge does |
| --- | --- | --- |
| `cbStartOfSimulation` | Once, before time zero | Reads the plusargs, finds the `+ams_scope` module and watches each `+ams_drive` variable |
| `cbReadWriteSynch` at time zero | After the HDL drives settle | Reads and watches the D/A inputs, solves the operating point and deposits the A/D values. Solves again when a drive changes, up to 64 times |
| `cbReadOnlySynch` | At the end of each synchronized slot | Gives the settled D/A and real drives to the analog session, advances it tentatively and schedules `cbAfterDelay` at the tick of the next analog point |
| `cbAfterDelay` | At that tick | Commits the analog interval, deposits its A/D events with transport delay and updates the probes |
| `cbValueChange`, then `cbReadWriteSynch` | A D/A input or real drive changes before that tick | Removes `cbAfterDelay`, rolls back, replays to the current tick with the old drives and commits |
| `cbEndOfSimulation` | The HDL finishes | Commits a pending interval up to the finish time for the probes, prints `+ams_stats` and ends the session |

## Plusargs

| Plusarg | Meaning | Details |
| --- | --- | --- |
| `+ams_netlist=<path>` | Required. The kirimaspice netlist, with one fixed-step `.tran` | [Run the sine comparator](#run-the-sine-comparator) |
| `+ams_scope=<module>` | Required. The module, such as `top` or `top.io`, that holds every signal the bridge connects | [Run the sine comparator](#run-the-sine-comparator) |
| `+ams_probe=<analog-node>:<real-variable>` | Writes a node voltage to a `real` variable. Repeat it for each probe | [Record analog and digital signals together](#record-analog-and-digital-signals-together) |
| `+ams_delta=<volts>` | Writes a probe again only after it moves more than this from its last written value | [Record analog and digital signals together](#record-analog-and-digital-signals-together) |
| `+ams_drive=<voltage-source>:<real-variable>` | Drives an independent DC source from a `real` variable. Repeat it for each source | [Drive a voltage source from SystemVerilog](#drive-a-voltage-source-from-systemverilog) |
| `+ams_stats` | Prints synchronization counts and callback time when the simulation ends | [Verify the bridge](#verify-the-bridge) |

## Record analog and digital signals together

Declare a SystemVerilog `real` inside the bridge scope and use `+ams_probe=<analog-node>:<variable>` for each voltage to record. The bridge writes the operating point and each committed voltage, including a final point reached when the HDL finishes early. A simulator that removes unused variables during elaboration needs an HDL reference to each probe variable. The sample testbench includes one.

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi --wave=build/rc.fst tests/wave.sv \
  +ams_netlist=tests/wave.cir +ams_scope=top \
  +ams_probe=source:wave_source +ams_probe=cap:wave_cap
surfer build/rc.fst --command-file tests/wave.sucl
```

This opens the drive voltage, capacitor voltage, and digital marker on one time axis. Add `+ams_delta=0.25` to publish a probe again only after its voltage differs from its last published value by **more than** 0.25 V. Equality holds the previous value. Each probe tracks its own last value. HDL that reads the probe sees the held voltage between updates. Set the `--wave` file extension to `.vcd` for VCD output.

![In the voltage probe case the probe of the capacitor takes the value of each committed analog point, at every 1 s step and at the D/A changes at 2.5 s and 6.5 s, and holds it until the next: a staircase under the PWL source. With +ams_delta=0.25 it is written only twice, at 0 and 3 s.](docs/diagrams/probe-writes.svg)

## Drive a voltage source from SystemVerilog

The `+ams_drive=<voltage-source>:<real-variable>` option assigns a voltage in volts to a named independent DC source. The initial value applies to the operating point. Later changes use the settled HDL value of the slot and restart integration at that time. A source can have one host driver. Select a constant source in the netlist.

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/real_drive.sv \
  +ams_netlist=tests/real_drive.cir +ams_scope=top \
  +ams_drive=Vbias:stimulus +ams_probe=cap:cap +ams_probe=src:source
```

The example drives a 1 kΩ, 1 nF low-pass filter with 0.75, −0.25 and 1.5 V. Both simulators produced the same HDL observations: 322 on arm64 and 321 on x86-64 ([why](#cross-platform-verification-on-2026-12-05)). The maximum absolute error against the exponential response was 3.51 µV for a 5 ns analog step.

![The HDL's real variable stimulus drives the DC source Vbias through +ams_drive, and +ams_probe writes the voltage of node cap to the real variable cap. stimulus is 0.75 V at the operating point, though the netlist says 9 V, then −0.25 V from 12,345 ps and 1.5 V from 712,345 ps. The capacitor follows each step with a time constant of 1 µs.](docs/diagrams/real-drive.svg)

## Connect a bidirectional GPIO

Connect the DUT's `inout` pin to `pad` of the supplied `kirimasim_ams_gpio` module and provide its output enable. When several digital drivers share the bus, assert this enable whenever any of them drives. Each active digital driver must have normal or higher drive strength. The helper reads the resolved pad for the D/A while enabled and presents Z to the D/A when released. The A/D's weak readback stays connected to the pad, including the turnaround slot. This keeps analog readback available to receivers and prevents it from sustaining its own D/A drive.

![Digital drivers share the pad. While output_enable is set, the helper passes the resolved pad to the D/A through drive, and Z otherwise. The A/D result, sense, drives the pad back with weak strength. In the example netlist, the D/A reaches an analog bus with a 1 kΩ series resistor, a 1 kΩ pull-up and a 1 nF load.](docs/diagrams/gpio-helper.svg)

```sh
kirimasim --top=top --vpi=./build/kirimasim_ams.vpi \
  rtl/kirimasim_ams_gpio.sv tests/gpio.sv \
  +ams_netlist=tests/gpio.cir +ams_scope=top.io +ams_stats
```

In the netlist use `drive` as the digital D/A input and `sense` as the digital A/D output. In this example the DUT pulls the pad low, then releases it to a 1 kΩ pull-up and a 1 nF load. Both hosts reported the rising pad at 2,687,008 ps, against the analytic threshold time of 2,687,006.74 ps.

## Verify the bridge

```sh
python3 tests/compare.py --plugin build/kirimasim_ams.vpi \
  --kirimasim kirimasim --iverilog iverilog --vvp vvp \
  --output build/comparison --repeat 5
```

Use Icarus Verilog 13.0 for the milestone comparison. Each case runs in both hosts, and their observations must match. The tests inspect diagnostics because a host can exit successfully after a VPI finish request. Logs are saved under the selected output directory.

| Case | Files in `tests/` | Check |
| --- | --- | --- |
| VPI probe | `probe.sv`, `probe.c` | The six VPI callback and scheduling operations that the bridge uses |
| Shell probe | `shell_probe.sv`, `shell_probe.c`, `real_port_net.sv` | What M7's shells rely on: finding a shell by a marker variable, reading and writing `input var real` and `output real` ports, and recording an initialized `real` in the VCD; also that Icarus Verilog rejects passing on an `input real` without `var` ([record](docs/notes/m7-shell-probe.md)) |
| Voltage probes | `wave.sv`, `wave.cir` | Probe values at the operating point and all ten committed times. Three misuses of `+ams_drive` report errors |
| `+ams_delta` scale factors | `wave.sv`, `wave.cir` | Nine values with scale factors, such as `250m`, `250mV`, `10MHz` and `1MEG`, give the probe trace of their decimals, which a wrong reading of the letters would not give. Ten malformed values report an error |
| One real-valued drive | `real_drive.sv`, `real_drive.cir` | The RC response to three HDL voltages against the exponential solution. A probe into the drive variable reports an error |
| Two real-valued drives | `paired_drives.sv`, `paired_drives.cir` | Both sources take their settled values in the same slot |
| Bidirectional GPIO | `gpio.sv`, `gpio.cir` | The falling and rising sense times against the analytic solution, within 10 ps |
| X both ways | `unknown.sv`, `unknown.cir` | A D/A input that is X from the start drives `out_undef`, 0.5 V, from the operating point, and an A/D between its 0.25 V and 0.75 V thresholds gives X at time 0. Later changes to and from X follow the D/A ramps, and the A/D changes to 0, X and 1 come within 1 ps after the analytic crossings |
| Step grid | `grid.sv`, `grid.cir` | With 0.1 ns steps on 1 ps ticks and 1 ns D/A ramps, all 530 points lie on the step grid, within an ITL5 of 540 analog steps, and the run ends at the stop time. The RC response to the ramps against the exact solution |
| Ticks coarser than the step | `coarse.sv`, `coarse.cir` | With 100 ps ticks and 2.5 ps steps, 40 analog steps make each of the 30 synchronizations, with no step of a few ulps added to reach a tick. The RC response to a D/A ramp against the exact solution, within 6.25 µV |
| Sine comparator | `sine.sv`, `sine.cir` | Four 0.25 V crossings of a 1 MHz sine, each no more than 1.1 ps after the analytic time |
| RC oscillator | `oscillator.sv`, `oscillator.cir` | The Schmitt oscillator's period against 2 RC ln(3) |
| SAR ADC | `sar.sv`, `sar.cir` | Eight mid-code inputs convert to codes 0 through 7, with at least one replay |
| Comparator without delay | `instant.sv`, `instant.cir` | A comparator that follows a stepping D/A at once reports each change one tick after the D/A change, with the crossing located to a few ulps |
| `logic` variables | `logic_vars.sv`, `oscillator.cir` | The RC oscillator with `logic` variables as the D/A input and the A/D output |
| Early finish | `early_finish.sv`, `sine.cir` | The HDL finishes at 1,777 ps, before the analog stop time |
| Ambiguous name | `ambiguous.sv`, `sine.cir` | Two variables whose names differ only in case report an error |
| Zero-time loop | `unsettled.sv`, `unsettled.cir` | Feedback without a stable operating point stops after 64 solves |
| Misuse | `misuse.sv`, with netlists that `compare.py` writes | Twenty misuses each print their error line at the expected tick: no `+ams_netlist`, no `+ams_scope`, a missing scope, a missing signal, a vector as a pin, a net as an A/D output, a NaN real drive at time zero and an infinite one later, `+ams_drive` without `:`, a probe into a `reg`, two probes into one variable, and an end time beyond the distinguishable ticks; and from kirimaspice a netlist without `.tran`, two A/D outputs on one signal, ITL5 reached, an undefined model, an `A` element without brackets or with unequal input and output lists, a model that is not a bridge, and two boundary elements of one name |

To check FST contents, point the optional test reader at the libfst already built by kirimasim. The bridge itself uses the host's waveform writer. Use the path to `kirimasim` and the actual libfst build paths from your checkout.

```sh
cmake -S . -B build \
  -DKIRIMASIM_EXECUTABLE="$PWD/../kirimasim/build/dev/src/driver/kirimasim" \
  -DFST_INCLUDE_DIR="$PWD/../kirimasim/build/dev/_deps/libfst-src/src" \
  -DFST_LIBRARY="$PWD/../kirimasim/build/dev/libkirimasim_fstapi.a"
cmake --build build
ctest --test-dir build -N
ctest --test-dir build --no-tests=error --output-on-failure
```

CMake registers each CTest suite only when it finds everything the suite needs.

| CTest suite | Runs | Needs |
| --- | --- | --- |
| `mixed_signal_comparison` | `tests/compare.py` | Python 3.12 or later, `KIRIMASIM_EXECUTABLE`, `IVERILOG_EXECUTABLE` and `VVP_EXECUTABLE` |
| `mixed_signal_fst` | `tests/waveforms.py` | Python 3.12 or later, `KIRIMASIM_EXECUTABLE`, `FST_INCLUDE_DIR`, `FST_LIBRARY` and zlib |

CMake looks for `kirimasim`, `iverilog` and `vvp` on the `PATH`. To select a specific Icarus installation, pass `-DIVERILOG_EXECUTABLE` and `-DVVP_EXECUTABLE` with the paths to its two executables.

The waveform test reads native FST doubles and compares them with an independent C API run of the same RC circuit. It checks the operating point and all ten committed times, two early input changes, early HDL termination, and eight filter settings, including the adjacent floating-point values on either side of the 0.25 V boundary and that boundary written `250m` and `250mV`. On 2026-12-03, Surfer 0.7.0 opened the resulting FST and loaded all three signals in the supplied view.

`+ams_stats` reports committed synchronizations, early replays, late deposits, time-zero solves and time spent in VPI callbacks. The comparison reports the median of each run's total callback time divided by its synchronization count. This includes analog solves, scheduling, and initialization. Host execution between callbacks is excluded.

### GitHub Actions

Both workflows build Icarus Verilog 13.0 from its `v13_0` tag, with the later upstream include that the macOS 27 SDK needs, and run both suites on Ubuntu 24.04 x86-64 with GCC and on macOS 26 arm64 with Apple clang. CI also checks, on Ubuntu, the documents' links and translations (`tools/check_docs.py`) and the formatting of the C and C++ sources (clang-format 23.1.5); Nightly does not, since neither depends on kirimasim or kirimaspice. Either workflow can also be started by hand.

| Workflow | Runs | kirimasim and kirimaspice |
| --- | --- | --- |
| [CI](.github/workflows/ci.yml) | On each push to `main` and each pull request | The revisions of the [cross-platform verification](#cross-platform-verification-on-2026-12-05) |
| [Nightly](.github/workflows/nightly.yml) | Daily at 19:47 UTC | Their current `main` branches |

### Results from 2026-12-03

The release build on macOS arm64 used kirimasim 0.4.0 (`042c95bf5648`), stable Icarus Verilog 13.0 and the kirimaspice C API from [commit 3ba997f](https://github.com/kurochan001/kirimaspice/commit/3ba997fca057feceb1740934079cfe4fc88e4682). Each host ran each circuit five times. All digital transitions matched on a 1 ps grid.

| Circuit | Analytic | Measured | Synchronizations | Callback time per synchronization, kirimasim / Icarus |
| --- | --- | --- | ---: | ---: |
| 1 MHz sine, 0.25 V threshold | First-period crossings at 40,215.31 and 459,784.69 ps | Ticks 40,216 and 459,785 | 504 | 11.122 / 8.669 µs |
| Schmitt RC oscillator, 1 kΩ, 1 nF, thresholds 0.25 and 0.75 V | Period 2 RC ln(3) = 2,197,224.58 ps | Period 2,197,226 ps | 8,007 | 24.605 / 5.807 µs |
| Three-bit SAR, eight successive mid-code inputs | Codes 0 through 7 | Codes 0 through 7, with 33 replays after early D/A changes | 262 | 35.932 / 30.801 µs |

Callback time is the mean per synchronization, taking the median of five runs. Both hosts reported zero late deposits in all three circuits. Timing values describe these local runs and include analog solver work.

### Cross-platform verification on 2026-12-03

Both CTest suites passed on macOS 27.2.1 arm64 and Ubuntu 24.04.5 aarch64. Each used kirimasim 0.4.0 at `e8812898f6c5`, stable Icarus Verilog 13.0, [kirimaspice `9b1e259`](https://github.com/kurochan001/kirimaspice/commit/9b1e2595dd03f95deba0005839f45b2773d34fa6) and the bridge at `595606b`.

| Circuit | Observations per host | Result on both platforms |
| --- | ---: | --- |
| RC with one real-valued source | 322 | Maximum capacitor voltage error of 3.51 µV against the exponential response |
| RC with two real-valued sources | 300 | Both sources took their settled values in the same slot. Maximum capacitor voltage error of 6.14 µV |
| Bidirectional GPIO | 3 pad and 3 sense transitions | The released pad crossed the rising threshold at 2,687,008 ps |

The reported times and voltages matched across operating systems for both hosts. The sine comparator, oscillator and SAR ADC also produced the same digital traces. Reading the seven FST files from each kirimasim run gave identical transition times, digital values and native double values across operating systems.

### After the step-grid fix of 2026-12-05

The records above predate the fix for [issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1), which keeps analog points on the `.tran` step grid. The cases above were run again on Ubuntu 24.04.5 x86-64 with GCC 13.3.0, kirimasim 0.4.1 (`81e6e9f21cc4`), stable Icarus Verilog 13.0 and kirimaspice `9b1e259` and `60c52d5`, before and after the fix.

- Every digital transition time is unchanged in both hosts, and so are the synchronization counts and the maximum RC errors, 3.51 µV and 6.14 µV.
- The two RC cases each had 21 observations 1 ps after the 5 ns step grid. All are on the grid now.
- The SAR ADC reports 31 replays in place of 33.
- Callback times were measured again on 2026-12-06, at later revisions ([speed on 2026-12-06](#speed-on-2026-12-06)).

The [review note](docs/notes/review-2026-12-05.md) has the measurements.

### Cross-platform verification on 2026-12-05

Both CTest suites passed with kirimasim at `0b725ee0ae5b`, a commit of its `main` that declares version 0.5.0, stable Icarus Verilog 13.0 and [kirimaspice `60c52d5`](https://github.com/kurochan001/kirimaspice/commit/60c52d5b50278968d958542f331b2bdb36983efd): on macOS 27.2.1 arm64 with Apple clang 21.0.0 and the bridge at `9a78af7`, and on Linux x86-64 in the maintainer's run, whose distribution, compiler and bridge commit are not recorded here. kirimasim's `v0.5.0` release was tagged later that day on a release branch, at `ec31382c3253`, which has three commits that `0b725ee0ae5b` lacks. On 2026-12-06, on macOS 27.2.1 arm64 with Apple clang 21.0.0 and the bridge at `a525d2c`, both suites passed with the tag, and every log and FST trace matched the run with `0b725ee0ae5b` apart from file paths, dates and times. CI now runs the tag and kirimaspice `60c52d5` on Ubuntu 24.04 x86-64 and macOS 26 arm64, and on 2026-12-06 the maintainer ran them on Linux x86-64 too ([below](#linux-x86-64-verification-on-2026-12-06)).

| Circuit | Observations per host | Result on macOS arm64 |
| --- | ---: | --- |
| RC with one real-valued source | 322 on arm64, 321 on x86-64 | Maximum capacitor voltage error of 3.51 µV against the exponential response |
| RC with two real-valued sources | 300 | Both sources took their settled values in the same slot. Maximum capacitor voltage error of 6.14 µV |
| Bidirectional GPIO | 3 pad and 3 sense transitions | The released pad crossed the rising threshold at 2,687,008 ps |

On macOS, both hosts gave the same observations, synchronization counts and FST values as with kirimasim 0.4.0 and kirimaspice `9b1e259`, the revisions of 2026-12-03; only file paths and callback times differ. Of the x86-64 run, only that both suites passed and the count above were reported, so its values were not compared here.

The one-drive RC case holds its operating point of 0.75 V until the first input change at 12,345 ps. On arm64, the solve at 10,000 ps gives 0.74999999999999989 V, one ulp lower, and the HDL observes it as a change. On x86-64 the value stays 0.75 V. Both report 322 synchronizations. Built on macOS with `-ffp-contract=off`, kirimaspice `9b1e259` and the bridge print 321 lines too, so the difference comes from the fused multiply-adds that the arm64 builds use by default.

### Linux x86-64 verification on 2026-12-06

On 2026-12-06 the maintainer ran the bridge at `77851a1` on Ubuntu 24.04.5 LTS x86-64 in a cloud Linux workspace (2 cores, 7 GiB), with GCC 13.3.0, CMake 3.28.3, kirimasim v0.5.0 (`ec31382c3253`, release preset with `-DKIRIMASIM_WITH_Z3=OFF -DKIRIMASIM_WITH_DPI=OFF`), kirimaspice `60c52d5` (Release, SuiteSparse 7.6.1) and Icarus Verilog 13.0 built from `v13_0` with CI's patch. Both CTest suites passed, and each of the 19 cases gave the same observations in both hosts.

| Circuit | Observations per host | Synchronizations | Result |
| --- | ---: | ---: | --- |
| RC with one real-valued source | 321 | 322 | Maximum capacitor voltage error of 3.51 µV against the exponential response |
| RC with two real-valued sources | 300 | 302 | Maximum capacitor voltage error of 6.14 µV |
| Bidirectional GPIO | 3 pad and 3 sense transitions | 2,504 | The released pad crossed the rising threshold at 2,687,008 ps |

On macOS 27.2.1 arm64 at the same revisions, with the bridge at `a9a52f8`, both hosts gave the same counts, errors and crossing time, apart from the one-drive RC case's 322 observations explained above. With kirimasim 0.4.1 (`81e6e9f21cc4`) in place of v0.5.0, the Linux run's kirimasim logs were the same apart from the banner line.

### Speed on 2026-12-06

The callback times of the 2026-12-03 table were measured again at CI's revisions: kirimasim v0.5.0 (`ec31382c3253`, release preset), kirimaspice `60c52d5` (Release), stable Icarus Verilog 13.0 and the bridge at `a9a52f8`. Each time is the median of seven runs of `compare.py --repeat 5`, which prints the median of five runs. The counts are those of the macOS runs, the same in every run and in both hosts.

| Circuit | Synchronizations | Replays | macOS 27.2.1 arm64, kirimasim / Icarus | Ubuntu 24.04.5 x86-64, kirimasim / Icarus |
| --- | ---: | ---: | ---: | ---: |
| 1 MHz sine, 0.25 V threshold | 504 | 0 | 2.065 / 3.144 µs | 3.81 / 4.17 µs |
| Schmitt RC oscillator | 8,007 | 0 | 1.390 / 1.948 µs | 3.15 / 3.02 µs |
| Three-bit SAR | 262 | 31 | 5.941 / 8.420 µs | 11.12 / 11.61 µs |

- kirimasim is no longer slower than Icarus Verilog in these circuits. On 2026-12-03 the oscillator took 24.605 µs per synchronization in kirimasim and 5.807 µs in Icarus Verilog.
- In the same macOS runs, the release build of kirimasim 0.4.0 (`042c95bf5648`), with the same kirimaspice, bridge and Icarus Verilog, took 2.032, 1.486 and 5.901 µs, about the same as 0.5.0. So the change from 0.4.0 to 0.5.0 does not explain the gap of 2026-12-03, and what does is not confirmed; kirimaspice and the bridge have changed since. The Debug build of 0.4.0 (`dev` preset) took 4.040, 3.245 and 10.039 µs. Which build of kirimasim the 2026-12-03 table used was not recorded.
- macOS: Apple M5 Max, Apple clang 21.0.0, kirimasim's release preset with its default options, and Icarus Verilog 13.0 from Homebrew (`v13_0`). Linux: the maintainer's run in a cloud Linux workspace with 2 cores and 7 GiB, GCC 13.3.0, kirimasim's release preset with `-DKIRIMASIM_WITH_Z3=OFF -DKIRIMASIM_WITH_DPI=OFF`, kirimaspice with SuiteSparse 7.6.1, Icarus Verilog 13.0 built from `v13_0` with CI's patch, and the bridge at `77851a1`.

## Documentation

[Open-source tools and approved uses](docs/OPEN_SOURCE_TOOLS.md)

The [documentation guide](docs/README.md) helps you choose a document by what you want to do.

- [User manual](docs/USER_MANUAL.md): building, connecting a circuit, running, probes and real drives, time, troubleshooting
- [Reference manual](docs/REFERENCE_MANUAL.md): plusargs, boundary elements, synchronization rules, statistics output, diagnostics, build options
- [Glossary](docs/GLOSSARY.md): the terms the documents use
- [FAQ](docs/FAQ.md): common questions on getting started, connections, results and time, and speed
- [Extension plan](docs/notes/extension-plan.md): milestones M6–M16 and their completion criteria
- [M7 preparation: shell markers and real ports](docs/notes/m7-shell-probe.md): results on both hosts, and how to reproduce them
- [Review of 2026-12-05](docs/notes/review-2026-12-05.md): findings, what was fixed and how it was checked, and proposals
- [Security policy](SECURITY.md): reporting a vulnerability
- [Contributing](CONTRIBUTING.md): what the project accepts, tests and documents, commits
- [Code of conduct](CODE_OF_CONDUCT.md): the Contributor Covenant 2.1

## The kirimasim series

This repository is part of the kirimasim series. [kirimasim's README](https://github.com/kurochan001/kirimasim#related-repositories) shows how the repositories relate, and [Revisions run together](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.md) lists the revisions that have been run with each other.

| Repository | What it is |
| --- | --- |
| [kirimasim](https://github.com/kurochan001/kirimasim) | The SystemVerilog simulator |
| [kirimasim-tests](https://github.com/kurochan001/kirimasim-tests) | Conformance tests of IEEE 1800-2023 for simulators |
| [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) | Conformance tests of IEEE 1800.2-2020 (UVM) for simulators |
| [kirimasim-regress](https://github.com/kurochan001/kirimasim-regress) | Regression testing from a verification plan, with Excel reports |
| [kirimasim-bench](https://github.com/kurochan001/kirimasim-bench) | Speed comparisons of SystemVerilog simulators by one written method |
| [kirimaspice](https://github.com/kurochan001/kirimaspice) | The sister project: a SPICE circuit simulator |
| [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) | The VPI bridge for mixed-signal simulation with kirimaspice (this repository) |
| [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi) | An FMI 3 co-simulation master |
| [lsi-verification-handbook](https://github.com/kurochan001/lsi-verification-handbook) | A handbook of LSI verification whose runnable examples also check kirimasim |
| [kurochan001/slang](https://github.com/kurochan001/slang) | The fork of slang that kirimasim builds its front end from |

## License

Apache-2.0 WITH LLVM-exception. See [LICENSE](LICENSE) and its [bilingual reading copies](LICENSE.md).
