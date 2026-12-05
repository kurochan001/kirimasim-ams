// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
//
// M7 preparation probe. Finds modules that hold a variable named
// ams__cell, lists their objects, and reads and writes real ports and
// a recorded real.
#define _POSIX_C_SOURCE 200809L
#include "vpi_user.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static vpiHandle shells[8];
static int nshells;

static unsigned now(void) {
    s_vpi_time t = {.type = vpiSimTime};
    vpi_get_time(0, &t);
    return t.low;
}

static vpiHandle child(vpiHandle scope, int type, const char* name) {
    vpiHandle it = vpi_iterate(type, scope), h;
    if (!it) return 0;
    while ((h = vpi_scan(it))) {
        if (!strcmp(vpi_get_str(vpiName, h), name)) {
            vpi_free_object(it);
            return h;
        }
    }
    return 0;
}

static int cmp(const void* a, const void* b) {
    return strcmp(*(char* const*)a, *(char* const*)b);
}

static void list(vpiHandle scope, int type, const char* label) {
    char* names[64];
    int n = 0;
    vpiHandle it = vpi_iterate(type, scope), h;
    if (it)
        while ((h = vpi_scan(it)) && n < 64) names[n++] = strdup(vpi_get_str(vpiName, h));
    qsort(names, n, sizeof *names, cmp);
    vpi_printf("  %s:", label);
    for (int i = 0; i < n; ++i) {
        vpi_printf(" %s", names[i]);
        free(names[i]);
    }
    vpi_printf("\n");
}

static void walk(vpiHandle parent) {
    vpiHandle it = vpi_iterate(vpiModule, parent), m;
    if (!it) return;
    while ((m = vpi_scan(it))) {
        if (child(m, vpiReg, "ams__cell")) {
            vpi_printf("marker %s\n", vpi_get_str(vpiFullName, m));
            list(m, vpiReg, "reg");
            list(m, vpiNet, "net");
            list(m, vpiRealVar, "real");
            if (nshells < 8) shells[nshells++] = m;
        }
        walk(m);
    }
}

static double get_real(vpiHandle h) {
    s_vpi_value v = {.format = vpiRealVal};
    vpi_get_value(h, &v);
    return v.value.real;
}

static void put_real(vpiHandle h, double x) {
    s_vpi_value v = {.format = vpiRealVal, .value.real = x};
    vpi_put_value(h, &v, 0, vpiNoDelay);
}

static void put_bit(vpiHandle h, int bit) {
    s_vpi_value v = {.format = vpiScalarVal, .value.scalar = bit ? vpi1 : vpi0};
    vpi_put_value(h, &v, 0, vpiNoDelay);
}

static int scalar(vpiHandle h) {
    s_vpi_value v = {.format = vpiScalarVal};
    vpi_get_value(h, &v);
    return v.value.scalar == vpi1 ? '1' : v.value.scalar == vpi0 ? '0' : v.value.scalar == vpiX ? 'x' : 'z';
}

static vpiHandle find(const char* shell, int type, const char* name) {
    for (int i = 0; i < nshells; ++i)
        if (!strcmp(vpi_get_str(vpiName, shells[i]), shell)) return child(shells[i], type, name);
    return 0;
}

static PLI_INT32 changed(p_cb_data cb) {
    vpi_printf("change %s %u %g\n", vpi_get_str(vpiFullName, cb->obj), now(), cb->value->value.real);
    return 0;
}

static PLI_INT32 at(p_cb_data cb) {
    unsigned t = now();
    vpiHandle vin = find("u_a", vpiRealVar, "vin"), vout = find("u_a", vpiRealVar, "vout");
    vpiHandle q = find("u_a", vpiReg, "ams__q"), rec = find("u_a", vpiRealVar, "ams__v_init");
    vpiHandle d1 = find("u_a", vpiNet, "ams__d_1"), d0 = find("u_a", vpiNet, "ams__d_0");
    if (t == 2) {
        if (vout) put_real(vout, 1.5);
        if (q) put_bit(q, 1);
        if (rec) put_real(rec, 3.25);
        vpi_printf("wrote %u vout=%d q=%d rec=%d\n", t, !!vout, !!q, !!rec);
    } else if (t == 7) {
        vpi_printf("read %u vin=%g d1=%c d0=%c rec=%g\n", t, vin ? get_real(vin) : -1.0, d1 ? scalar(d1) : '?',
                   d0 ? scalar(d0) : '?', rec ? get_real(rec) : -1.0);
    } else if (t == 12) {
        if (vout) put_real(vout, 2.5);
        vpi_printf("wrote %u vout=%d\n", t, !!vout);
    }
    (void)cb;
    return 0;
}

static vpiHandle reg_cb(int reason, PLI_INT32 (*f)(p_cb_data), unsigned delay, vpiHandle obj) {
    static s_vpi_time t;
    static s_vpi_value v;
    t.type = vpiSimTime;
    t.low = delay;
    v.format = vpiRealVal;
    s_cb_data cb = {.reason = reason, .cb_rtn = f, .obj = obj, .time = &t, .value = &v};
    return vpi_register_cb(&cb);
}

static PLI_INT32 start(p_cb_data cb) {
    (void)cb;
    walk(0);
    vpi_printf("shells %d\n", nshells);
    vpiHandle vin = find("u_a", vpiRealVar, "vin");
    vpi_printf("vin handle %d vout handle %d\n", !!vin, !!find("u_a", vpiRealVar, "vout"));
    if (vin) reg_cb(cbValueChange, changed, 0, vin);
    reg_cb(cbAfterDelay, at, 2, 0);
    reg_cb(cbAfterDelay, at, 7, 0);
    reg_cb(cbAfterDelay, at, 12, 0);
    return 0;
}

static void install(void) {
    reg_cb(cbStartOfSimulation, start, 0, 0);
}
void (*vlog_startup_routines[])(void) = {install, 0};
