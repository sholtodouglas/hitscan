# Hitscan v2b — carrier board for the 38-pin ESP32 dev board (design spec)

**Goal: an assembled board straight from JLCPCB; zero soldering by the
owner; the ESP32 dev board is a plug-in, pull-and-swap module.**
Owner's total assembly per vest: push the ESP32 dev board into two socket
strips, plug USB from the power bank into the dev board, screw the two pad
pigtails into screw terminals, poke four axial resistors into their sockets,
screw the board to standoffs.

Sibling of v2a (`pcb/hitscan-v2/`, integrated ESP32 module, retained as the
future fleet option). v2b deliberately deletes every unproven subsystem:
no USB-C, no USB-serial IC, no auto-reset, no LDO, no PTC — the dev board
already carries all of that and it is bench-proven. What remains is the
breadboard circuit on FR4 plus the LED bar and buzzer.

This document is the source of truth for the generated KiCad project /
Gerbers / BOM / CPL under `pcb/hitscan-v2b/`.

---

## 1. The dev board being carried

Owner's board: 38-pin ESP32 dev board (ESP-32S style), 19 pins per side,
2.54 mm pitch, silkscreen labels prefixed `P` (P32 = GPIO32).
Row spacing measured **22.86 mm (0.9")** — 8 empty breadboard holes between
the rows. Because that measurement is by count-of-holes, the RIGHT socket
is a **2×19 dual-row** strip whose inner column sits 22.86 mm from the left
socket and whose outer column sits 25.40 mm from it; either row spacing
mates. Left socket J4 = 1×19. Both sockets share pin numbering top→bottom.

Board orientation for this table: dev board component-side-up, its USB port
at the TOP. Pin 1 = top of each column.

| # | Left column (J4) | Right column (J5, inner **and** outer position wired together) |
|---|---|---|
| 1 | **5V** → net `5V` | CLK — NC |
| 2 | **GND** (this board has GND here, not CMD) | SD0 — NC |
| 3 | SD3 — NC | SD1 — NC |
| 4 | SD2 — NC | P15 — NC |
| 5 | P13 — NC | P2 — NC |
| 6 | **GND** | P0 — NC |
| 7 | P12 — NC | P4 — NC |
| 8 | P14 — NC | P16 — NC |
| 9 | P27 — NC | P17 — NC |
| 10 | P26 — NC | **P5** → net `LED_DATA_3V3` |
| 11 | P25 — NC | **P18** → net `BUZZ` |
| 12 | **P33** → net `S2` (via 1 kΩ; back channel ADC) | **P19** → net `RESET_BTN` |
| 13 | **P32** → net `S1` (via 1 kΩ; chest channel ADC) | **GND** |
| 14 | P35 — NC | P21 — NC |
| 15 | P34 — NC | RX — NC |
| 16 | SVN — NC | TX — NC |
| 17 | SVP — NC | P22 — NC |
| 18 | EN — NC | **P23** → net `KEEPALIVE` (rev B, §2.7) |
| 19 | **3V3** → net `3V3` | **GND** |

- "NC" pins still have a plated socket position (the header is continuous);
  they just have no track. Do NOT tie any NC pin to a rail.
- The dev board's own regulator supplies `3V3` (pin L19) — the carrier draws
  only the divider currents (<30 mA) and the ADC RC from it.
- `5V` (pin L1) is the dev board's USB VBUS pass-through — feeds the
  WS2812Bs and the level-shifter only.
- All four GND pins (L2, L6, R13, R19) tie to the carrier ground pour.

## 2. Circuit

### 2.1 Pad divider channels (×2, CHEST and BACK) — unchanged from v2a §2.4

```
3V3 ── XRLIM1 [socket: 22 Ω] ── HI1 ── J1.1 (pad +)
                                        J1.2 (pad S) ── S1 ──┬── XRS1 [socket: 100 Ω] ── GND
                                                               └── 1 kΩ ── P32 (J4.13)
                                                                          └─ 100 nF ── GND
        D_ESD1: dual TVS (SOT-23, PESD5V0S2BT class) on J1.1 / J1.2 to GND
```
Channel 2 identical: XRLIM2 / HI2 / J2 / S2 / XRS2 → P33 (J4.12), D_ESD2.

- Each resistor position is a **1×4 2.54 mm THT female header** ("socket");
  the axial resistor's legs push into holes 1 and 4 (7.62 mm span). Holes 2
  and 3 exist only for spacing (no net). Silk: bar joining holes 1 and 4 +
  value (`22R LIMIT`, `100R SENSE`).
- J1/J2: 2-pin 5.08 mm screw terminals (KF128-5.08-2P class), silk `CHEST`
  and `BACK`, pins `+` and `S`, wire entry facing the nearest board edge.
  (Owner decision 2026-07-30: screw-down preferred over push-spring for
  feel of security.)
- Worst case current 3.3 V / 122 Ω ≈ 27 mA; ¼ W leaded resistors fine.

### 2.2 HP display — 8× WS2812B — unchanged from v2a §2.5

- P5 (J5.10) → U5 pin A (SN74AHCT1G125, SOT-23-5, VCC = `5V`) → U5 pin Y →
  33 Ω → D1 DIN; chain D1→…→D8. **U5 /OE (pin 1) tied hard to GND.**
  100 nF at U5 VCC.
- Each LED VDD = `5V`, 100 nF each; 2× 47 µF 1206 bulk on `5V` near the row.
- Single straight row, 8 mm pitch, along a board edge that the dev board
  does NOT overhang (see §3), facing up.

### 2.3 Buzzer — v2a §2.6 plus the rev B base pull-down

```
3V3 ── 22 Ω (0805) ── BZ1 (MLT-8530) ──┬── Q3 collector (S8050 SOT-23)
                        D_FLY (1N4148W) across BZ1, cathode toward 3V3 side
Q3 emitter ── GND ;  Q3 base ── 470 Ω ── P18 (J5.11)
                     Q3 base ── 10 kΩ (R15) ── GND        (rev B)
```
Firmware drives P18 with `tone()` (`BUZZER_PASSIVE=1`). R15 keeps Q3 off
while P18 floats during ESP32 reset/boot so the buzzer cannot chirp.

- **BZ1 land pattern (rev B):** the Huaneng MLT-8530 (LCSC C94599) has
  FOUR 2.4 × 2.4 mm corner pads at (±3.6, ±3.6) mm — pads 1 (+) and 2 are
  the coil terminals along one edge, pads 3 and 4 on the opposite edge are
  mechanical tabs with no internal connection. All four must be present
  and soldered (JLC's assembly check compares pad count against their
  library entry `BUZ-SMD_4P-L8.5-W8.5-P8.50-BR`). Pad 1 = `BZ_HI`, pad 2 =
  `BZ_DRV`, pads 3/4 = no net.

### 2.4 Reset

- SW1: 6×6 mm SMD tact, P19 (J5.12) → GND. Silk `RESET (GAME)`.
- J5-EXT: 2-pin 5.08 mm screw terminal in parallel (pin 1 = P19, pin 2 =
  GND), silk `EXT RST`. (Rename to avoid clashing with the socket ref J5 —
  call the terminal J6.)
- 10 kΩ pull-up from P19 to `3V3` in addition to firmware's internal pull-up.

### 2.5 Indicators

- D9: green 0603 + 1 kΩ from `3V3` → GND (power). Optional but keep it —
  proves the dev board is seated and powered.
- No status LED needed (the dev board's onboard P2 LED already does cooldown).

### 2.6 What is deliberately NOT on this board

No USB connector, no CH340/CP210x, no auto-reset transistors, no LDO,
no PTC, no EN/BOOT buttons, no debug header — the dev board provides all
of it. Power path: power bank → dev board's own USB port. Flash path: same.

### 2.7 Power-bank keep-alive load (rev B)

The owner's 5000 mAh USB power bank switches itself off under light load,
and this board draws almost nothing between hits. A switched dummy load on
the 5 V rail lets firmware draw a short current pulse periodically:

```
5V ── R16 47 Ω 2512 (2 W) ── Q4 drain (AO3400A N-MOSFET, SOT-23)
                              Q4 source ── GND
P23 (J5.18) ── R17 100 Ω ── Q4 gate ── R18 100 kΩ ── GND
```

- 5 V / 47 Ω ≈ 106 mA, 0.53 W while on. R16 is a 2 W 2512 (C175430) so a
  long pulse cannot cook it; the gate pull-down keeps it hard-off at boot.
- Placed in the strip right of J5's antenna end (x 63–77, y 11–21), outside
  the antenna keepout and away from the ADC nets; 5 V feed is 0.5 mm track.
- Silk `KEEP-ALIVE`. Firmware coupling in §7 (`KEEPALIVE_*` defines);
  shipped disabled (`KEEPALIVE_ON_MS=0`).

## 3. Mechanical

- Board outline target **≤ 78 × 60 mm**, corner radius 3 mm, 1.6 mm FR4,
  2 layers, HASL lead-free or ENIG, black mask, white silk. Must fit the
  Pelican 1010 Micro floor (~100 × 62 mm) with the power bank beside it.
  Smaller is better if placement allows; do not exceed 78 × 62.
- **Socket footprints**: J4 = 1×19 female header, vertical, 2.54 mm pitch,
  standard KiCad `PinSocket_1x19_P2.54mm_Vertical` (drill 1.0 mm). J5 =
  2×19 female header, vertical, `PinSocket_2x19_P2.54mm_Vertical`; place J5
  so its INNER column is exactly 22.86 mm from J4's column and its OUTER
  column 25.40 mm from it (i.e. J5's near column faces J4). Both columns of
  each J5 row are the same net. Pin-1 (USB end) of J4 and J5 aligned on the
  same board Y coordinate.
- **Dev board zone** = the rectangle spanned by J4/J5 plus 6 mm beyond each
  end for the USB connector and the module antenna. Inside that zone: only
  SMD parts ≤ 2 mm tall (passives, SOT-23, the buffer), no LEDs, no
  sockets, no terminals, no buzzer, no tact — the dev board hovers ~9 mm
  above and shadows it. Everything the owner sees or touches (D1–D8, the
  four resistor sockets, J1/J2, J6, SW1, D9) goes OUTSIDE that zone, on the
  same (top) face.
- Orient the dev board so its **USB end sits at a short edge of the
  carrier with nothing outboard of it** (the cable plugs straight in), and
  its **antenna end at the opposite short edge** with the carrier copper
  kept clear under the module's antenna area (no pour, no tracks in a
  20 × 8 mm strip beyond the last socket pin at that end; the dev board's
  own PCB is under the antenna anyway, so this is best-effort, not the
  Espressif ideal).
- 4× M3 plated mounting holes (3.2 mm), 4 mm inset from corners, on GND.
- Suggested arrangement: dev board sockets along one long edge (USB end
  toward the box's cable side); LED row along the opposite long edge;
  resistor sockets + pad terminals + buzzer + reset button in the strip
  between them and at the antenna-end margin. The layout tool may choose
  any arrangement that satisfies the zone rules.
- Silkscreen must include: `HITSCAN v2b`; a printed outline of the dev
  board with `USB THIS END` and `ANTENNA THIS END` and pin-1 marks on both
  sockets; a legend beside J5: `INNER ROW = 0.9" BOARD · OUTER ROW = 1.0"
  BOARD`; every terminal's function (`CHEST + S`, `BACK + S`, `EXT RST`);
  socket values (`22R LIMIT`, `100R SENSE`) with a bar over the two live
  holes; `RESET (GAME)`; `HP: D1 → D8`; a small `MAY THE ODDS` easter egg.

## 4. BOM (per board) — deltas from v2a

Removed: U1 module, U2 LDO, U3 CH340C, U4 USB ESD, F1 PTC, J3 USB-C,
SW2/SW3, C (LDO), D10 status LED, and their passives.

Added: J4 1×19 female header 2.54 mm (THT), J5 2×19 female header
2.54 mm (THT). If 1×19 / 2×19 are not JLC-assemblable, acceptable
substitutes in order: (a) 1×20 / 2×20 with position 20 placed beyond the
antenna end and clearly marked `NO PIN` on silk; (b) two abutting shorter
headers whose combined pitch stays 2.54 mm (e.g. 1×10 + 1×9), verifying
the abutting-end gap. Record the choice in NOTES.md.

Added in rev B (2026-08): R15 10 kΩ 0603 (Q3 base pull-down); keep-alive
group Q4 AO3400A SOT-23 + R16 47 Ω 2512 2 W + R17 100 Ω 0603 + R18 100 kΩ
0603 (§2.7). BZ1 uses the four-pad land pattern (§2.3).

Kept identical to v2a (part choices, values, LCSC preferences): D1–D8
WS2812B + 100 nF each + 2×47 µF, U5 SN74AHCT1G125 (+ alternates note),
33 Ω, BZ1 MLT-8530 + Q3 S8050 + D_FLY 1N4148W + 22 Ω 0805 + 470 Ω, SW1
tact + 10 kΩ, D9 + 1 kΩ, D_ESD1/2 PESD5V0S2BT class, 2× 1 kΩ ADC series +
2× 100 nF, XRLIM1/2 + XRS1/2 1×4 female headers, 4× M3 holes. J1/J2/J6
are KF128-5.08-2P-class screw terminals (owner change 2026-07-30). Prefer JLC basic parts; every BOM line resolved to
an in-stock LCSC number, basic/extended flagged.

## 5. Self-check list (all must pass)

1. ERC 0 errors; DRC 0 violations, 0 unconnected. Rules: clearance
   ≥ 0.2 mm, track ≥ 0.25 mm (5V + LED chain 0.5 mm), via 0.6/0.3.
2. J4↔J5 column distances measured on the finished board: inner 22.86 mm,
   outer 25.40 mm (report the measured numbers in NOTES.md). Pin-1 ends
   aligned. Pitch 2.54 mm everywhere along both sockets.
3. The pin→net table in §1 verified pin-by-pin against the schematic
   (list the 5 signal + 6 power/ground connections in NOTES.md).
4. No component taller than 2 mm inside the dev-board zone; every
   owner-facing part outside it (list the zone rectangle used).
5. U5 /OE grounded; WS2812 data through the buffer; no `5V` on any ESP32
   signal pin.
6. Every footprint cross-checked against its LCSC part datasheet
   (headers, terminals, buzzer, tact, WS2812B pin 1).
7. BOM lines all in stock, LCSC numbers cited, THT assemblability
   confirmed or the fallback applied and noted.
8. CPL rotation notes for JLC preview (WS2812B, SOT-23) in NOTES.md.
9. Renders committed: `renders/top.png`, `renders/bottom.png`,
   `renders/schematic.pdf` (rev B adds `renders/bz1-closeup.png`).
10. (rev B) `fab/bom.csv` / `fab/cpl.csv` regenerated by `gen/gen_fab.py`
    diff clean against `fab/revA-as-ordered/` for every unchanged
    designator (positions, rotations, LCSC numbers) — the THT-centroid and
    WS2812B +180° corrections are generated, never hand-edited.

## 6. Deliverables (in `pcb/hitscan-v2b/`)

`hitscan-v2b.kicad_pro` / `.kicad_sch` / `.kicad_pcb` + local libs and
generator scripts; `fab/hitscan-v2b-revB-gerbers.zip`, `fab/bom.csv`,
`fab/cpl.csv` (rev A as-ordered copies under `fab/revA-as-ordered/`);
`renders/top.png`, `renders/bottom.png`, `renders/schematic.pdf`,
`renders/bz1-closeup.png`; `VERIFY-BEFORE-ORDERING.md` (the jlcpcb.com
click-path checklist); `ORDERING.md` (JLCPCB click-by-click, options,
qty 5 vs 30 cost, and the owner's plug-in assembly incl. "press the dev
board evenly into both sockets, USB end over the USB THIS END marking");
`NOTES.md` (assumptions, substitutions, ERC/DRC reports, preview checklist).

## 7. Firmware coupling

Unchanged from the v2 environments: `platformio.ini` env `vest-v2`
(`SENSOR_MODE=MODE_PRESSURE`, `SENSOR_PIN=32`, `SENSOR_PIN2=33`,
`BUZZER_PASSIVE=1`, `NUM_LEDS=8`, `HIT_THRESHOLD=2000`,
`DEBOUNCE_MS=1000`); `vest-v2-cal` adds `CALIBRATION=1`. Same GPIOs as the
breadboard, so calibration data carries over.

Rev B keep-alive (§2.7): both v2 envs also define `KEEPALIVE_PIN=23`,
`KEEPALIVE_ON_MS=0`, `KEEPALIVE_PERIOD_MS=8000`. With `KEEPALIVE_ON_MS=0`
the pin is driven LOW in `setup()` and nothing else happens (load off). To
enable, change `-DKEEPALIVE_ON_MS=0` to e.g. `-DKEEPALIVE_ON_MS=300` in
`[v2_base]` of `platformio.ini` (a 300 ms / ~106 mA pulse every 8 s) and
reflash (edit the value in place — appending a second `-D` redefines the
macro with a warning). The loop is non-blocking
(`millis()`-based, runs every `loop()` pass including calibration mode).
The right on-time/period depends on the power bank: start at 300 ms / 8 s;
if the bank still sleeps, lengthen the pulse (600 ms) or shorten the period
(5 s); if it never slept, try 0 first — some banks stay awake on the dev
board's idle draw alone. Average extra draw at 300 ms / 8 s ≈ 4 mA.
