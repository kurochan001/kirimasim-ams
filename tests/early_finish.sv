// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  reg sense;
  initial begin
    #1777;
    $display("finish %0d %b", $time, sense);
    $finish;
  end
endmodule
