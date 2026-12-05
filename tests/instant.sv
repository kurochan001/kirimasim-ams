// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// The comparator of instant.cir follows the D/A at once. compare.py checks
// that each change is reported one tick after the D/A change.
`timescale 1ps/1ps
module top;
  reg d, sense;
  initial begin
    d = 0;
    #1000 d = 1;
    #1234 d = 0;
    #3000 d = 1;
  end
  always @(sense) $display("sample %0d %b", $time, sense);
endmodule
