// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// The RC oscillator of oscillator.sv with logic variables in place of the
// reg and the wire: one as the A/D output, one as the D/A input.
`timescale 1ps/1ps
module top;
  logic sense;
  logic drive;
  always_comb drive = ~sense;
  always @(sense) $display("sample %0d %b", $time, sense);
endmodule
