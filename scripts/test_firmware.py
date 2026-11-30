#!/usr/bin/env python3
"""Compile real patched QMK logic with deterministic clock/transport fault injection.

The supplied checkout must have Firmware/patches/plover-hid-reliable-queue.patch
applied. These tests do not replace RP2040/USB/Plover hardware acceptance.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run(qmk):
    with tempfile.TemporaryDirectory(prefix='uni-firmware-test-') as tmp:
        d = Path(tmp)
        def put(name, body):
            (d / name).write_text(body)
        put('debounce.c', (qmk / 'quantum/debounce/sym_defer_pk.c').read_text())
        put('plover.c', (qmk / 'quantum/plover_hid.c').read_text())
        put('debounce.h', '#include <stdint.h>\n#include <stdbool.h>\ntypedef uint16_t matrix_row_t;\n#define MATRIX_ROWS_PER_HAND 3\n#define MATRIX_COLS 11\n#define MATRIX_ROW_SHIFTER 1U\n')
        put('timer.h', '#include <stdint.h>\ntypedef uint16_t fast_timer_t;\nextern uint16_t now;\nstatic inline uint16_t timer_read_fast(void){return now;}\n#define TIMER_DIFF_FAST(a,b) ((uint16_t)((a)-(b)))\n')
        put('util.h', '#define MIN(a,b) ((a)<(b)?(a):(b))\n')
        put('debounce_test.c', r'''
#include <assert.h>
#include <stdio.h>
#include "debounce.c"
uint16_t now;
int main(void) {
    matrix_row_t raw[3]={0}, cooked[3]={0};
    for (int cycle=0; cycle<2; ++cycle) {
        int down=-1, up=-1;
        for(int t=0;t<=60;t++) {
            now=(uint16_t)((cycle ? 65530 : 0)+t);
            uint16_t a=t<25 ? 1 : 0;
            uint16_t b=(t>=4 && t<8)||(t>=12 && t<16)||(t>=20 && t<24) ? 2 : 0;
            uint16_t next=a|b;
            bool changed=next!=raw[0]; raw[0]=next;
            debounce(raw,cooked,changed);
            if((cooked[0]&1) && down<0) down=t;
            if(down>=0 && !(cooked[0]&1) && up<0) up=t;
        }
        assert(down==5 && up==30 && cooked[0]==0);
    }
    puts("per-key noisy-neighbor press/release and timer rollover: PASS");
}
''')
        put('plover_hid.h', '#include <stdint.h>\n#include <stdbool.h>\n#define PLV_BTN_COUNT 64\n')
        put('report.h', '#pragma once\n#include <stdint.h>\n#define REPORT_ID_PLOVER_HID 7\ntypedef struct {uint8_t report_id;uint8_t data[8];} report_plover_hid_t;\n')
        put('host.h', '#include "report.h"\nbool host_plover_hid_try_send(report_plover_hid_t *report);\n')
        put('compiler_support.h', '#define STATIC_ASSERT _Static_assert\n')
        put('plover_test.c', r'''
#include <assert.h>
#include <stdio.h>
#include "plover.c"
static bool active=true;
static report_plover_hid_t received, history[512];
static int deliveries;
bool host_plover_hid_try_send(report_plover_hid_t *r) {
    if(!active) return false;
    received=*r; history[deliveries++]=*r; return true;
}
static void drain(void){for(int i=0;i<100;i++) plover_hid_task(); assert(pending_count==0);}
int main(void) {
    plover_hid_update(64,true); assert(pending_count==0);
    plover_hid_update(0,true); plover_hid_task(); assert(received.data[0]==128);
    active=false; plover_hid_update(0,false);
    for(int i=0;i<100;i++) plover_hid_task(); assert(pending_count==1);
    active=true; drain(); assert(received.data[0]==0);
    // A complete chord survives short backpressure, in order.
    int base=deliveries; active=false;
    plover_hid_update(0,true); plover_hid_update(1,true);
    plover_hid_update(0,false); plover_hid_update(1,false);
    plover_hid_task(); assert(pending_count==4);
    active=true; drain();
    assert(deliveries==base+4);
    assert(history[base].data[0]==128 && history[base+1].data[0]==192);
    assert(history[base+2].data[0]==64 && history[base+3].data[0]==0);
    // Reconfiguration discards stale transitions but sends current held state.
    active=false; plover_hid_update(0,true); plover_hid_update(0,false);
    plover_hid_update(63,true); plover_hid_resync(); assert(pending_count==1);
    active=true; drain(); assert(received.data[0]==0 && received.data[7]==1);
    plover_hid_update(63,false); drain();
    // No physical change is needed to restore all-up after a receiver reset.
    received.data[0]=128; plover_hid_resync(); drain(); assert(received.data[0]==0);
    // Overflow remains bounded and eventually restores final physical state.
    active=false;
    for(int i=0;i<200;i++){plover_hid_update(0,(i%2)==0);plover_hid_task();assert(pending_count<=64);}
    active=true; drain(); assert(received.data[0]==0);
    puts("HID failed-release retry, ordered chord, session resync, invalid button and overflow: PASS");
}
''')
        # Compile the actual ChibiOS sender, isolating only the operating-system API.
        source = (qmk / 'tmk_core/protocol/chibios/usb_main.c').read_text()
        start = source.index('bool host_plover_hid_try_send(')
        end = source.index('\n}\n', start) + 3
        put('transport.c', source[start:end])
        put('transport_test.c', r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include "report.h"
#define USB_ACTIVE 1
#define USB_ENDPOINT_IN_PLOVER_HID 0
#define TIME_IMMEDIATE 0
#define MSG_OK 0
static int locked, state=USB_ACTIVE, reserves, posts, reserve_result=MSG_OK;
typedef struct {bool suspended, full;uint8_t *ptr;uint8_t storage[9];} output_buffers_queue_t;
typedef struct {struct {void *usbp;} config;output_buffers_queue_t obqueue;} usb_endpoint_in_t;
usb_endpoint_in_t usb_endpoints_in[1];
static void osalSysLock(void){assert(!locked);locked=1;}
static void osalSysUnlock(void){assert(locked);locked=0;}
static int usbGetDriverStateI(void *p){(void)p;assert(locked);return state;}
static bool obqIsFullI(output_buffers_queue_t *q){assert(locked);return q->full;}
static int obqGetEmptyBufferTimeoutS(output_buffers_queue_t *q,int t){assert(locked && t==0);reserves++;if(reserve_result!=MSG_OK)return reserve_result;q->ptr=q->storage;return MSG_OK;}
static void obqPostFullBufferS(output_buffers_queue_t *q,size_t n){assert(locked && n==9);posts++;q->ptr=0;q->full=true;}
#include "transport.c"
int main(void){
 report_plover_hid_t r={.report_id=7,.data={128}};
 output_buffers_queue_t *q=&usb_endpoints_in[0].obqueue;
 state=0;assert(!host_plover_hid_try_send(&r));assert(!locked && reserves==0);
 state=1;q->suspended=true;assert(!host_plover_hid_try_send(&r));assert(reserves==0);
 q->suspended=false;assert(host_plover_hid_try_send(&r));assert(!locked && reserves==1 && posts==1);
 r.data[0]=0;
 for(int i=0;i<100;i++)assert(!host_plover_hid_try_send(&r));
 assert(!locked && reserves==1 && posts==1 && q->storage[1]==128);
 q->full=false;assert(host_plover_hid_try_send(&r));assert(q->storage[1]==0);
 // A buffer request can fail without the queue reporting full, e.g. MSG_RESET
 // when a suspend resets the queue; the report must stay unsent and retryable.
 int before=posts; q->full=false; reserve_result=-2;
 assert(!host_plover_hid_try_send(&r));assert(!locked && posts==before);
 reserve_result=MSG_OK;assert(host_plover_hid_try_send(&r));assert(!locked && posts==before+1);
 puts("ChibiOS sender inactive/suspended/full/reset-reservation retry without queue reset: PASS");
}
''')
        # Compile the actual ChibiOS event queue and task dispatcher, isolating
        # only the USB device-state/suspend API and the Plover HID resync hook.
        queue_start = source.index('#define USB_EVENT_QUEUE_SIZE')
        task_start = source.index('void usb_event_queue_task(void) {')
        queue_end = source.index('\n}\n', task_start) + 3
        put('queue.c', source[queue_start:queue_end])
        put('queue_test.c', r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
typedef enum {
    USB_EVENT_RESET = 0, USB_EVENT_ADDRESS = 1, USB_EVENT_CONFIGURED = 2,
    USB_EVENT_UNCONFIGURED = 3, USB_EVENT_SUSPEND = 4, USB_EVENT_WAKEUP = 5,
    USB_EVENT_STALLED = 6
} usbevent_t;
typedef enum { USB_PROTOCOL_BOOT = 0, USB_PROTOCOL_REPORT = 1 } usb_hid_protocol_t;
static struct { uint8_t configuration; } USBD1;
#define USB_DRIVER USBD1
static int reset_calls, resync_calls;
void usb_device_state_set_suspend(bool c, uint8_t n) { (void)c; (void)n; }
void usb_device_state_set_resume(bool c, uint8_t n) { (void)c; (void)n; }
void usb_device_state_set_configuration(bool c, uint8_t n) { (void)c; (void)n; }
void usb_device_state_set_reset(void) { reset_calls++; }
void usb_device_state_set_protocol(usb_hid_protocol_t p) { (void)p; }
void suspend_wakeup_init(void) {}
#define PLOVER_HID_ENABLE
void plover_hid_resync(void) { resync_calls++; }
#include "queue.c"
int main(void) {
    // Baseline: a session event that dequeues normally still resyncs once,
    // exactly as before this fix -- the fix must not touch this path.
    usb_event_queue_init();
    assert(usb_event_queue_enqueue(USB_EVENT_CONFIGURED));
    usb_event_queue_task();
    assert(resync_calls == 1 && usb_event_queue_dropped_count() == 0);
    // Saturate the queue with a non-session event, then force a
    // session-affecting event to be dropped in "ISR" context. The dropped
    // event never reaches the switch in usb_event_queue_task(), so only a
    // latch set by usb_event_queue_enqueue() can still recover it.
    usb_event_queue_init();
    resync_calls = 0; usb_event_dropped_count = 0; reset_calls = 0;
    for (int i = 0; i < USB_EVENT_QUEUE_SIZE - 1; i++) assert(usb_event_queue_enqueue(USB_EVENT_ADDRESS));
    assert(usb_event_queue_dropped_count() == 0);
    assert(!usb_event_queue_enqueue(USB_EVENT_RESET));
    assert(usb_event_queue_dropped_count() == 1);
    usb_event_queue_task();
    assert(resync_calls == 1);
    assert(reset_calls == 0); // the dropped RESET's handler never ran
    // A dropped non-session event must not manufacture a spurious resync.
    usb_event_queue_init();
    resync_calls = 0; usb_event_dropped_count = 0;
    for (int i = 0; i < USB_EVENT_QUEUE_SIZE - 1; i++) assert(usb_event_queue_enqueue(USB_EVENT_ADDRESS));
    assert(!usb_event_queue_enqueue(USB_EVENT_STALLED));
    assert(usb_event_queue_dropped_count() == 1);
    // The saturating drop counter never wraps, checked here while the queue
    // is still full so these enqueue attempts keep being dropped.
    usb_event_dropped_count = 0xFFFE;
    assert(!usb_event_queue_enqueue(USB_EVENT_STALLED));
    assert(usb_event_queue_dropped_count() == 0xFFFF);
    assert(!usb_event_queue_enqueue(USB_EVENT_STALLED));
    assert(usb_event_queue_dropped_count() == 0xFFFF);
    usb_event_queue_task();
    assert(resync_calls == 0);
    puts("USB event queue overflow latches exactly one resync and ignores non-session drops: PASS");
}
''')

        results = {}
        for name in ('debounce', 'plover', 'transport', 'queue'):
            binary = d / name
            subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-I', str(d), str(d / f'{name}_test.c'), '-o', str(binary)], check=True)
            results[name] = subprocess.check_output([str(binary)], text=True).strip()
        return results


if __name__ == '__main__':
    result = run(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
