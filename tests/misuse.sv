// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Signals that compare.py connects wrongly, one misuse per run.
`timescale 1ps/1ps
module top;
  reg d = 0;         // a D/A input
  reg [1:0] bus = 0; // two bits: not a bridge pin
  wire w = d;        // a net: not writable for an A/D output. Icarus drops it undriven
  reg q;             // an A/D output
  real level = 0.5;  // a real drive
  initial begin
    // The bit patterns of a quiet NaN and of +infinity.
    if ($test$plusargs("nan_at_start")) level = $bitstoreal(64'h7ff8000000000000);
    #10 if ($test$plusargs("infinite")) level = $bitstoreal(64'h7ff0000000000000);
    #10 $finish;
  end
endmodule
