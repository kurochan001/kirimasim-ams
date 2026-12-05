#!/bin/sh
# Copyright (c) 2026 The kirimasim-ams Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
#
# Runs the M7 shell probe in kirimasim and Icarus Verilog 13.0.
#   VPI_INCLUDE_DIR  directory with vpi_user.h (kirimasim's src/kernel/include)
#   KIRIMASIM        the kirimasim executable
#   ICARUS_BIN       directory with iverilog and vvp
#   PLUGIN_LDFLAGS   extra link flags; "-undefined dynamic_lookup" on macOS
# The first argument is the output directory (default build/m7-shell-probe).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
out=${1:-build/m7-shell-probe}
mkdir -p "$out"
out=$(cd "$out" && pwd)
cc -std=c11 -Wall -Wextra -shared -fPIC ${PLUGIN_LDFLAGS:-} -I"$VPI_INCLUDE_DIR" \
  "$here/shell_probe.c" -o "$out/shell_probe.vpi"
cd "$out"
"$ICARUS_BIN/iverilog" -g2012 -s top -o shell.vvp "$here/shell.sv"
"$ICARUS_BIN/vvp" -M"$out" -mshell_probe shell.vvp +dump > icarus.log 2>&1 || true
"$KIRIMASIM" --top=top --vpi="$out/shell_probe.vpi" --wave="$out/shell_kirimasim.vcd" \
  "$here/shell.sv" > kirimasim.log 2>&1 || true
"$ICARUS_BIN/iverilog" -g2012 -s top -o real_port_net.vvp "$here/real_port_net.sv" \
  > real_port_net-icarus.log 2>&1 || true
"$KIRIMASIM" --top=top "$here/real_port_net.sv" > real_port_net-kirimasim.log 2>&1 || true
for log in icarus.log kirimasim.log real_port_net-icarus.log real_port_net-kirimasim.log; do
  echo "== $log"
  grep -v '^kirimasim: info' "$log" || true
done
