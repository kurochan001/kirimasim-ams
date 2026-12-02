// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  reg sense;
  wire drive = ~sense;
  always @(sense) $display("sample %0d %b", $time, sense);
endmodule
