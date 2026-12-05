# kirimasim-ams

[日本語](README.ja.md)

[![CI](https://github.com/kurochan001/kirimasim-ams/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-ams/actions/workflows/ci.yml?query=branch%3Amain)
[![Nightly](https://github.com/kurochan001/kirimasim-ams/actions/workflows/nightly.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-ams/actions/workflows/nightly.yml?query=branch%3Amain)
[![C++23](https://img.shields.io/badge/C%2B%2B-23-00599C?logo=cplusplus&logoColor=white)](#build)
[![Linux](https://img.shields.io/badge/OS-Linux-FCC624?logo=linux&logoColor=black)](#build)
[![macOS](https://img.shields.io/badge/OS-macOS-000000?logo=apple&logoColor=white)](#build)
[![License: Apache-2.0 WITH LLVM-exception](https://img.shields.io/badge/license-Apache--2.0%20WITH%20LLVM--exception-blue)](LICENSE)

A VPI bridge between a digital simulator and a kirimaspice transient session. A SystemVerilog signal drives each analog D/A input, and a variable receives each A/D result. The same plugin runs in kirimasim and Icarus Verilog 13.0. This repository implements the VPI milestone of the [mixed-signal development plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md).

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

The host's dynamic loader must be able to find the shared libraries used by the kirimaspice build, including SuiteSparse. The CMake cache entries `KIRIMASPICE_INCLUDE_DIR` and `KIRIMASPICE_LIBRARY` can also point directly at the headers and built shared library.

## Run the sine comparator

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/sine.sv \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats

iverilog -g2012 -s top -o build/sine.vvp tests/sine.sv
vvp -Mbuild -mkirimasim_ams build/sine.vvp \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats
```

The netlist contains one fixed-step `.tran`. The digital node names on its `dac_bridge` and `adc_bridge` elements select one-bit objects directly inside the module named by `+ams_scope`. Matching ignores ASCII case and reports an error for an ambiguous name. A D/A input can read a net or variable. An A/D output needs a writable variable. Its four-state value can reach other logic through an ordinary HDL assignment.

At time zero the bridge reads the actual HDL drives before solving the analog operating point. A/D deposits and subsequent D/A changes repeat the solve in the same time slot. Feedback that still changes after 64 solves ends the run with a diagnostic.

During the transient, the analog session advances tentatively. A pacing callback keeps the digital simulator running through the next analog point. An earlier D/A change cancels that callback and replays the analog interval to the digital tick. Replay runs during a writable phase so a newly found A/D change can still be delivered in that slot. The D/A takes its settled value at the end of the slot. A/D events are published only after commit, with transport delay and delivery rounded up to a digital tick. The analog stop time or an earlier HDL finish ends the experiment.

## Record analog and digital signals together

Declare a SystemVerilog `real` inside the bridge scope and use `+ams_probe=<analog-node>:<variable>` for each voltage to record. The bridge writes the operating point and each committed voltage, including a final point reached when the HDL finishes early. A simulator that removes unused variables during elaboration needs an HDL reference to each probe variable. The sample testbench includes one.

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi --wave=build/rc.fst tests/wave.sv \
  +ams_netlist=tests/wave.cir +ams_scope=top \
  +ams_probe=source:wave_source +ams_probe=cap:wave_cap
surfer build/rc.fst --command-file tests/wave.sucl
```

This opens the drive voltage, capacitor voltage, and digital marker on one time axis. Add `+ams_delta=0.25` to publish a probe again only after its voltage differs from its last published value by **more than** 0.25 V. Equality holds the previous value. Each probe tracks its own last value. HDL that reads the probe sees the held voltage between updates. Set the `--wave` file extension to `.vcd` for VCD output.

## Drive a voltage source from SystemVerilog

The `+ams_drive=<voltage-source>:<real-variable>` option assigns a voltage in volts to a named independent DC source. The initial value applies to the operating point. Later changes use the settled HDL value of the slot and restart integration at that time. A source can have one host driver. Select a constant source in the netlist.

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/real_drive.sv \
  +ams_netlist=tests/real_drive.cir +ams_scope=top \
  +ams_drive=Vbias:stimulus +ams_probe=cap:cap +ams_probe=src:source
```

The example drives a 1 kΩ, 1 nF low-pass filter with 0.75, −0.25 and 1.5 V. Both simulators produced the same 322 HDL observations. The maximum absolute error against the exponential response was 3.51 µV for a 5 ns analog step.

## Connect a bidirectional GPIO

Connect the DUT's `inout` pin to `pad` of the supplied `kirimasim_ams_gpio` module and provide its output enable. When several digital drivers share the bus, assert this enable whenever any of them drives. Each active digital driver must have normal or higher drive strength. The helper reads the resolved pad for the D/A while enabled and presents Z to the D/A when released. The A/D's weak readback stays connected to the pad, including the turnaround slot. This keeps analog readback available to receivers and prevents it from sustaining its own D/A drive.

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

Use Icarus Verilog 13.0 for the milestone comparison. The suite checks the six VPI scheduling operations used by the bridge, compares every observed digital transition across hosts, checks the RC oscillator and sine comparator against their analytic solutions, and converts the midpoints of all eight three-bit SAR codes. Further cases cover early HDL finish, ambiguous names and a zero-time loop. The tests inspect diagnostics because a host can exit successfully after a VPI finish request. Logs are saved under the selected output directory.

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

With both hosts and the FST reader available, CTest lists `mixed_signal_comparison` and `mixed_signal_fst`. To select a specific Icarus installation, pass `-DIVERILOG_EXECUTABLE` and `-DVVP_EXECUTABLE` with the paths to its two executables.

GitHub Actions runs both suites on Ubuntu 24.04 x86-64 with GCC and on macOS 26 arm64 with Apple clang, using Icarus Verilog 13.0 built from its `v13_0` tag. [CI](.github/workflows/ci.yml) runs on each push to `main` and each pull request, with kirimasim and kirimaspice at the revisions of the cross-platform verification below. [Nightly](.github/workflows/nightly.yml) uses their current `main` branches.

The waveform test reads native FST doubles and compares them with an independent C API run of the same RC circuit. It checks all eleven committed times, two early input changes, early HDL termination, and six filter settings including the adjacent floating-point values on either side of the 0.25 V boundary. On 2026-12-03, Surfer 0.7.0 opened the resulting FST and loaded all three signals in the supplied view.

`+ams_stats` reports committed synchronizations, early replays, late deposits, time-zero solves and time spent in VPI callbacks. The comparison reports the median of each run's total callback time divided by its synchronization count. This includes analog solves, scheduling, and initialization. Host execution between callbacks is excluded.

### Results from 2026-12-03

The release build on macOS arm64 used kirimasim 0.4.0 (`042c95bf5648`), stable Icarus Verilog 13.0 and the kirimaspice C API from [commit 3ba997f](https://github.com/kurochan001/kirimaspice/commit/3ba997fca057feceb1740934079cfe4fc88e4682). Each host ran each circuit five times. All digital transitions matched on a 1 ps grid.

- The 1 MHz sine crossed 0.25 V at ticks 40,216 and 459,785 in its first period. The analytic crossings are 40,215.31 and 459,784.69 ps. There were 504 synchronizations. Mean callback time per synchronization, taking the median of five runs, was 11.122 µs in kirimasim and 8.669 µs in Icarus.
- The Schmitt RC oscillator had a measured period of 2,197,226 ps. With 1 kΩ, 1 nF and thresholds of 0.25 and 0.75 V, the analytic period is 2 RC ln(3), or 2,197,224.58 ps. Its 8,007 synchronizations averaged 24.605 and 5.807 µs respectively.
- The SAR converted all eight successive mid-code input voltages to codes 0 through 7. It committed 262 synchronizations and replayed 33 intervals after early D/A changes. Callback time per synchronization was 35.932 and 30.801 µs respectively.

Both hosts reported zero late deposits in all three circuits. Timing values describe these local runs and include analog solver work.

### Cross-platform verification on 2026-12-03

Both CTest suites passed on macOS 27.2.1 arm64 and Ubuntu 24.04.5 aarch64. Each used kirimasim 0.4.0 at `e8812898f6c5`, stable Icarus Verilog 13.0, [kirimaspice `9b1e259`](https://github.com/kurochan001/kirimaspice/commit/9b1e2595dd03f95deba0005839f45b2773d34fa6) and the bridge at `595606b`.

| Circuit | Observations per host | Result on both platforms |
| --- | ---: | --- |
| RC with one real-valued source | 322 | Maximum capacitor voltage error of 3.51 µV against the exponential response |
| RC with two real-valued sources | 300 | Both sources took their settled values in the same slot. Maximum capacitor voltage error of 6.14 µV |
| Bidirectional GPIO | 3 pad and 3 sense transitions | The released pad crossed the rising threshold at 2,687,008 ps |

The reported times and voltages matched across operating systems for both hosts. The sine comparator, oscillator and SAR ADC also produced the same digital traces. Reading the seven FST files from each kirimasim run gave identical transition times, digital values and native double values across operating systems.

## License

Apache-2.0 WITH LLVM-exception. See [LICENSE](LICENSE) and its [bilingual reading copies](LICENSE.md).
