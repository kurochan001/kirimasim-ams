// Copyright (c) 2026 The kirimasim-ams Authors
// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
#include "vpi_user.h"
#include <stdio.h>
static vpiHandle a, b, n;
static unsigned tick(void) {
    s_vpi_time time = {.type = vpiSimTime};
    vpi_get_time(0, &time);
    return time.low;
}
static vpiHandle regcb(int reason, PLI_INT32 (*func)(p_cb_data), unsigned delay, vpiHandle obj) {
    s_vpi_time time = {.type = vpiSimTime, .low = delay};
    s_cb_data cb = {.reason = reason, .cb_rtn = func, .obj = obj, .time = &time};
    return vpi_register_cb(&cb);
}
static PLI_INT32 never(p_cb_data cb) {
    (void)cb;
    vpi_printf("cancel FAILED\n");
    return 0;
}
static PLI_INT32 finish(p_cb_data cb) {
    (void)cb;
    vpi_printf("finish request %u\n", tick());
    vpi_control(vpiFinish, 0);
    return 0;
}
static PLI_INT32 changed(p_cb_data cb) {
    vpi_printf("change %s %u\n", vpi_get_str(vpiName, cb->obj), tick());
    return 0;
}
static PLI_INT32 deposit(p_cb_data cb) {
    (void)cb;
    s_vpi_value val = {.format = vpiIntVal, .value.integer = 1};
    s_vpi_time delay = {.type = vpiSimTime, .low = 2};
    vpi_printf("deposit %u\n", tick());
    vpi_put_value(a, &val, 0, vpiNoDelay);
    vpi_put_value(b, &val, &delay, vpiPureTransportDelay);
    return 0;
}
static PLI_INT32 readonly(p_cb_data cb) {
    (void)cb;
    vpiHandle pending = regcb(cbAfterDelay, never, 4, 0);
    vpi_printf("removed %d\n", pending ? vpi_remove_cb(pending) : -1);
    regcb(cbAfterDelay, deposit, 3, 0);
    regcb(cbAfterDelay, finish, 7, 0);
    return 0;
}
static PLI_INT32 start(p_cb_data cb) {
    (void)cb;
    a = vpi_handle_by_name("top.a", 0);
    b = vpi_handle_by_name("top.b", 0);
    n = vpi_handle_by_name("top.n", 0);
    vpi_printf("start %d %d %d\n", a != 0, b != 0, n != 0);
    regcb(cbValueChange, changed, 0, a);
    regcb(cbValueChange, changed, 0, n);
    regcb(cbReadOnlySynch, readonly, 0, 0);
    return 0;
}
static PLI_INT32 done(p_cb_data cb) {
    (void)cb;
    vpi_printf("end %u\n", tick());
    return 0;
}
static void install(void) {
    regcb(cbStartOfSimulation, start, 0, 0);
    regcb(cbEndOfSimulation, done, 0, 0);
}
void (*vlog_startup_routines[])(void) = {install, 0};
