# M7 preparation: shell markers and real ports

[日本語](m7-shell-probe.ja.md) · [Extension plan](extension-plan.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

M7 of the [extension plan](extension-plan.md) finds generated shells by a marker variable and exchanges real values through `real`-typed ports. The two points the plan said to check first were checked on 2026-12-05 in both kirimasim and Icarus Verilog 13.0. Both work, with two conditions: the shell's variables need initializers, and Icarus Verilog has one restriction on passing `real` ports.

## Environment

| Item | Detail |
| --- | --- |
| OS and hardware | Ubuntu 24.04.5 LTS, x86-64, 2 cores, 7 GiB memory (a cloud Linux workspace) |
| Compiler | GCC 13.3.0 |
| kirimasim | 0.4.1 (commit `81e6e9f2`), built with the release preset and `-DKIRIMASIM_WITH_Z3=OFF -DKIRIMASIM_WITH_DPI=OFF` |
| Icarus Verilog | 13.0 (stable), built from tag `v13_0` (`dfeee909`), as CI does |
| Probe | [`shell_probe.c`](m7-shell-probe/shell_probe.c), built with GCC 13.3.0 against kirimasim's `src/kernel/include/vpi_user.h` |

Nothing was run on macOS.

## What was checked

The test design is [`shell.sv`](m7-shell-probe/shell.sv). It has two shell-shaped modules, one two levels down (`top.u_mid.u_a`) and one directly under the top (`top.u_b`). At startup the probe iterates modules recursively and treats a module holding a `reg` named `ams__cell` as a shell. It then reads and writes `real` ports and variables.

| # | Check | kirimasim | Icarus Verilog 13.0 | In M7 |
| --- | --- | --- | --- | --- |
| 1 | Find a shell by an unreferenced marker `reg ams__cell = 0;` | Found | Found | Usable as is |
| 2 | Find a shell by a referenced marker | Found | Found | — |
| 3 | Order of module iteration | `top.u_mid.u_a`, `top.u_b` | `top.u_b`, `top.u_mid.u_a` | Differs by host; M9 orders instances by hierarchical name |
| 4 | Watch and read an `input var real` port as a `vpiRealVar` in the shell's scope | Changes reported at 0 ps and 5 ps; 0.5 read at 7 ps | Same | Usable |
| 5 | Write an `output real` port | Values written at 2 ps and 12 ps reach the top: 1.5 at 10 ps, 2.5 at 15 ps | Same | Usable |
| 6 | Read per-bit `wire`s and write a `reg` in the shell | `ams__d_1`=1 and `ams__d_0`=0 read; 1 written to `ams__q` reaches the top's `q` | Same | Usable |
| 7 | `real ams__v_bare;` with no initializer and no reference | Kept: visible through VPI and in the VCD | Removed: not visible through VPI, not in the VCD | Initialize every variable in the shell |
| 8 | `real ams__v_init = 0.0;`, initialized and unreferenced | Kept; 3.25 written at 2 ps is in the VCD | Same | Use this form for recorded `real`s |
| 9 | Pass an `input real` port without `var` on to a lower module's port ([`real_port_net.sv`](m7-shell-probe/real_port_net.sv)) | Works | Error: `input port vin is coerced to inout`, `No support for connecting real inout ports` | Declare the shell's real inputs `input var real`; document the restriction on passing them within users' hierarchies |

Small extra checks varied the port declarations. A shell's own `input real` without `var` worked on both hosts when its parent drove it from a variable or an `input var real` port. `input wire real` is an Icarus Verilog extension, and kirimasim rejected it, as the standard requires.

## Changes to the plan

- M7 work item 3: initialize every variable in the shell (the marker and recorded `real`s), and declare real input ports `input var real`.
- Risks table: the rows for the marker and for `real` ports now state these results.
- M9 work item 4: the reason for ordering instances by hierarchical name now cites the differing iteration order.

## Reproducing

Build kirimasim and have Icarus Verilog 13.0, then run this in the repository, with your own paths. On macOS also pass `PLUGIN_LDFLAGS="-undefined dynamic_lookup"`.

```sh
VPI_INCLUDE_DIR="$PWD/../kirimasim/src/kernel/include" \
KIRIMASIM="$PWD/../kirimasim/build/release/src/driver/kirimasim" \
ICARUS_BIN=/path/to/icarus/bin \
sh docs/notes/m7-shell-probe/run.sh build/m7-shell-probe
```

[`run.sh`](m7-shell-probe/run.sh) builds the probe, runs `shell.sv` in both hosts, runs `real_port_net.sv` in kirimasim, compiles it with Icarus Verilog's `iverilog` and prints the logs. The VCD files stay in the output directory.
