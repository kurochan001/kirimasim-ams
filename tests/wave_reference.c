// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
#include "kirimaspice/transient.h"

#include <stdio.h>
#include <string.h>

int main(int argc, char** argv) {
    if (argc < 2 || argc > 3 || (argc == 3 && strcmp(argv[2], "--early"))) return 2;
    const kirimaspice_drive initial = {"marker", KIRIMASPICE_LOGIC_0};
    kirimaspice_transient* session = NULL;
    kirimaspice_error error = {0};
    if (kirimaspice_transient_begin_file_with_inputs(argv[1], &initial, 1, &session, &error) != KIRIMASPICE_OK)
        goto failed;

    // These are the solver's one-second grid and the two HDL input slots.
    // Advance directly to each committed time without using the VPI pacer.
    const unsigned ticks[] = {0, 1000, 2000, 2500, 3000, 4000, 5000, 6000, 6500, 7000, 8000};
    for (size_t i = 0; i < sizeof(ticks) / sizeof(ticks[0]); ++i) {
        const unsigned tick = argc == 3 && ticks[i] > 1777 ? 1777 : ticks[i];
        // The boundary contract converts integer ticks by multiplication.
        // At 1777 ms a division by 1000 produces a different binary64 time.
        double limit = tick * 1e-3;
        kirimaspice_point p;
        if (kirimaspice_transient_point(session, &p) != KIRIMASPICE_OK) goto failed;
        while (p.time < limit) {
            if (kirimaspice_transient_advance(session, limit, &error) != KIRIMASPICE_OK ||
                kirimaspice_transient_point(session, &p) != KIRIMASPICE_OK)
                goto failed;
        }
        if (p.time != limit || kirimaspice_transient_commit(session, &error) != KIRIMASPICE_OK) goto failed;
        for (size_t j = 0; j < p.node_count; ++j)
            printf("point %u %s %a\n", tick, kirimaspice_transient_node_name(session, j), p.node_voltages[j]);
        if (tick == 1777) break;
        if (tick == 2500 || tick == 6500) {
            const kirimaspice_logic drive = tick == 2500 ? KIRIMASPICE_LOGIC_1 : KIRIMASPICE_LOGIC_0;
            if (kirimaspice_transient_drive(session, "marker", drive, &error) != KIRIMASPICE_OK) goto failed;
        }
    }
    kirimaspice_transient_end(session);
    return 0;
failed:
    fprintf(stderr, "session reference failed: %s\n", error.message);
    kirimaspice_transient_end(session);
    return 1;
}
