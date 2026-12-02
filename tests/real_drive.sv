// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  real stimulus, cap, source;
  initial begin
    stimulus = 0.75;
    #12345 stimulus = -0.25;
    #700000 stimulus = 1.5;
  end
  always @(cap) $display("rc %0d %.17g %.17g", $time, cap, source);
endmodule
