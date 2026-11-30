# Pinned QMK patch

`plover-hid-reliable-queue.patch` applies only to QMK commit
`261e936c14c7b732a2fd6c9bd2a5ac4f405a987f` and is qualified by the build script
for the Uni KB2040 / ChibiOS target. Do not apply it as a general transport fix
for other QMK platforms: the new weak transport hook returns failure until a
platform implements queue acceptance.

The HID implementation retains up to 64 key-state transitions. A failed send
leaves the oldest transition pending. The dedicated ChibiOS endpoint atomically
reserves/posts one complete report without waiting or resetting queued reports
when full. Success means acceptance by the USB queue, not receipt by Plover.

Suspend, wake, reset and configuration events discard application-queue history
and schedule the current debounced state, even if no physical key changes.
The ChibiOS USB event handlers already clear endpoint buffers on those session
boundaries. Pending completed strokes are not replayed into a new USB session.
If the 64-entry application queue fills, old application-queue history is dropped
and replaced by current state. Already accepted endpoint reports remain ordered;
current state follows them. This bounds memory and prevents a permanently stale
release; it cannot promise lossless typing through a long stall or disconnect.
An interrupted chord can be lost or incomplete. Check Plover output after recovery.

The unchanged legacy void sender remains source-compatible. The patched HID task
uses the new status-returning hook; the Uni RP2040 build links the strong ChibiOS
implementation. Gemini PR transport and stroke completion are unchanged.

F-08: the ChibiOS USB event queue (`event_queue`, 16 entries) drops an event
in ISR context when full; the callers in `usb_event_cb()` do not retry or
recover. Before this patch, `usb_event_queue_task()` only resynchronized
Plover HID state when a session event (`CONFIGURED`, `UNCONFIGURED`,
`SUSPEND`, `WAKEUP`, `RESET`) was actually dequeued, so a session event
dropped by a full queue produced no resync and could leave the host holding
stale pressed keys after a reset/reconnect. The patch adds:

- `usb_event_is_session_event()`, a pure classifier shared by the dequeue
  loop and the enqueue path, so both agree on which events are
  session-affecting.
- `usb_event_resync_required`, a `static volatile bool` set inside
  `usb_event_queue_enqueue()` when a session-affecting event is dropped.
  It is written only from ISR context (the USB driver callback) and read
  and cleared only from `usb_event_queue_task()` on the main thread. There
  is exactly one writer role and one reader role and neither side performs
  a read-modify-write on it, so a plain `volatile bool` is correct without
  a lock; no ISR-context code takes `osalSysLock()` for this flag.
- `usb_event_dropped_count`, a `static volatile uint16_t` saturating counter
  incremented on every dropped event (session-affecting or not), exposed
  read-only via `usb_event_queue_dropped_count()` (declared in
  `usb_main.h`) for diagnostics. It saturates at `0xFFFF` and never wraps.
- `usb_event_queue_task()` now checks and clears `usb_event_resync_required`
  once after draining the queue, calling `plover_hid_resync()` even on a
  pass that dequeues nothing. This is in addition to, not instead of, the
  existing dequeue-path resync.

A dropped event that is not session-affecting (there is currently no such
event in the pinned ChibiOS `usb_event_cb()` — every event it enqueues is
one of the five session events above) only increments the drop counter and
does not set the latch, so it cannot manufacture a spurious resync; the
classifier exists so the enqueue path stays correct if a future QMK version
starts queuing additional event types.

`scripts/test_firmware.py` compiles the real patched `usb_event_queue_*`
family and `usb_event_queue_task()` straight out of
`tmk_core/protocol/chibios/usb_main.c` (same source-slicing technique as the
`transport` test) against stubbed `usb_device_state_*`/`suspend_wakeup_init`
calls. The `queue` test fills the 16-entry queue, drops a session event,
and asserts `plover_hid_resync()` still fires exactly once and the drop
counter increments; it fails to even compile against the pre-fix patch,
since `usb_event_resync_required`/`usb_event_queue_dropped_count()` do not
exist there. It also drops a non-session event into a full queue and
asserts no resync fires, and presets the counter near `0xFFFF` to prove it
saturates instead of wrapping.

`scripts/build_firmware.py` checks a clean pinned checkout, applies this patch,
runs host fault tests and clean firmware builds, then restores the original
upstream files in a `finally` block. Its manifest hashes the patch and tests.
Manual builds must apply the patch themselves; copying only the keyboard folder
omits the HID fix. QMK and changed files retain their upstream license notices.
