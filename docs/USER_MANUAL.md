# kirimasim-ams user manual

[日本語](USER_MANUAL.ja.md) · [Documentation guide](README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

This manual covers building kirimasim-ams, connecting SystemVerilog to a SPICE netlist, running, and reading the results. It was written on 2026-12-05 from the source at commit `df22dc8`, revised on 2026-12-05 and 2026-12-06 for the step-grid fix ([issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1)), ITL5, long runs on kirimasim, scale factors in `+ams_delta`, coarse ticks and figures, and checked again against the source at commit `8a3a80d` on 2026-12-06. The outputs shown are those checked by the README's verifications of 2026-12-03 and 2026-12-05 and by the CI tests. What was run for the revision is in the [review note](notes/review-2026-12-05.md).

For plusargs, boundary element parameters and diagnostics, see the [reference manual](REFERENCE_MANUAL.md). Terms are in the [glossary](GLOSSARY.md) and common questions in the [FAQ](FAQ.md).

## Contents

- [What the plugin does](#what-the-plugin-does)
- [Requirements](#requirements)
- [Build](#build)
- [A first simulation](#a-first-simulation)
- [Connect a circuit](#connect-a-circuit)
- [Read and record analog voltages](#read-and-record-analog-voltages)
- [Drive a voltage source from the HDL](#drive-a-voltage-source-from-the-hdl)
- [Connect a bidirectional GPIO](#connect-a-bidirectional-gpio)
- [How time is handled](#how-time-is-handled)
- [Look at speed](#look-at-speed)
- [Run the tests](#run-the-tests)
- [Troubleshooting](#troubleshooting)
- [Reporting a problem](#reporting-a-problem)

## What the plugin does

kirimasim-ams is a VPI plugin, `kirimasim_ams.vpi`, loaded into an HDL simulator. This documentation calls that simulator the [host](GLOSSARY.md#host). The host is kirimasim or Icarus Verilog 13.0, and the same plugin works in both.

The plugin links kirimaspice's shared library and advances a netlist's transient analysis step by step in time with the host. Four kinds of value cross between the HDL and the analog circuit.

| | Logic (one bit) | Real (V) |
| --- | --- | --- |
| HDL → analog | `dac_bridge` in the netlist | `+ams_drive=<source>:<variable>` |
| Analog → HDL | `adc_bridge` in the netlist | `+ams_probe=<node>:<variable>` |

The host writes the waveform files. Analog voltages written into `real` variables go into the same waveform file as the digital signals.

![The digital host, kirimasim or Icarus Verilog, loads kirimasim_ams.vpi. One-bit HDL signals named in the netlist drive dac_bridge inputs and receive adc_bridge outputs. A real variable can drive an independent DC source, and another can receive a node voltage. The host writes the waveforms.](diagrams/bridge-overview.svg)

## Requirements

- A C++23 compiler and CMake 3.25 or later, as kirimaspice needs. Building kirimasim 0.5.0 for the tests needs CMake 3.28 and Ninja. CI uses GCC on Ubuntu 24.04 and Apple clang on macOS 26.
- kirimaspice's C API (the `transient-api` component). The bridge uses the voltage source API, so kirimaspice commit `4160b11` or later is needed. kirimaspice uses SuiteSparse, which the loader must find at run time.
- The VPI header `vpi_user.h`, from kirimasim's `src/kernel/include`.
- kirimasim or Icarus Verilog 13.0 as the host. Ubuntu 24.04 packages Icarus Verilog 12.0 and Homebrew's formula moves to new releases, so CI builds the commit of tag `v13_0` on both runners, with the later upstream include that the macOS 27 SDK needs ([CI definition](../.github/workflows/build-test.yml)).
- The tests need Python 3.12 or later. The host comparison needs both kirimasim and Icarus Verilog 13.0, and the FST test needs zlib and the libfst that kirimasim builds.

## Build

With the kirimasim, kirimaspice and kirimasim-ams source directories side by side and kirimaspice already built, run this in kirimasim-ams:

```sh
cmake --build ../kirimaspice/build --target kirimaspice_c
cmake --install ../kirimaspice/build --component transient-api --prefix "$PWD/build/spice"
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$PWD/build/spice" \
  -DVPI_INCLUDE_DIR="$PWD/../kirimasim/src/kernel/include"
cmake --build build
```

This produces `build/kirimasim_ams.vpi`. If CMake cannot find kirimaspice's header or library, give them as cache variables ([build options](REFERENCE_MANUAL.md#build-options)).

At run time, the host's loader must find the `kirimaspice_c` shared library and SuiteSparse. CI configures kirimaspice with `-DCMAKE_INSTALL_RPATH_USE_LINK_PATH=ON`, so the installed library keeps the directories it was linked against.

![kirimaspice, kirimasim-ams and kirimasim side by side. kirimaspice_c is built in kirimaspice, and its transient-api component is installed into kirimasim-ams/build/spice. CMake finds that through CMAKE_PREFIX_PATH and the vpi_user.h of kirimasim through VPI_INCLUDE_DIR, and builds build/kirimasim_ams.vpi. At run time kirimasim or vvp loads the plugin, which loads libkirimaspice_c and SuiteSparse.](diagrams/build-layout.svg)

## A first simulation

Run the sine comparator in `tests/`. The netlist turns a 1 V, 1 MHz sine into a logic value with an A/D threshold of 0.25 V.

```spice
Sine comparator, 1 MHz, 0.25 V rising threshold
Vwave v 0 SIN(0 1 1MEG)
Aread [v] [sense] adc
.model adc adc_bridge(in_low=.25 in_high=.25 cross_tol=.1p rise_delay=0 fall_delay=0)
.tran 4n 2u
.end
```

The `Aread` line is the boundary element. It reads analog node `v` and writes its logic value to the digital signal `sense`. The SystemVerilog side only needs a one-bit variable to receive it.

```systemverilog
`timescale 1ps/1ps
module top;
  reg Sense;
  always @(Sense) $display("sample %0d %b", $time, Sense);
endmodule
```

The netlist's `sense` matches the HDL's `Sense` regardless of case. In kirimasim:

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/sine.sv \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats
```

In Icarus Verilog, compile first and load the plugin into `vvp`:

```sh
iverilog -g2012 -s top -o build/sine.vvp tests/sine.sv
vvp -Mbuild -mkirimasim_ams build/sine.vvp \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats
```

Both hosts report `sense` changing at these times:

```text
sample 0 0
sample 40216 1
sample 459785 0
sample 1040216 1
sample 1459785 0
```

The first rising crossing is analytically asin(0.25)/(2π·1 MHz) ≈ 40,215.31 ps, and the bridge reports analog crossings rounded up to the 1 ps tick. At the analog stop time of 2 µs, the bridge ends the host's run. With `+ams_stats`, a final line of this form follows:

```text
ams_stats syncs=504 retakes=0 late=0 op=1 callback_us=...
```

`syncs` counts committed analog points, and `callback_us` is the wall time spent in the bridge's callbacks ([statistics output](REFERENCE_MANUAL.md#statistics-output)).

## Connect a circuit

### Write boundary elements in the netlist

The netlist has one fixed-step `.tran`. Sweeps such as `.STEP` or several temperatures are not allowed. The analog step is the `.tran` step, and the bridge synchronizes with the host at each step, or once per tick where the time precision is coarser than the step.

Put an `A` element, in ngspice's form, where digital meets analog.

```spice
Adrive [b2 b1 b0] [v2 v1 v0] dac
Acompare [err] [above] adc
.model dac dac_bridge(t_rise=0 t_fall=0)
.model adc adc_bridge(in_low=0 in_high=0 rise_delay=.5n fall_delay=.5n cross_tol=.1p)
```

- A `dac_bridge` turns the digital signals in the left brackets into voltages on the analog nodes in the right brackets. 0 and 1 become `out_low` and `out_high`, X becomes `out_undef`, and Z releases the node through a high resistance.
- An `adc_bridge` turns the voltages on the analog nodes in the left brackets into logic values on the digital signals in the right brackets. `in_low`, `in_high`, `rise_delay` and `fall_delay` set the thresholds and delays.
- Both brackets hold the same number of names, paired in order.

![The X both ways case over 9 ns. The D/A input d is X, then 0 at 1 ns, 1 at 3 ns, X at 5 ns and 0 at 7 ns. Its node starts at out_undef, 0.5 V, and moves at the slope of a full swing in t_rise or t_fall, 1 ns. The A/D output q, with thresholds 0.25 and 0.75 V, is X between them: X at 0, 0 at 1.25 ns, X at 3.25 ns, 1 at 3.75 ns, X at 5.25 ns and 0 at 7.25 ns.](diagrams/boundary-x.svg)

Parameter defaults and the behavior between thresholds are in the [reference manual](REFERENCE_MANUAL.md#boundary-elements).

### Prepare the HDL

`+ams_scope` selects one module instance that contains every connected signal. The digital names in the netlist are matched against names directly in that instance, ignoring ASCII case.

| Role in the netlist | What the HDL provides |
| --- | --- |
| `dac_bridge` input | A one-bit net or `reg` (`logic`) variable |
| `adc_bridge` output | A one-bit writable variable (`reg`) |

To pass an A/D result to a net or a DUT input, connect the receiving `reg` with a continuous assignment. The tests use `reg` and, in the `logic_vars` case, SystemVerilog `logic` variables in both roles. Both hosts give a `logic` variable the same VPI type as a `reg`.

Only one-bit objects can be connected. Split a vector into one `wire` per bit inside the scope:

```systemverilog
reg above;
reg [2:0] trial;
wire b2 = trial[2];
wire b1 = trial[1];
wire b0 = trial[0];
```

To connect a signal inside a DUT, likewise put a one-bit net or variable in the scope and connect it to the DUT through a port or a continuous assignment.

### Run

In kirimasim, give the plugin's path with `--vpi` and the plusargs among the other arguments:

```sh
kirimasim --top=top --vpi=./build/kirimasim_ams.vpi design.sv tb.sv \
  +ams_netlist=circuit.cir +ams_scope=top
```

In Icarus Verilog, give the plugin's directory with `-M` and its name without the extension with `-m`:

```sh
iverilog -g2012 -s top -o build/sim.vvp design.sv tb.sv
vvp -Mbuild -mkirimasim_ams build/sim.vvp +ams_netlist=circuit.cir +ams_scope=top
```

## Read and record analog voltages

Declare `real` variables in the scope and give `+ams_probe=<node>:<variable>` for each node to read. The bridge writes the node's voltage into the variable at the operating point and at every committed analog point. Nodes `0` and `gnd` are ground, always 0 V.

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi --wave=build/rc.fst tests/wave.sv \
  +ams_netlist=tests/wave.cir +ams_scope=top \
  +ams_probe=source:wave_source +ams_probe=cap:wave_cap
surfer build/rc.fst --command-file tests/wave.sucl
```

A `.vcd` extension on `--wave` writes VCD. In Surfer, the two voltages and the digital marker share one time axis.

With `+ams_delta=<voltage>`, a probe is written again only when it differs from the last written value by more than that voltage. A difference of exactly that voltage keeps the old value. This reduces writes only; the number of synchronizations with the host does not change. The voltage may carry a scale factor, as in a netlist: `+ams_delta=10m` and `+ams_delta=10mV` are 0.01 V.

![In the voltage probe case the probe of the capacitor takes the value of each committed analog point, at every 1 s step and at the D/A changes at 2.5 s and 6.5 s, and holds it until the next: a staircase under the PWL source. With +ams_delta=0.25 it is written only twice, at 0 and 3 s.](diagrams/probe-writes.svg)

In a host that removes unused variables during elaboration, reference each probe variable somewhere in the HDL, or the bridge cannot find it. `tests/wave.sv` references its probe with `always @(wave_cap)`.

## Drive a voltage source from the HDL

`+ams_drive=<source>:<variable>` sets an independent DC voltage source in the netlist to the value of a `real` variable, in volts.

```systemverilog
module top;
  real stimulus, cap, source;
  initial begin
    stimulus = 0.75;
    #12345 stimulus = -0.25;
    #700000 stimulus = 1.5;
  end
endmodule
```

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/real_drive.sv \
  +ams_netlist=tests/real_drive.cir +ams_scope=top \
  +ams_drive=Vbias:stimulus +ams_probe=cap:cap +ams_probe=src:source
```

![The HDL's real variable stimulus drives the DC source Vbias through +ams_drive, and +ams_probe writes the voltage of node cap to the real variable cap. stimulus is 0.75 V at the operating point, though the netlist says 9 V, then −0.25 V from 12,345 ps and 1.5 V from 712,345 ps. The capacitor follows each step with a time constant of 1 µs.](diagrams/real-drive.svg)

- The variable's initial value goes into the operating point. `Vbias` in `tests/real_drive.cir` says 9 V, but the operating point uses the HDL's 0.75 V.
- Later changes use the value settled in that time slot, and integration restarts from that time. The voltage changes in steps.
- Only DC voltage sources without a transient waveform (`PULSE`, `SIN`, `PWL` and so on) can be driven. A source takes only one variable, but one variable can drive several sources.

## Connect a bidirectional GPIO

The module in `rtl/kirimasim_ams_gpio.sv` connects a DUT's `inout` pin to an analog bus. Connect the DUT's pin to the module's `pad` and the output enable to `output_enable`, and give this module's instance as `+ams_scope`.

![Digital drivers share the pad. While output_enable is set, the helper passes the resolved pad to the D/A through drive, and Z otherwise. The A/D result, sense, drives the pad back with weak strength. In the example netlist, the D/A reaches an analog bus with a 1 kΩ series resistor, a 1 kΩ pull-up and a 1 nF load.](diagrams/gpio-helper.svg)

```systemverilog
tri pad;
reg enable, data;
assign pad = enable ? data : 1'bz;
kirimasim_ams_gpio io(.pad(pad), .output_enable(enable));
```

In the netlist, the D/A input is named `drive` and the A/D output `sense`.

```spice
Adrive [drive] [out] dv
Rseries out bus 1k
Asense [bus] [sense] av
```

```sh
kirimasim --top=top --vpi=./build/kirimasim_ams.vpi \
  rtl/kirimasim_ams_gpio.sv tests/gpio.sv \
  +ams_netlist=tests/gpio.cir +ams_scope=top.io
```

- When several digital drivers share `pad`, keep the enable high whenever any of them drives. A driving driver needs at least normal strength.
- While enabled, the resolved `pad` value goes to the D/A; on release, the D/A receives Z.
- The A/D result always returns to `pad` at weak strength, so a receiver can always use the analog readback.

In this example, the released `pad` charges through the pull-up and becomes 1 at 2,687,008 ps in both hosts. The analytic time is 2,687,006.74 ps.

## How time is handled

- The bridge counts time in the finest time precision of the whole design. An A/D change is written to the HDL at the analog crossing time plus its delay, rounded up to this unit. For finer crossing times, use a finer `timeprecision`.
- An analog time within a few ulps of a [tick](GLOSSARY.md#tick) counts as that tick. Choose a `.tran` step that is a whole number of ticks. The analog points then stay on the step grid, apart from the points that D/A changes, A/D crossings and source breakpoints add. A step that is not a whole number of ticks still works, but each point is moved up to the next tick by one more short analog step.
- At time zero, the bridge solves the operating point with the HDL's drive values and writes the A/D values. If those change a D/A input, it solves again at the same time. If 64 solves do not settle, the run ends with an error.
- However often a D/A input changes within one time slot, the analog side receives the value at the end of the slot. Zero-width pulses do not reach it.
- When the analog stop time (the `.tran` stop time) is reached, the bridge ends the host's run. To run the HDL longer, make the `.tran` stop time long enough.
- When the HDL ends first, the bridge commits the analog side up to that time and writes the probes before ending.

![The analog voltage crosses in_high at tc, between two ticks, located to within cross_tol. The analog point is committed at T₁, the next tick. The event is due at tc plus rise_delay, rounded up to a tick: Tₑ. At T₁ the bridge writes it with a transport delay of Tₑ − T₁, and the HDL sees the new value at Tₑ.](diagrams/ad-event-timing.svg)

The synchronization procedure is in the README's [timing diagram](../README.md#run-the-sine-comparator) and in the [reference manual](REFERENCE_MANUAL.md#time-and-synchronization-rules).

![HDL time moves forward from T₀. In cbReadOnlySynch the bridge drives the settled values and tries the analog session up to T₁. When a D/A input changes at Tₓ first, cbReadWriteSynch removes the callback at T₁, replays T₀ to Tₓ with the old drive and commits. cbReadOnlySynch at Tₓ then drives the new value.](diagrams/bridge-sync.svg)

## Look at speed

With `+ams_stats`, the number of synchronizations and the callback time are printed at the end.

- The bridge synchronizes with the host at every analog step, or once per tick where the time precision is coarser than the step. The count is roughly the `.tran` stop time divided by the step, plus extra points for A/D crossings and D/A changes. For the sine comparator, 2 µs ÷ 4 ns = 500 against 504 synchronizations.
- Where accuracy allows, a larger `.tran` step means fewer synchronizations. A/D crossings are located by `cross_tol`, independently of the step.
- A signal that changes every clock, connected to a D/A, causes a re-solve at each change. Do not connect signals the analog side does not need.
- `+ams_delta` reduces writes, not synchronizations.
- kirimaspice stops a transient after ITL5 analog steps, 100,000 by default. A run with more points than that needs `.options itl5=<n>` in the netlist, with `n` above the number of analog steps: the `.tran` stop time divided by the step, plus a step for each D/A change, end of a D/A ramp, A/D crossing and source breakpoint, and one more short step per point if the step is not a whole number of ticks. The `grid` case allows 540 for 530 points. Reaching the limit ends the run with `transient step failed; rollback before retry` ([troubleshooting](#troubleshooting)).
- On kirimasim, a probe write takes longer the longer the run has gone on ([kirimasim#198](https://github.com/kurochan001/kirimasim/issues/198)), so a long run with probes is much slower than on Icarus Verilog, as the table below shows. Until that issue is fixed, use `+ams_delta` or fewer probes for long runs on kirimasim.

Wall time of one run of 80,000 synchronizations, an RC behind a D/A that toggles every 10 ns, on Ubuntu 24.04.5 x86-64, with kirimasim 0.5.0 on `main` (`0b725ee0`): the median of three runs ([measurement](notes/review-2026-12-05.md#long-runs-on-kirimasim)).

| Run | kirimasim 0.5.0 | Icarus Verilog 13.0 |
| --- | ---: | ---: |
| Without a probe | 0.63 s | 0.26 s |
| One probe | 38.55 s | 0.17 s |
| One probe, `+ams_delta=0.01` | 0.88 s | Not measured |

## Run the tests

`tests/compare.py` runs the same plugin in both kirimasim and Icarus Verilog 13.0 and compares the observations.

```sh
python3 tests/compare.py --plugin build/kirimasim_ams.vpi \
  --kirimasim kirimasim --iverilog iverilog --vvp vvp \
  --output build/comparison --repeat 5
```

Given the locations of kirimasim and libfst, and with Python 3.12 or later, `iverilog`, `vvp` and zlib findable, CMake registers two CTest suites:

```sh
cmake -S . -B build \
  -DKIRIMASIM_EXECUTABLE="$PWD/../kirimasim/build/dev/src/driver/kirimasim" \
  -DFST_INCLUDE_DIR="$PWD/../kirimasim/build/dev/_deps/libfst-src/src" \
  -DFST_LIBRARY="$PWD/../kirimasim/build/dev/libkirimasim_fstapi.a"
cmake --build build
ctest --test-dir build --no-tests=error --output-on-failure
```

Use the paths of your own checkout. The cases are listed in the README under [Verify the bridge](../README.md#verify-the-bridge).

`python3 tools/check_docs.py` checks the documents: that relative links, links to this repository's `main` on GitHub and anchors exist, ignoring code; that each Japanese translation has as many lines as its English document, or for the license's reading copy the same headings; and that English documents link no Japanese one. It needs only Python 3.12 or later, and CI runs it after `--self-test`, which plants known faults.

## Troubleshooting

Bridge errors have the form `kirimasim-ams: error at tick <time>: <message>`. The common ones and what to do are below; the full list is in the [reference manual](REFERENCE_MANUAL.md#diagnostics).

| Message | What to do |
| --- | --- |
| `supply +ams_netlist=<path> and +ams_scope=<module>` | Give both plusargs |
| `module scope not found: <scope>` | Give the hierarchical name of a module instance, such as `top.io` |
| `no signal <scope>.<name>` | Put the signal named in the netlist directly in the scope. Vector parts and bit selects cannot be used |
| `bridge pin must be one bit: <name>` | Split it into one-bit `wire`s |
| `A/D output must be a writable variable: <name>` | Receive it in a `reg` and pass it on with a continuous assignment |
| `ambiguous case-insensitive name: <name>` | Leave only one name in the scope that differs only in case |
| `a constant independent voltage source is required: <source>` | Give `+ams_drive` a DC voltage source without a transient waveform |
| `mixed-signal operating point did not settle in 64 iterations` | There is feedback between D/A and A/D with no stable point at time zero. Check the initial values or the circuit |
| `a session requires one .TRAN without a sweep` | Keep one `.tran` and remove `.STEP` or extra temperatures |
| `transient step failed; rollback before retry` | kirimaspice could not take an analog step. Its own `[error]` line just above gives the reason. `Transient analysis exceeded ITL5 limit` means the run needs more than ITL5 steps: add `.options itl5=<n>` to the netlist ([Look at speed](#look-at-speed)) |

Other common situations:

- The host's exit status can be 0 even after an error, because a host may exit normally when VPI requests the end. In scripts, look for `kirimasim-ams: error` in the log.
- A mistyped plusarg starting with `+ams_` is ignored, not reported.
- If the HDL ends at once, check that the `.tran` stop time is not too short.
- If the plugin fails to load, check that the loader can find the `kirimaspice_c` and SuiteSparse shared libraries.

## Reporting a problem

Open a GitHub issue from the bug report form, and include:

- The commits of kirimasim-ams, kirimasim and kirimaspice
- The host and its version (`kirimasim --version`, `iverilog -V`) and the OS
- The netlist, the SystemVerilog sources and the command line
- The log of a run with `+ams_stats`
