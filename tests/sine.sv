// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  reg Sense;
  always @(Sense) $display("sample %0d %b", $time, Sense);
endmodule
