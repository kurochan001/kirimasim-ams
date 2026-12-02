// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Set +ams_scope to this instance. The deck names the D/A input "drive"
// and A/D output "sense". The enable covers all digital drivers on pad.
module kirimasim_ams_gpio(inout wire pad, input wire output_enable);
  timeunit 1s;
  timeprecision 1s;
  wire drive = output_enable ? pad : 1'bz;
  reg sense;
  // A digital driver's normal strength wins while it is enabled. Keeping
  // readback connected also avoids a delta-cycle Z when that driver releases.
  assign (weak1, weak0) pad = sense;
endmodule
