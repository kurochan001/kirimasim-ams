// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// The D/A changes fall on the 100 ps step grid of grid.cir, so every
// analog point can stay on it. compare.py checks that they do. The last
// ramp ends at the stop time, 53 ns.
`timescale 1ps/1ps
module top;
  reg d;
  real cap;
  initial begin
    d = 0;
    #1000 d = 1;
    #42800 d = 0;
    #8200 d = 1;
  end
  always @(cap) $display("grid %0d %.17g", $time, cap);
endmodule
