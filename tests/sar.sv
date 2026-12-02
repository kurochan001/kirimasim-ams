// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  reg above;
  reg [2:0] trial;
  wire b2 = trial[2];
  wire b1 = trial[1];
  wire b0 = trial[0];
  integer conversion;
  integer bit_index;
  always @(above) $display("sample %0d %b", $time, above);
  initial begin
    trial = 0;
    for (conversion = 0; conversion < 8; conversion = conversion + 1) begin
      #3000;
      trial = 0;
      for (bit_index = 2; bit_index >= 0; bit_index = bit_index - 1) begin
        trial[bit_index] = 1;
        #7000;
        if (!above) trial[bit_index] = 0;
        #4000;
      end
      $display("code %0d %0d", $time, trial);
      #64000;
    end
  end
endmodule
