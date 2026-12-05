// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// M7 preparation: a generated shell is found by a marker variable, and
// real-typed ports and recorded reals are used through VPI. compare.py runs
// it with shell_probe.c in both hosts (docs/notes/m7-shell-probe.md).
`timescale 1ps/1ps
module shell_a(input wire [1:0] d, output wire q, input var real vin, output real vout);
  reg ams__cell = 0;            // marker, not referenced
  wire ams__d_1 = d[1];
  wire ams__d_0 = d[0];
  reg ams__q;
  assign q = ams__q;
  real ams__v_bare;             // recorded real without an initializer, not referenced
  real ams__v_init = 0.0;       // recorded real with an initializer, not referenced
endmodule

module shell_b(input wire d, output wire q);
  reg ams__cell = 0;            // marker, referenced below
  initial if (ams__cell) $display("never");
  reg ams__q;
  assign q = ams__q;
endmodule

module mid(input wire [1:0] d, output wire q, input var real vin, output real vout);
  shell_a u_a(.d(d), .q(q), .vin(vin), .vout(vout));
endmodule

module top;
  reg [1:0] d;
  wire q, q2;
  real vin, vout;
  mid u_mid(.d(d), .q(q), .vin(vin), .vout(vout));
  shell_b u_b(.d(d[0]), .q(q2));
  initial begin
    if ($test$plusargs("dump")) begin
      $dumpfile("shell_probe-icarus.vcd");
      $dumpvars(0, top);
    end
    d = 2'b01;
    vin = 0.25;
    #5 vin = 0.5;
    d = 2'b10;
    #5 $display("top %0t q=%b q2=%b vout=%g", $time, q, q2, vout);
    #5 $display("top %0t q=%b q2=%b vout=%g", $time, q, q2, vout);
    $finish;
  end
endmodule
