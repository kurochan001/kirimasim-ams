// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  reg sense;
  wire drive = ~sense;
endmodule
