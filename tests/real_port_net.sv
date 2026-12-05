// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// A real input port without var, passed down to another module's port.
// kirimasim runs it; Icarus Verilog 13.0 rejects it at elaboration.
// compare.py checks both, as docs/notes/m7-shell-probe.md records.
`timescale 1ps/1ps
module shell_a(input var real vin, output real vout);
  always @(vin) $display("shell %0t vin=%g", $time, vin);
  initial #3 vout = 1.5;
endmodule

module mid(input real vin, output real vout);
  shell_a u_a(.vin(vin), .vout(vout));
endmodule

module top;
  real vin, vout;
  mid u_mid(.vin(vin), .vout(vout));
  initial begin
    vin = 0.25;
    #5 vin = 0.5;
    #5 $display("top %0t vout=%g", $time, vout);
  end
endmodule
