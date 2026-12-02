// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ns/1ns
module top;
  reg a;
  reg b;
  wire n = a;
  initial begin a = 0; b = 0; end
  always @(posedge a) $display("observed a %0d", $time);
  always @(posedge b) $display("observed b %0d", $time);
endmodule
