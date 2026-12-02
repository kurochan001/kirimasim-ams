// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
#include "fstapi.h"

#include <inttypes.h>
#include <stdio.h>
#include <string.h>

struct signal_info {
    fstHandle handle;
    int real;
};

static void sample(void* context, uint64_t tick, fstHandle handle, const unsigned char* value) {
    const struct signal_info* signal = context;
    if (handle != signal->handle) return;
    if (signal->real) {
        double volts;
        memcpy(&volts, value, sizeof(volts));
        printf("%" PRIu64 " %a\n", tick, volts);
    } else {
        printf("%" PRIu64 " %c\n", tick, (char)value[0]);
    }
}

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    fstReaderContext* reader = fstReaderOpen(argv[1]);
    if (!reader) return 1;
    struct signal_info signal = {0, 0};
    int matches = 0;
    struct fstHier* entry;
    while ((entry = fstReaderIterateHier(reader))) {
        if (entry->htyp == FST_HT_VAR && !strcmp(entry->u.var.name, argv[2])) {
            ++matches;
            signal.handle = entry->u.var.handle;
            signal.real = entry->u.var.typ == FST_VT_VCD_REAL;
        }
    }
    if (matches == 1) {
        fstReaderSetFacProcessMask(reader, signal.handle);
        fstReaderIterBlocksSetNativeDoublesOnCallback(reader, 1);
        fstReaderIterBlocks(reader, sample, &signal, NULL);
    }
    fstReaderClose(reader);
    return matches == 1 ? 0 : 1;
}
