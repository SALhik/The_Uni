#!/usr/bin/env python3
"""Run the pinned, unchanged QMK debounce/HID C algorithms with host stubs.

This is fault injection and a timing model, not an RP2040/USB hardware test.
Usage: python3 reproduce_firmware_edges.py /path/to/pinned/qmk
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

qmk = Path(sys.argv[1]).resolve()
expected = '08c662f286ddfd12a985f57b584b02eca5af0ae6'
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=qmk, text=True).strip() == expected
result = {'qmk_commit': expected, 'scope': 'Unchanged C algorithms; mocked clock and USB transport', 'source_sha256': {}}
with tempfile.TemporaryDirectory(prefix='uni-review-') as tmp:
    d = Path(tmp)
    def put(name, content):
        (d / name).write_text(content)
    for rel, name in [('quantum/debounce/sym_defer_g.c', 'debounce.c'), ('quantum/plover_hid.c', 'plover.c')]:
        content = (qmk / rel).read_bytes()
        (d / name).write_bytes(content)
        result['source_sha256'][rel] = hashlib.sha256(content).hexdigest()
    put('debounce.h', '#include <stdint.h>\n#include <stdbool.h>\ntypedef uint16_t matrix_row_t;\n#define MATRIX_ROWS_PER_HAND 3\n')
    put('timer.h', '#include <stdint.h>\ntypedef uint16_t fast_timer_t;\nextern uint16_t now;\nstatic inline uint16_t timer_read_fast(void){return now;}\nstatic inline uint16_t timer_elapsed_fast(uint16_t t){return now-t;}\n')
    put('debounce_test.c', r'''
#include <stdio.h>
#include "debounce.c"
uint16_t now;
int main(void) {
    matrix_row_t raw[3]={0}, cooked[3]={0};
    int seen_a=0;
    for(now=0;now<=30;now++) {
        uint16_t a=now<25 ? 1 : 0;
        uint16_t b=(now>=4 && now<8)||(now>=12 && now<16)||(now>=20 && now<24) ? 2 : 0;
        uint16_t next=a|b;
        bool changed=next!=raw[0]; raw[0]=next;
        debounce(raw,cooked,changed);
        seen_a |= (cooked[0]&1)!=0;
    }
    printf("{\"a_held_ms\":25,\"debounce_ms\":5,\"a_ever_reported\":%s,\"final_cooked_row\":%u}\n",seen_a?"true":"false",cooked[0]);
    return seen_a ? 1 : 0;
}
''')
    put('plover_hid.h', '#include <stdint.h>\n#include <stdbool.h>\n#define PLV_BTN_COUNT 64\n')
    put('report.h', '#pragma once\n#include <stdint.h>\n#define REPORT_ID_PLOVER_HID 7\ntypedef struct {uint8_t report_id;uint8_t data[8];} report_plover_hid_t;\n')
    put('host.h', '#include "report.h"\nvoid host_plover_hid_send(report_plover_hid_t *report);\n')
    put('compiler_support.h', '#define STATIC_ASSERT _Static_assert\n')
    put('plover_test.c', r'''
#include <stdio.h>
#include "plover.c"
static bool active=true;
static int attempts=0, deliveries=0;
static report_plover_hid_t received;
void host_plover_hid_send(report_plover_hid_t *r) {
    attempts++;
    if(active){received=*r;deliveries++;}
}
int main(void) {
    plover_hid_update(0,true); plover_hid_task();
    active=false;
    plover_hid_update(0,false); plover_hid_task();
    active=true;
    for(int i=0;i<100;i++) plover_hid_task();
    printf("{\"send_attempts\":%d,\"delivered_reports\":%d,\"receiver_key_still_down\":%s,\"dirty_after_drop\":%s}\n",attempts,deliveries,received.data[0]?"true":"false",plover_hid_report_updated?"true":"false");
    return attempts==2 && deliveries==1 && received.data[0]!=0 && !plover_hid_report_updated ? 0 : 1;
}
''')
    for name in ['debounce', 'plover']:
        exe = d / name
        subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-I', str(d), str(d / (name+'_test.c')), '-o', str(exe)], check=True)
        result[name] = json.loads(subprocess.check_output([str(exe)], text=True))
out=Path(__file__).with_name('firmware-edge-results.json')
out.write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
