# Hitscan v2 — build notes, assumptions, substitutions, open items

Generated 2026-07-30 from `pcb/README.md` (the design spec). Everything the
spec left open, every deviation, and everything that deserves a human eye
before money is spent is recorded here.

## Verification status

### ERC (kicad-cli 9.0.3, severity: all)

```
 ** ERC messages: 0  Errors 0  Warnings 0
```

### DRC (kicad-cli 9.0.3, severity: error, all checks incl. unconnected)

```
** Drc report for hitscan-v2.kicad_pcb **
** Created on 2026-07-30T01:33:36+0000 **
** Found 0 DRC violations **
** Found 0 unconnected pads **
** Found 0 Footprint errors **
```

Rules used: clearance 0.2 mm, min track 0.25 mm (power/LED nets routed at
0.5 mm via net classes), vias 0.6/0.3 mm, copper-to-edge 0.3 mm — per spec
§5.2 and within JLC 2-layer capability.

### Firmware cross-check (spec §7)

`pio run -e vest-v2 -e vest-v2-cal` → **both SUCCESS** (arduino-esp32 3.2.1).
Container notes: the official PlatformIO registry is not reachable from this
build environment, so the check was run with the `pioarduino`
platform-espressif32 54.03.21 zip (same tooling, arduino core 3.x — which is
what the firmware header asks for) plus FastLED master from GitHub, in a
scratch copy of the project; `platformio.ini` in the repo is untouched.
An unrelated container quirk: esptool 5.0.0-dev needed `click==8.1.7`.

## Toolchain

- KiCad 9.0.3 (Ubuntu questing packages, portable extraction — the
  container's distro only ships KiCad 7). Schematic and board are plain
  KiCad 9 files; open them with any KiCad ≥ 9.
- Routing: freerouting 1.9.0 over a Specctra DSN export, plus hand-finished
  escapes for the USB-C pad cluster and a GND stitching pass (see
  `gen/` scripts — `gen_sch.py → gen_pcb.py → freerouting → finish_pcb.py`
  reproduces the board; `hitscan-v2.ses` is the frozen routing session).

## Deliberate deviations from the spec (with reasons)

1. **Antenna keepout narrowed** (spec §2.2 “≥15 mm clear beyond the antenna,
   both sides”): the stock KiCad ESP32-WROOM-32E footprint embeds Espressif's
   ideal keepout, ±24 mm wide. On a 72 × 52 board with spec-mandated M3
   holes 4 mm inside the corners, that keepout overlaps the two right-hand
   mounting holes. The local copy `hitscan-v2.pretty/ESP32-WROOM-32E_Hitscan`
   trims the keepout to ±16 mm lateral. What is preserved: the antenna
   section overhangs the board edge by ~3.3 mm, and the remaining on-board
   strip under it is copper-free on both layers (keepout zone: no tracks,
   no vias, no pour). The grounded M3 corner holes sit ~21 mm from the
   antenna centreline. This is far better than the DevKitC-on-perfboard
   arrangement it replaces; expect a small, not catastrophic, range penalty
   vs the Espressif ideal.
2. **5 V bulk = 2 × 47 µF 1206 ceramic** (C20, C21) — spec §2.1 allows this
   in place of a 100 µF polymer.
3. **CH340C `V3` pin** is tied to `3V3` per the datasheet's 3.3 V operating
   mode. The embedded schematic symbol marks that pin *passive* (stock lib
   calls it power-out, which would false-trip ERC against the LDO output);
   `lib_symbol_mismatch` is set to *ignore* in the project for the same
   reason. Electrically identical to the spec.
4. **Derived-symbol display names**: to keep the generated schematic
   self-contained, base library symbols are used with the real part in the
   Value field — U2 draws as AP1117-15 (Value: AMS1117-3.3), U5 as
   74LVC1G125 (Value: SN74AHCT1G125), Q1–Q3 as generic NPN B-E-C (Value:
   S8050), U4 as USBLC6-2P6 (pin-identical parent of USBLC6-2SC6). BOM and
   footprints carry the real orderable parts.
5. **U4 pin 2 (GND) uses a via-in-pad** (0.3 mm drill inside the SOT-23-6
   centre pad): the USB D+/D− escapes box that pad in on all four sides at
   0.2 mm rules. JLC assembles this fine; worst case is a cosmetic solder
   dimple on a grounded pin.
6. **ESP32 module 10 µF (C3)** could not sit at the 3V3 pin itself — the pin
   is 2 mm from the antenna keepout and the pad row blocks the area — it is
   ~10 mm away next to the module's south pad row; the 100 nF (C6) is ~4.5 mm
   from the pin. The module has internal decoupling; supply is a 0.5 mm
   trace. Acceptable, flagged for honesty.
7. **Silkscreen**: refs of the four resistor sockets overlap each other
   slightly and a few ref-designators sit under parts (cosmetic only; the
   functional labels — `22R LIMIT`, `100R SENSE`, `CHEST`, `BACK`,
   `EXT RST`, `BOOT`, `RST`, `RESET (GAME)`, J6 pin names, `HP: D1 -> D8`
   — are all clear). Easter egg is on the back silk.

## Footprints that must be eyeballed in JLC's placement preview (spec §5.3/§5.8)

Cross-checking against datasheets was done from mirrored/secondary sources
where the primary datasheet hosts were unreachable from this environment
(lcsc.com/jlcpcb.com block automated fetches). Three footprints are custom
and carry residual risk — **all three are visible in one glance at JLC's
placement preview**, which shows their real part outlines over the pads:

1. **BZ1 / MLT-8530** (`hitscan-v2.pretty/Buzzer_MLT-8530`): two 2.3 mm
   square pads at (−3.6, ±3.6) from centre — i.e. both terminals near the two
   corners of ONE edge, 7.2 mm apart — 8.5 mm body. Geometry taken from a
   community KiCad footprint of the exact Huaneng part, not from the factory
   drawing. **If JLC's preview shows the buzzer's terminals not landing on
   the two pads, stop and fix before paying.** (A wrong buzzer footprint
   costs you sound, not the board.)
2. **J1/J2/J5 / KF141V-2.54-2P** (`TermSpring_KF141V-2.54-2P`): 2 holes,
   2.54 mm pitch, 1.1 mm drill, body drawn 7.3 × 5.6 mm. Pitch/drill are per
   the KF141 catalog line; the body outline is approximate. Wire entry from
   the top. JLC lists this exact part (C475114) as assemblable
   (“PCB assembly fixture needed” note on their page is their problem, not
   ours). **Fallback per spec**: if JLC refuses THT assembly of these, the
   clean path is swapping the three footprints for KF128-style 2P screw
   terminals (e.g. C474952, 5.08 mm pitch) and regenerating — the hole
   pattern differs, so do NOT substitute in the order dialog; regenerate the
   board (one-line footprint change in `gen/design.py`).
3. **SW1–SW3 / TS-1187A-B-A-B** (`SW_SMD_TS-1187A`): 4 pads at ±3.1/±1.85,
   1.3 × 0.9 mm; same-side-of-travel pads paired (top pair = one contact,
   bottom pair = the other), matching the common TS-1187A KiCad footprint
   and the part's SPST behavior either way it is paired.
4. **WS2812B rotation**: JLC's tape rotation for WS2812B famously differs
   from KiCad's zero by 180°. All 8 LEDs are placed identically, so in the
   preview either all 8 are right or all 8 need one bulk rotate. Pin 1
   (VDD) is the top-left pad in `renders/top.png` orientation.
5. SOT-23/SOT-223/SOIC/USB-C rotations: standard JLC ±90/180° preview
   fixes may apply; compare to `renders/top.png`.

## Parts / BOM notes (28 BOM lines: 18 basic, 10 extended)

Extended lines (≈$3 feeder fee each, once per order): ESP32 module
(C701341), USB-C (C165948), WS2812B (C2761795), USBLC6-2SC6 (C7519),
SN74AHCT1G125 (C7484), PESD5V0S2BT (C2841440, TECH PUBLIC brand),
22 µF tantalum (C8020), 47 µF 1206 (C96123), KF141V terminals (C475114),
1×4 female headers (C2718488). Everything else is basic.

- Stock was confirmed via JLC/LCSC listings on 2026-07-30. **C7484
  (SN74AHCT1G125DBVR) showed only ~2.3 k units at LCSC** — if it comes up
  short at order time, any 74AHCT1G125 in SOT-23-5 (Nexperia/TI/UMW) drops
  in; do NOT accept 74AHC1G125 (CMOS thresholds won't level-shift 3.3 V→5 V
  reliably).
- D_ESD1/2: TECH PUBLIC PESD5V0S2BT (C2841440). Any SOT-23 dual ESD diode
  with common pin 3 (PESD5V0S2BT-compatible) works.
- F1: BHFUSE BSMD1206-075-6V (C883127), 750 mA hold, 6 V max — inside spec
  (5 V rail) but with little headroom; a 1206L075/16WR-class 16 V part
  (C371166, extended) is the belt-and-braces alternative.
- 22 µF tantalum C8020 (AVX TAJB226K016RNJ, 16 V, ~2 Ω ESR) — deliberately
  NOT low-ESR, per spec, for AMS1117 stability. If out of stock: C129568
  (CEC CA45-B-16V-22uF-K).
- LED indicators: Everlight 0603, green C72043 (power), blue C72041
  (status) — both basic.
- Owner supplies separately (not on BOM): 2 × 22 Ω and 2 × 100 Ω axial ¼ W
  resistors from a kit, USB-A→C cable, power bank, M3 standoffs.

## Layout facts worth knowing

- All components on the top side; bottom has only the GND plane, routing
  and silk (board name + "MAY THE ODDS BE EVER IN YOUR FAVOR").
- USB D+/D− run as a short pair J3 → U4 → U3 (~10 mm, one via pair on D+ to
  resolve the connector's interleaved pinout); length mismatch ≪ 1 mm
  equivalent — irrelevant at full-speed USB.
- GND: pours on both layers, ~60 stitching vias (autorouted GND plus an
  automated stitch/island pass; every pad verified connected by DRC).
- The ESP32 EP uses the stock footprint's 0.2 mm thermal via array —
  board min-through-hole was set to 0.2 mm accordingly. If JLC's order
  checker complains about 0.2 mm holes on the cheap tier, select the
  0.2 mm drill capability (small surcharge) — see ORDERING.md §2.
- J6 (debug) is footprint-only (DNP): 6 labelled through-holes, no part.
- Renders: `renders/top.png`/`bottom.png` are true 3D renders of the real
  board; the USB-C body shown is a GCT stand-in model (HRO has no public
  3D model) — pads/outline are the real HRO footprint. Custom parts
  (buzzer, terminals, switches) render as bare pads.

## Open items before ordering (short list)

1. Eyeball JLC placement preview: **BZ1 pads**, **WS2812 rotation**,
   SOT/SOIC rotations (5 minutes, see ORDERING.md §4).
2. Re-check stock of C7484 and C475114 at order time (alternates above).
3. Decide ENIG vs HASL (spec says ENIG; HASL saves ~$16 and is functionally
   fine here).
4. The four axial resistors (22 Ω/100 Ω) are the calibrated-by-swapping
   parts — pack spares in the field kit.
