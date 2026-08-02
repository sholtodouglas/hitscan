# Hitscan v2b — build notes, assumptions, substitutions, open items

Generated 2026-07-30 from `pcb/hitscan-v2b/SPEC.md` (the design spec).
Everything the spec left open, every deviation, and everything that deserves
a human eye before money is spent is recorded here.

## Verification status

### ERC (kicad-cli 9.0.3, severity: all)

```
 ** ERC messages: 0  Errors 0  Warnings 0
```

### DRC (kicad-cli 9.0.3, severity: error, all checks incl. unconnected)

```
** Drc report for hitscan-v2b.kicad_pcb **
** Found 0 DRC violations **
** Found 0 unconnected pads **
** Found 0 Footprint errors **
```

Rules used: clearance 0.2 mm, min track 0.25 mm (power/LED nets routed at
0.5 mm via net classes; three deliberate 0.3 mm necks squeeze between
socket hole rings, see §Layout), vias 0.6/0.3 mm, copper-to-edge 0.3 mm,
min through-hole 0.3 mm — per spec §5.1 and within JLC 2-layer capability.

Warning-severity DRC items are all silkscreen cosmetics (ref designators
touching part outlines, sub-0.8 mm label text) — same class of items v2a
shipped with; the functional labels are all clear of parts.

### Socket geometry (spec §5.2, measured on the finished board)

```
J4.1 (8.0, 38.0)   J4.19 (53.72, 38.0)
J5.1 (8.0, 12.6)   J5.2 (8.0, 15.14)   J5.39 (56.26, 12.6)  J5.40 (56.26, 15.14)
inner column distance: 22.86 mm   (spec: 22.86)
outer column distance: 25.40 mm   (spec: 25.40)
pin-1 ends aligned:    J4.1 x = J5.1 x = 8.0 mm
pitch:                 2.54 mm everywhere along both sockets (scripted check)
```

### Pin→net table (spec §5.3, read back from the finished board)

Power/ground (6): J4.1→`+5V`, J4.2→`GND`, J4.6→`GND`, J4.19→`+3V3`,
J5 pos 13→`GND`, J5 pos 19→`GND`.
Signals (5): J4.12 (P33)→`ADC_BACK` (S2 channel via R11 1k),
J4.13 (P32)→`ADC_CHEST` (S1 channel via R10 1k),
J5 pos 10 (P5)→`LED_DATA_3V3`, J5 pos 11 (P18)→`BUZZ`,
J5 pos 12 (P19)→`RESET_BTN`.
Both J5 columns of each position carry the same net (odd/even pads paired);
all other socket positions are plated but have no track (verified: no `+5V`
on any socket pin except J4.1). U5: pin 1 (/OE) and 3 hard to GND, pin 2
`LED_DATA_3V3`, pin 4 `LED_DATA_5V`, pin 5 `+5V` — data reaches the LEDs
only through the buffer (spec §5.5).

### Dev-board zone (spec §5.4)

Zone rectangle used: **(0.25, 10.55) – (64.05, 40.05) mm** (socket
courtyards + 6 mm beyond each end). Inside it: only 0603/0805 passives,
SOT-23(-5) parts and the two socket strips — nothing taller than the
sockets themselves. All owner-facing parts (D1–D8, XRLIM1/2, XRS1/2,
J1, J2, J6, SW1, D9, BZ1) sit outside the rectangle, on the top face
(scripted check in `gen/gen_pcb.py`, plus courtyard-overlap check = 0).

### Firmware cross-check (spec §7)

`pio run -e vest-v2 -e vest-v2-cal` → **both SUCCESS** (pioarduino
platform-espressif32 54.03.21 zip, arduino-esp32 3.x). Container quirks,
for the record: the PlatformIO registry is unreachable (tool-scons was
hand-installed from the PyPI SCons 4.8.1 wheel), GitHub codeload zips are
blocked (libraries git-cloned into the scratch project's `lib/`:
FastLED master, MFRC522, Adafruit PN532 + BusIO), and esptool needed
`pip install rich_click`. `platformio.ini` in the repo is untouched; the
check ran in a scratch copy.

## Toolchain

- KiCad 9.0.3 (Ubuntu questing packages, portable extraction to `/opt/q`
  with a loader-path `run` wrapper — this container's distro only ships
  KiCad 7). Schematic and board are plain KiCad 9 files; open them with
  any KiCad ≥ 9.
- Routing: freerouting 1.9.0 over a Specctra DSN export
  (`gen/gen_sch.py → gen/gen_pcb.py → freerouting → gen/finish_pcb.py`
  reproduces the board; `hitscan-v2b.ses` is the frozen routing session).
  Freerouting left four copper gaps (+3V3 to XRLIM1.1, the +5V trunk and
  its taps to C8/U5 and the LED rail) — those are hand-finished
  deterministically in `finish_pcb.py` against the frozen .ses.
- Fab outputs: `gen/gen_fab.py` (BOM/CPL), kicad-cli for gerbers/drill/
  position/renders.

## Owner design change applied mid-build

**J1/J2/J6 are 5.08 mm screw terminals, not the v2a-style KF141V
push-spring terminals.** The owner decided this on 2026-07-30 (relayed
from the local session: screw-down preferred for feel of security). Part:
**KF128-5.08-2P-AA, LCSC C474952** — the exact 5.08 mm-pitch part, in
stock, already validated as v2a's designated fallback. The suggested
example C474881 turned out to be KF301-**5.0**-2P (5.0 mm pitch — 0.08 mm
off the stock KiCad footprint); C474952 matches the footprint pitch
exactly, so it was chosen instead. Footprint:
`TerminalBlock:TerminalBlock_bornier-2_P5.08mm` (5.08 mm pitch, 1.52 mm
drills — generous for the KF128's ~1 mm pins). No basic-tier 2P screw
terminal exists at JLC; C474952 is extended. SPEC.md §2.1/§2.4/§4 were
updated accordingly.

## Deliberate deviations from the spec (with reasons)

1. **J5 is a 2×20 socket (C50982), not 2×19** — no 2.54 mm 2×19 female
   header exists at LCSC. Spec §4 fallback (a) applied: position 20 sits
   beyond the dev board's last pin at the antenna end, has no net, and is
   marked `NO PIN` on silk. The dev-board PCB end rests on top of it —
   mechanically it's just extra support.
2. **J4 is the exact 1×19 part** (BOOMELE 2.54-1*19P, C319202) — no
   fallback needed on that side.
3. **Board is 78 × 58 mm** (spec target ≤ 78 × 60): the 8 mm-pitch LED row
   plus the corner mounting holes need the full 78 mm; 58 mm was enough
   height for three part rows below the dev board.
4. **47 µF bulk caps (C20/C21) sit just below the LED row**, not on the
   row line — a 1206 does not fit between 8 mm-pitch WS2812 courtyards.
   They land in the two row mid-gaps ~4.5 mm from the LED VDD pads.
5. **Three 0.3 mm track necks** (all ≤ 5 mm long): +5V through the J5
   position-8/9 hole gap (feeds the LED rail; ~15 mΩ, fine for the ~0.5 A
   worst-case LED current), and +3V3 twice through J4 hole gaps. 
   Everything else on Power/LedChain nets is 0.5 mm.
6. **GND via-in-pad on the ten LED-row cap GND pads** (0.3 mm drill in the
   0603 pads): the F.Cu pour strip along the top edge is too narrow for
   standalone stitching vias. JLC assembles this fine; worst case is a
   cosmetic solder dimple.
7. **LED chain runs right-to-left** (D1 at the right/antenna end, D8 at
   the USB end) because the WS2812B footprint's DIN pad faces right. Silk
   `HP: D1 -> D8` plus `D1`/`D8` labels make the order unambiguous.
8. **Ref designators of C9–C16 are hidden** (they would clip the board
   edge above the LED caps); assembly uses the CPL, and all other refs are
   visible. Owner-facing parts' refs were moved inside their part bodies.
9. **Antenna keepout**: rule area (56.3, 21.4)–(76.5, 30.1), both copper
   layers, no tracks/vias/pour — the 20 × 8 mm strip beyond the last
   socket pin from spec §3, centred on the module antenna area. Best
   effort per spec: the dev board's own PCB sits under its antenna anyway.

## Footprints that must be eyeballed in JLC's placement preview

Cross-checking against datasheets was done from mirrored/secondary sources
(lcsc.com/jlcpcb.com block automated fetches from this environment — same
as the v2a session). In one glance at JLC's placement preview:

1. **BZ1 / MLT-8530** (`hitscan-v2b.pretty/Buzzer_MLT-8530`, carried over
   verbatim from v2a): two 2.3 mm pads at (−3.6, ±3.6) from centre,
   8.5 mm body. Geometry from a community KiCad footprint of the exact
   Huaneng part. **If JLC's preview shows the buzzer's terminals not
   landing on the two pads, stop and fix before paying.**
2. **J1/J2/J6 / KF128-5.08-2P** (`TerminalBlock_bornier-2_P5.08mm`, stock
   KiCad): 5.08 mm pitch, 1.52 mm drills ✓ against the KF128 catalog line.
   Wire entry must face the bottom board edge — rotate in preview if not.
3. **SW1 / TS-1187A-B-A-B** (`SW_SMD_TS-1187A`, carried over from v2a):
   4 pads at ±3.1/±1.85.
4. **WS2812B rotation**: JLC's tape rotation famously differs from KiCad's
   zero by 180°. All 8 LEDs are placed identically, so in the preview
   either all 8 are right or all 8 need one bulk rotate. Pin 1 (VDD) is
   the top-left pad in `renders/top.png` orientation.
5. **J4/J5/XR sockets** (stock KiCad `PinSocket_*_P2.54mm_Vertical`,
   1.0 mm drills): BOOMELE female headers use ~0.5 mm square pins — fits.
   THT, so rotation is foolproof; just confirm J5 (2×20) is at the top row
   position and J4 (1×19) at the lower one.

### CPL rotation notes (spec §5.8)

`fab/cpl.csv` carries KiCad rotations; JLC re-maps some packages:
- **WS2812B (D1–D8)**: expect a bulk 180° fix in the preview (see above).
- **SOT-23 / SOT-23-5 (Q3, D_ESD1/2, U5)**: JLC sometimes applies ±90/180°;
  compare pin-1 to `renders/top.png`.
- **THT (J1/J2/J6/J4/J5/XR*)**: rotation shown in preview must put J1/J2/J6
  wire entries toward the bottom edge; sockets are symmetric.

## Parts / BOM notes (19 BOM lines: 11 basic, 8 extended)

Extended lines (≈$3 feeder fee each, once per order): WS2812B (C2761795),
47 µF 1206 (C96123), PESD5V0S2BT (C2841440), KF128-5.08-2P (C474952),
1×19 female header (C319202), 2×20 female header (C50982),
SN74AHCT1G125 (C7484), 1×4 female headers (C2718488). Everything else is
basic.

- Part choices, values and LCSC numbers are identical to v2a except the
  sockets (new) and the screw terminals (owner change); v2a's stock check
  dated 2026-07-30 therefore covers the carried-over lines. The three new
  lines (C319202, C50982, C474952) were confirmed listed and in stock via
  LCSC/JLC search results on 2026-07-30 (C319202 from ~$0.073, C50982 in
  the JLC parts library as wave-soldered THT, C474952 in stock).
- **C7484 (SN74AHCT1G125DBVR)** was low-stock (~2.3 k) at the v2a check —
  if it comes up short at order time, any 74AHCT1G125 in SOT-23-5
  (Nexperia/TI/UMW) drops in; do NOT accept 74AHC1G125 (CMOS thresholds
  won't level-shift 3.3 V→5 V reliably).
- D_ESD1/2: TECH PUBLIC PESD5V0S2BT (C2841440). Any SOT-23 dual ESD diode
  with common pin 3 works.
- Socket substitutes if out of stock at order time: J4 — C50984
  (BOOMELE 1×20, position 20 would then also overhang; silk already says
  NO PIN only for J5, so prefer restock or another 1×19); J5 — C2977589
  (ZHOURI 2.54-2*20). Same footprints.
- Owner supplies separately (not on BOM): the 38-pin ESP32 dev board,
  2 × 22 Ω and 2 × 100 Ω axial ¼ W resistors from a kit, USB cable,
  power bank, M3 standoffs.

## Layout facts worth knowing

- All components on the top side; bottom has only the GND plane, routing
  and silk (board name + "MAY THE ODDS BE EVER IN YOUR FAVOR").
- GND: pours on both layers, 26 vias total of which 22 GND (routing +
  collision-checked stitching + via-in-pad ties; every pad verified
  connected by DRC).
- The +5V rail feeds the WS2812 row along the top edge at 0.5 mm; the
  divider currents (<30 mA) come from the dev board's 3V3 pin (J4.19).
- Silk: dev-board outline with `<- USB THIS END` / `ANTENNA THIS END ->`
  printed inside it (visible whenever the dev board is out), row legend
  `OUTER ROW = 1.0" BOARD` / `INNER ROW = 0.9" BOARD` beside J5's antenna
  end where the dev board does not cover it, pin-1 `1` marks at the USB
  ends of both sockets, `NO PIN` at J5 position 20.
- Renders: `renders/top.png`/`bottom.png` are true 3D renders of the real
  board; custom/THT parts without 3D models (buzzer, terminals, sockets,
  switch) render as bare pads with silk outlines.

## Open items before ordering (short list)

1. Eyeball JLC placement preview: **BZ1 pads**, **WS2812 rotation**,
   **J1/J2/J6 wire-entry direction**, SOT rotations (5 minutes, see
   ORDERING.md §4).
2. Re-check stock of C7484, C474952, C319202, C50982 at order time
   (alternates above).
3. Decide HASL vs ENIG (ORDERING.md defaults to HASL lead-free; ENIG adds
   ~$16 and buys nothing functional here).
4. The four axial resistors (22 Ω/100 Ω) are the calibrated-by-swapping
   parts — pack spares in the field kit.
5. Measure your dev board before ordering if you can: the design assumes
   19 pins per side at 2.54 mm pitch with 22.86 mm (0.9") hole-to-hole row
   spacing and GND at left pin 2 (not CMD). Both J5 rows are wired, so a
   1.0" board also fits; a board with a different pin MAP (not spacing)
   would need a spec change.

## Post-build corrections (2026-07-30/31, owner session)

- `fab/cpl.csv` regenerated with THT pad centroids for J1/J2/J6/J4/J5 and
  the four resistor sockets (XRLIM1/2, XRS1/2): KiCad anchors these
  footprints at pin 1 but JLCPCB places by part centre, so the raw KiCad
  positions put every through-hole part off by half its body. The eight
  WS2812Bs also carry a +180° rotation correction as seen in JLC's
  placement preview.
- `fab/bom.csv` part swaps for stock at order time: D9 → C2297 (generic
  0603 indicator LED, was C72043) and J5 → C2977589 (2×20 female socket,
  was C50982).
- An order was placed with JLCPCB (2026-07-30) using these exact files,
  with "Confirm Parts Placement" enabled.
- JLC's DFM tool flagged via-to-pad proximity — this is the deliberate
  via-in-pad on the LED cap grounds; advisory only, the real DRC is clean.
