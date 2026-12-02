// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  tri pad;
  reg enable, data;
  assign pad = enable ? data : 1'bz;
  kirimasim_ams_gpio io(.pad(pad), .output_enable(enable));
  initial begin
    enable=0; data=0;
    #12345 enable=1;
    #2000000 enable=0;
  end
  always @(pad) $display("pad %0d %b", $time, pad);
  always @(io.sense) $display("sense %0d %b", $time, io.sense);
endmodule
