// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ms/1ms
module top;
  real wave_source, wave_cap, wave_ref;
  reg marker;
  always @(wave_cap) begin
    if ($test$plusargs("probe_trace"))
      $display("volts %0d %.17g %.17g %.17g", $time, wave_cap, wave_source, wave_ref);
  end
  initial begin
    if ($test$plusargs("finish_early")) begin
      #1777 $finish;
    end
  end
  initial begin
    marker = 0;
    #2500 marker = 1;
    #4000 marker = 0;
  end
endmodule
