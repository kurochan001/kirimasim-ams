// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
`timescale 1ps/1ps
module top;
  real drive_a, drive_b, sense_a, sense_b, cap;
  initial begin
    drive_a = 0.75;
    drive_b = -0.25;
    #12345;
    drive_a = 9.0;
    drive_b = -9.0;
    drive_a <= 2.5;
    drive_b <= 1.5;
    #700000;
    drive_b <= -1.0;
    drive_a <= 1.0;
  end
  always @(cap) $display("pair %0d %.17g %.17g %.17g", $time, cap, sense_a, sense_b);
endmodule
