// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Ticks of 100 ps, coarser than the 2.5 ps analog step of coarse.cir.
`timescale 1ns/100ps
module top;
  reg d = 0;
  real cap;
  initial #0.5 d = 1;
  // The time in ps: $realtime counts in ns and keeps the 100 ps ticks.
  always @(cap) $display("coarse %0d %.17g", $rtoi($realtime * 1000 + 0.5), cap);
endmodule
