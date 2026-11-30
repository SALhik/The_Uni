# Final bare-PCB ordering review — 18 November 2026

**Verdict: the current carrier is suitable for a small engineering-prototype order. I found no electrical or fabrication defect requiring a carrier redesign before that order.** This is not a claim that every switch family will fit, or that an assembled keyboard has been tested. The user is ordering only the bare circuit board, with no supplier assembly and no plates/backplate.

The remaining material uncertainty is the exact switch SKU, which has not been chosen. Ordering now accepts that switch fit and soldering will be established on this prototype. If avoiding any possibility of a second PCB revision matters more than receiving prototypes soon, choose and check an actual switch first.

## Worth fixing or deciding

### 1. Small silkscreen: a real but non-blocking print-quality issue

The main board contains 0.8 mm-high U1 pin labels, test-pad labels and `NO PIN 24`; `PIN1` and the plate-set compatibility line are 0.9 mm high. Switch/diode reference labels are 0.8 mm high with 0.12 mm strokes. JLCPCB currently publishes 1.0 mm minimum character height and 0.15 mm minimum line width. These small labels may print poorly even though the project DRC passes: its text-height threshold is only 0.8 mm and its thickness threshold is 0.08 mm.

Evidence: `unisplit_orthosteno.kicad_pcb:21417` (`NO PIN 24`), `:21645` (`PIN1`), and `unisplit_orthosteno.kicad_pro:159`. The larger `KB2040 THIS FACE`, component-facing instruction, USB arrow and revision mark are present and visible in the bottom rendering.

**Recommendation:** enlarge the important orientation/test labels and use at least 0.15 mm strokes on a subsequent artwork revision, or before this order if label readability matters. Reposition rather than merely scale text into pads; rerun DRC and regenerate the ZIP after any change. This is not an electrical ordering blocker. No design changes were made during this review, so the existing ZIP remains the checked package.

### 2. Choose switches before making fit guarantees

The universal footprint is a through-hole solder footprint, not a hot-swap footprint. Each of its 28 shared pad-1 holes is 2.06 mm round, in a 2.84 mm land. The nominal annulus is 0.39 mm. The large hole was intentional and eliminates an earlier plated-slot manufacturing problem; it also leaves more lateral freedom and needs more solder around thin contacts.

The central locator holes are 3.9878 mm in the source and export as 3.988 mm. Other pin/locator openings serve the different switch families. These dimensions do not establish compatibility with every product sold as MX, Alps or Choc. A housing, locator or terminal can differ even when the marketing family name matches. Plate-free assembly particularly needs alignment support while soldering.

**Recommendation:** obtain a few samples of the intended switch and test body seating, contact alignment, retention and solder fill on the prototype before buying all switches or ordering a larger PCB batch. Do not enlarge all shared holes or simplify the footprint without choosing which families must remain supported.

### 3. Keep the KB2040 mounting arrangement

Buy the **Adafruit KB2040, product ID 5302**, which is the module this carrier and firmware target. Similar Pro Micro-shaped controllers need their own pinout and mechanical review.

| Item | Checked requirement |
| --- | --- |
| Controller | RP2040; 3.3 V logic; 8 MB flash; USB-C |
| Module PCB body | 33.02 × 17.78 mm in the referenced official CAD |
| Published product envelope | Approximately 35.0 × 17.8 × 4.9 mm including protruding components/connector; use this larger envelope for packaging |
| Carrier header pattern | Two 12-position rows, 2.54 mm pitch, 15.24 mm row-centre spacing |
| Carrier header drills | 23 plated holes, 1.092 mm nominal |
| Key position | RAW / U1 pad 24 deliberately has **no hole** |
| Mounting face | Carrier back face; module components face away from the carrier |
| USB direction | Toward the top carrier edge, following the back-face USB arrow |

Use two straight header strips with the RAW-position pin removed, or an appropriately keyed socket arrangement. Do not ask the fabricator to add the missing hole. Do not flush-solder the module's castellated edges onto this carrier. The project assumes approximately 2.54 mm insulating spacing beneath the module; header pitch alone does not guarantee that board-to-board spacing. A socket pair can be substantially taller, so select the actual connector stack before designing the case. Keep solder tails clear and keep the module's power-protection bypass open.

The module also has extra USB D+/D− holes outside the ordinary 12-per-side interface. Align by the named pins and the carrier's pin-1/USB marks; do not shift the header by one position to include those extra holes. If sockets are used, physically block the RAW socket position to preserve the orientation key.

The current files provide the required power regulation and USB interface through the KB2040 module; this carrier does not need a second USB-C connector, a separate RP2040 power supply or USB routing added to it.

## Fresh verification results

These checks were executed against the current files, rather than accepting earlier reports.

| Check | Result |
| --- | --- |
| KiCad version | 10.0.6 |
| Main schematic ERC, all configured severities | 0 findings |
| Main DRC with fresh zone refill, all-track errors and schematic parity | 0 violations, 0 unconnected items, 0 parity issues |
| Main DRC using stored zone fill | 0 violations, 0 unconnected items, 0 parity issues |
| Seven mechanical-board DRCs | All 0 findings; useful future reference, not proof of solid-model fit |
| Independent schematic/PCB audit | 50 nets, 138 logical pins, 28 unique switch positions; pass |
| Matrix and firmware mapping | 3 rows × 11 columns, 28 populated positions, COL2ROW; pass |
| Approved SMT identities and placements | All 28 diodes and the reset switch match; pass, although supplier assembly is outside this order |
| Manufacturing geometry audit | Pass |
| Design-check regression suite | 14 tests pass, including deliberately malformed BOM/placement/geometry cases |
| Fabrication manifest | All 29 recorded source hashes and 63 output hashes match |
| Four existing Gerber ZIPs | Valid CRCs; every archive member matches its package directory |
| Independently regenerated main Gerbers and drills | All 11 fabrication layers/drill files match the existing package after removing timestamps |
| Firmware source and four UF2 hashes | Match their manifest; firmware was not rebuilt or exercised on hardware in this review |
| Visual examination | Fresh front and mirrored-back plots reviewed for routing, outline, orientation marks, diode marks and test access |

The first sandboxed main zone-refill command aborted in macOS application registration called by KiCad's zone-fill UI code. The same command subsequently completed outside the sandbox with zero findings. The successful `main-drc.json` is the final evidence; the initial abort is retained in `check-results.json`. No source board was saved or changed by DRC.

The checks use the project's configured rules. There are no explicit DRC exclusions on the carrier. Some contextual checks are intentionally disabled, including holes inside courtyards for the hybrid switch footprint; a clean DRC is therefore not a physical switch-fit test. The small silkscreen finding above is also outside the stricter supplier text guidance.

## Fabrication and mechanical observations

- One closed carrier outer profile; nominal outline dimensions approximately **247.65 × 76.20 mm**.
- All 458 routed track segments are 0.25 mm wide. Configured minimum clearance is 0.20 mm and copper-to-edge clearance is 0.30 mm.
- 31 vias, each with a 0.4 mm drill. The exported plated drill count is 200 total.
- The plated drill totals are 31 vias + 23 headers + 56 contact holes at 1.2 mm + 56 at 1.47 mm + 28 shared holes at 2.06 mm + 6 mounting holes = **200**.
- 112 NPTH features: 28 small locator holes, 56 routed locator slots and 28 central locator holes. The 56 slots are 1.75 × 2.17 mm. There are **zero plated slots**.
- The closest circular pad-drill edge spacing is approximately 0.49156 mm, exceeding the supplier's published 0.45 mm pad-hole spacing. The carrier PTH lands have at least approximately 0.3302 mm nominal annulus, excluding vias; the larger shared holes have 0.39 mm.
- Six 2.2 mm plated mounting holes are intentionally grounded. Future M2 screw heads/spacer bodies must stay within the documented 3.8 mm envelope near switches. Do not countersink these holes.
- 17 undrilled back-side test pads cover GND, 3V3, reset and every matrix line. Three back-side fiducials are present. These board-only features correctly stay out of assembly BOM/POS files.

## What to upload and select

Upload **`jlcpcb/prototype/main-gerbers.zip`**. Do not use the older `jlcpcb/gerber/gerber-Uni-v2.zip` or a plate ZIP. Fresh export comparison establishes that the existing prototype ZIP represents the current carrier geometry.

| Order field | Selection |
| --- | --- |
| Service | Bare PCB fabrication; SMT assembly off |
| Material | FR-4 |
| Copper layers | 2 |
| Thickness | 1.6 mm |
| Outer copper | 1 oz |
| Surface finish | ENIG, matching the controlled design and flat test-pad requirement |
| Mask / legend | Green solder mask / white silkscreen |
| Profile | Approximately 247.65 × 76.20 mm; retain the shaped outer outline |
| Stencil / BOM / placement file | Not needed for this bare-board order |

Inspect the fabricator's upload preview before payment: verify the shaped outline, separate PTH and NPTH data, 56 small routed NPTH slots, 28 large round shared contact holes and the absent RAW header hole. Fabricator-specific CAM acceptance has not been observed in this review. No order was submitted.

The package manifest still describes the original export as an uncontrolled engineering build from a dirty tree. Its recorded hashes all match today, so this is a provenance limitation rather than a stale-geometry problem. A clean tagged package is useful for a future controlled release, but is not necessary to establish the geometry of this personal prototype order.

## Checks for later assembly

Hand-solder **28 SOD-123 1N4148W diodes** (approved BOM identity C81598) and the matching reset switch (TS-1187A-B-A-B, C318884), or recheck any substituted part. Put every diode's cathode stripe on marked pad 1 / the row net. Power from USB only after checking the module orientation, solder bridges and 3V3-to-GND resistance; use current-limited first power as described in the acceptance guide. Test all 28 switches and multikey chords before completing the enclosure.

No physical switch, purchased header, cable, full keyboard, ESD exposure or USB/Plover session was tested here. Existing firmware remains explicitly `hardware_tested: false`. Those limits justify a small first batch, not a volume release.

The user is not ordering plates. If that changes, choose plate thickness and routed-corner allowance for the actual switch. The existing full printed case is unqualified for the current module stack; the Alps plate's retention thickness and MX/Choc routed cutout corners need separate attention before a later plate order.

## Primary references

- [Adafruit KB2040 product 5302: controller, flash, USB and published product envelope](https://www.adafruit.com/product/5302).
- [Adafruit KB2040 official pinout and power/reset guidance](https://learn.adafruit.com/adafruit-kb2040/pinouts).
- [Adafruit KB2040 CAD, pinout PDF and downloads](https://learn.adafruit.com/adafruit-kb2040/downloads).
- [JLCPCB current rigid-board fabrication capabilities](https://jlcpcb.com/capabilities/pcb-capabilities/): drilling, slot width, drill spacing and legend limits.

Local evidence is in this directory: `main-erc.json`, `main-drc.json`, `connectivity.json`, `manufacturing.json`, `regression.log`, `package-integrity.json`, `fresh-export-check.json`, `front.png`, and `back.png`. The complete order/acceptance context is in `jlcpcb/README.md`, `Case/README.md`, and `docs/uni-v2-kb2040-hardware-test-and-acceptance.md`.

Independent review details: [electrical review](electrical/review.md) and [mechanical review](mechanical/review.md). Both were read and reconciled into this verdict. Diode polarity/land dimensions and reset-switch contact pairing were additionally checked against manufacturer drawings; no defect was found. Only review evidence was added; the design files and order ZIP were not changed.
