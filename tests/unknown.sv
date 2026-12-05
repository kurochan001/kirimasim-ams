// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// X in both directions. d starts as X, so the D/A drives its out_undef from
// the operating point, and the A/D, between its thresholds, replaces the 0
// of q with X.
`timescale 1ps/1ps
module top;
  reg d;
  reg q = 0;
  real level;
  initial begin
    #1 $display("unknown start %b %.17g", q, level);
    #999 d = 0;
    #2000 d = 1;
    #2000 d = 1'bx;
    #2000 d = 0;
  end
  always @(q) $display("unknown q %0d %b", $time, q);
  always @(level) $display("unknown level %0d %.17g", $time, level);
endmodule
