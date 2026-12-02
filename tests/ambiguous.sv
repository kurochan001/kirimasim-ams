// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  reg Sense, sENSe;
  initial begin
    #99;
    $display("ambiguous scopes %b %b", Sense, sENSe);
  end
endmodule
