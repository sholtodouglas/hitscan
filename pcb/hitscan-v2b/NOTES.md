# Hitscan v2b — build notes, assumptions, substitutions, open items

Generated 2026-07-30 from `pcb/hitscan-v2b/SPEC.md` (the design spec).
Everything the spec left open, every deviation, and everything that deserves
a human eye before money is spent is recorded here.

**Rev B (2026-08) supersedes the rev A sections below wherever they differ
— see "Rev B (2026-08)" at the end of this file. The rev A text is kept as
the record of what was ordered (and cancelled).**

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

---

# Rev B (2026-08)

## Why

Rev A (JLC order SMT026073160442, 2026-07-30) was cancelled and refunded at
JLC's engineering review: the community-sourced `Buzzer_MLT-8530` footprint
had TWO pads, the real Huaneng MLT-8530 (C94599) has FOUR corner pads (two
coil terminals + two mechanical tabs) — "part has more pads than board".
Rev B fixes that and folds in everything else learned from the round-trip.
Branch `pcb-v2b-revB`, work in place; the exact rev A upload set is
preserved under `fab/revA-as-ordered/` (gerbers zip + unzipped, bom.csv,
cpl.csv, pos_raw.csv) so every regenerated file diffs against it.

## Toolchain (rev B session, 2026-08-31)

Same recipe as rev A, reconstructed from scratch in a fresh container
(Ubuntu 24.04, distro KiCad 7 not installed):

- KiCad **9.0.3** from Ubuntu *questing* .debs: resolve the closure of
  `kicad kicad-symbols kicad-footprints python3.13 libpython3.13-stdlib`
  plus `libc6 libgcc-s1 libstdc++6 zlib1g` from the questing `main` +
  `universe` Packages indexes (205 packages, 178 MB), `dpkg-deb -x` each
  into `/opt/q`, then a `/opt/q/run` wrapper that execs
  `/opt/q/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2 --library-path …`
  with `PYTHONHOME=/opt/q/usr`, `KICAD9_*_DIR` and `LIBGL_DRIVERS_PATH`
  set. Symlink `/opt/q/usr/lib/kicad/*.kiface` into
  `/opt/q/usr/lib/x86_64-linux-gnu/` (kicad-cli looks for them there) and
  `/usr/share/kicad -> /opt/q/usr/share/kicad` (api schema path).
  `/opt/q/run kicad-cli version` → `9.0.3`; `pcbnew.GetBuildVersion()` →
  `9.0.3+dfsg-1`.
- freerouting 1.9.0 jar fetched from GitHub releases — **not run** for
  rev B: the routing is frozen in `hitscan-v2b.ses`; the new nets are
  hand-routed deterministically in `gen/finish_pcb.py`.
- Renders: `xvfb-run -a /opt/q/run kicad-cli pcb render …` works
  (software GL from the questing mesa in /opt/q).
- PlatformIO 6.1.19 via pip. This time the PlatformIO registry and GitHub
  release downloads were reachable, so `pio run` pulled Espressif 32
  platform **7.0.1** / arduino-esp32 **3.20017** (framework 3.x) and the
  lib_deps normally; no pioarduino zip or hand-installed SCons needed.
- easyeda2kicad 1.0.1 via pip — easyeda.com's API **was reachable**
  (see cross-check below). jlcpcb.com part pages and the JLC part-search
  API (`/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList`)
  also answered, which is where today's stock/basic-extended data comes from.

Reproduce the board: `gen_sch.py → gen_pcb.py → finish_pcb.py → gen_fab.py`
(+ `bz1_closeup.py` for the close-up). `gen_pcb.py` always rebuilds from
scratch and `finish_pcb.py` imports the frozen .ses, so run them as a pair.

## Change list

### 1. BZ1 four-pad footprint (`hitscan-v2b.pretty/Buzzer_MLT-8530.kicad_mod`)

Ground truth = JLCPCB/EasyEDA library package for C94599,
`BUZ-SMD_4P-L8.5-W8.5-P8.50-BR`:

| pad | at (mm, +y down) | size | function | net |
|---|---|---|---|---|
| 1 | (−3.6, +3.6) bottom-left | 2.4 × 2.4 | coil "+" | `BZ_HI` (3V3 via R13 22 Ω) |
| 2 | (+3.6, +3.6) bottom-right | 2.4 × 2.4 | coil | `BZ_DRV` (Q3 collector, D_FLY1 anode) |
| 3 | (+3.6, −3.6) top-right | 2.4 × 2.4 | mechanical tab | none |
| 4 | (−3.6, −3.6) top-left | 2.4 × 2.4 | mechanical tab | none |

Body 8.5 × 8.5 (3.0 tall). Silk mirrors EasyEDA's cues: 8.5 mm square
outline with the corners left open at the pads, "+" inside the body beside
pad 1 (1.6 mm) **and** a second "+" just outside the body beside pad 1
(1.2 mm), a filled triangle at the centre of the pad-3/pad-4 edge pointing
at that edge. Courtyard ±5.05 mm (0.25 mm beyond the pad extents).

**easyeda2kicad cross-check: reachable, and identical.**
`easyeda2kicad --full --lcsc_id=C94599` produced
`BUZ-SMD_4P-L8.5-W8.5-P8.50-BR` with pads 1..4 at exactly (−3.6, 3.6),
(3.6, 3.6), (3.6, −3.6), (−3.6, −3.6), 2.400 × 2.400 rect, silk lines
±2.17..±4.25, the same triangle (−1,−2.5)/(1,−2.5)/(0,−3.5) and "+" near
pad 1; its symbol names pin 1 "+" and pins 2/3/4 plain. Same numbers as
read off jlcpcb.com/partdetail/C94599 — our footprint reproduces them.

**Placement.** Rev A had the coil pads at (68.4, 32.4)/(68.4, 39.6) (left
edge of a part centred at (72.0, 36.0), rot 0), i.e. the true pattern
rotated 90° minus the mechanical pads. Rev B: **BZ1 at (72.1, 36.0),
rotation 270°** → pad 1 (68.5, 32.4) = BZ_HI, pad 2 (68.5, 39.6) = BZ_DRV,
pad 3 (75.7, 39.6), pad 4 (75.7, 32.4). The existing BZ_HI/BZ_DRV tracks
end 0.1 mm off the new pad centres, well inside the 2.4 mm pads — **zero
track changes**. The 0.1 mm x-nudge is the only reason the position is not
exactly rev A's: with the 0.25 mm courtyard the part at 72.0 overlapped
D_FLY1's (stock KiCad SOD-123, generous ±2.4 mm) courtyard by 0.05 mm,
which is a DRC error; at 72.1 the gap is +0.05 mm (bodies are 1.2 mm
apart). Clearances: pads 3/4 outer edge at x = 76.9 → **1.10 mm** to the
board edge (≥ 0.5 required), pad 4 top edge y = 31.2 → 1.1 mm below the
antenna keepout (y ≤ 30.1). `finish_pcb.py` now re-applies design.py
placement after the .ses import, because the frozen .ses carries rev A's
placement section (BZ1 at 72.0/0°) and KiCad's SES importer applies it.

### 2. Rev A hand-fixes baked into the generators

`gen/gen_fab.py` rewritten to read the finished `.kicad_pcb` with pcbnew
(no `pos_raw.csv` step): (a) any footprint with a plated-through pad is
reported at the **centre of its pad field** (JLC places by part centre;
KiCad anchors sockets/terminals at pin 1); (b) footprint
`LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm` gets **+180°** (JLC preview, rev A);
(c) LCSC numbers now live in design.py: J5 → C2977589, D9 → C12624 (see
"engineering calls" for why not C2297), plus the BOM `NAME` map; (d) SOT-23
/ SOT-23-5 / SOD-123 keep KiCad's rotation exactly as rev A's accepted
preview did, and Q4 follows Q3's convention (no offset).

**Acceptance test — `fab/cpl.csv` and `fab/bom.csv` vs `fab/revA-as-ordered/`:**

All 45 rev A designators still exist. 44 of 45 come out with identical
X / Y / rotation / layer; every LCSC number identical except D9. Deltas:

| designator | rev A | rev B | why |
|---|---|---|---|
| BZ1 (CPL) | 72.0000, 36.0000, 0.0 | 72.1000, 36.0000, −90.0 | new 4-pad pattern; rotated so coil pads keep the rev A pad centres; +0.1 mm courtyard nudge (item 1) |
| D9 (BOM) | C2297 "LED (power indicator - any colour fine)" | C12624 "LED green 0603 (power indicator)" | C2297 is KENTO **KT-0805G, an 0805 part** (EasyEDA package `LED0805-R-RD`, pads 1.0 × 1.4 at ±1.05) on our 0603 footprint — it was accepted by JLC's BOM matcher in rev A but is a physical mismatch; C12624 is the same maker's 0603 (`LED0603-RD`, pads 0.8 × 0.8 at ±0.75, pin 1 = K at −x like KiCad's), 261 k in stock, extended |
| R5 line (BOM) | `10k, R5` | `10k, "R5,R15"` | R15 shares C25804 |
| new rows | — | Q4, R15, R16, R17, R18 (CPL); AO3400A, 47R 2512, 100R, 100k (BOM) | items 4–5 |

Everything else (C8–C21, D1–D8 at 180.0, D_ESD1/2, D_FLY1, J1/J2/J6
centroids 13.04/29.54/60.54, J4 30.86/38.00/90, J5 32.13/13.87/90, Q3 −90,
R5–R14, SW1, U5, XRLIM1/2 10.00/33.01, XRS1/2 21.51/44.51): byte-identical
lines. BOM row order: unchanged except the 10k line moved up one slot
(group key is now R15) and the four new rows.

Copper diff vs the rev A board (scripted, pcbnew): all 173 rev A track
segments present unchanged; 16 new segments (KEEPALIVE, +5V feed, KA_*,
Q3B stub); 3 new vias (+5V ×2, KEEPALIVE); one GND stitching via moved
0.016 mm (52.789 → 52.805, 13.529) because the stitcher's search order
changed with the new obstacles — cosmetic. R13's pads report 0.001 mm
different after the placement re-apply (nm rounding).

### 3. Footprint cross-check against LCSC/EasyEDA (easyeda2kicad, paced 5 s)

All fetched today via `easyeda2kicad --full --lcsc_id=…` (network OK).

| part | EasyEDA package (theirs) | their pads | our footprint / pads | verdict |
|---|---|---|---|---|
| BZ1 C94599 | BUZ-SMD_4P-L8.5-W8.5-P8.50-BR | 4 × 2.4 sq at (±3.6, ±3.6) | `Buzzer_MLT-8530` rev B: identical | ✅ fixed (rev A had 2 pads) |
| SW1 C318884 | SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5 | 4 × 1.0 × 0.75 at (±3.0, ±1.85) | `SW_SMD_TS-1187A`: 4 × 1.3 × 0.9 at (±3.1, ±1.85) | ✅ ours fully covers theirs (outer edge 3.75 vs 3.5, inner 2.45 vs 2.5 — 0.05 mm more inward, still on the terminal); same-side pairing (pads on one short side = one contact) matches their A/B–C/D |
| D1–D8 C2761795 | LED-SMD_4P-L5.0-W5.0-TL_WS2812B-B | 1.5 × 1.0 at (±2.45, ±1.65); 1 top-left, 4 top-right, 3 bottom-right, 2 bottom-left | KiCad `LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm`: 1.5 × 0.9 at the same four positions, same numbering | ✅ geometry identical; keep the +180° CPL correction (JLC's reel zero, seen in the rev A preview) |
| J1/J2/J6 C474952 | CONN-TH_P5.08_KF128-5.08-2P | 2 × Ø2.4 pad, drill 1.6, pitch 5.08 | `TerminalBlock_bornier-2_P5.08mm`: Ø3.0 pad, drill 1.52, pitch 5.08 | ✅ pitch identical; 1.52 drill vs their 1.6 for a ~1.0 mm pin — fine (rev A accepted by JLC) |
| J4 C319202 | HDR-TH_19P-P2.54-V-F | Ø1.6 pad, drill 1.05, 2.54 pitch | `PinSocket_1x19_P2.54mm_Vertical`: 1.7 pad, drill 1.0, 2.54 | ✅ |
| J5 C2977589 | HDR-TH_40P-P2.54-V-F-R2-C20-S2.54 | Ø1.6, drill 1.0, 2.54 pitch, row spacing 2.54 | `PinSocket_2x20_P2.54mm_Vertical`: 1.7 pad, drill 1.0, rows 2.54 | ✅ |
| XR* C2718488 | HDR-TH_4P-P2.54-V-F | 1.7 pad, drill 1.1, 2.54 | `PinSocket_1x04_P2.54mm_Vertical`: 1.7 pad, drill 1.0 | ✅ (0.5 mm square pins) |
| U5 C7484 | SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BR | 1.1 × 0.6 at (±1.3, 0/±0.95) | KiCad `SOT-23-5`: 1.32 × 0.6 at (±1.137, 0/±0.95) | ✅ standard land; **their 0° has pin 1 bottom-right = KiCad's rotated 180°** (see rotation note) |
| D_FLY1 C81598 | SOD-123F_L2.7-W1.6-LS3.8-RD | 1.1 × 1.0 at (±1.73), pin 1 = K at −x, bar at −x | KiCad `D_SOD-123`: 0.9 × 1.2 at (±1.65), pad 1 = K at −x | ✅ same orientation at 0°; overlap fine |
| D9 C12624 (new) | LED0603-RD | 0.8 × 0.8 at (±0.75), pin 1 = K at −x | KiCad `LED_0603_1608Metric`: 0.88 × 0.95 at (±0.787), pad 1 = K at −x | ✅ (replaces C2297 = `LED0805-R-RD`, 1.0 × 1.4 at ±1.05: **0805, mismatch**) |
| Q3 C2146 | SOT-23-3_L3.0-W1.7-P0.95-LS2.9-BR | 1.037 × 0.532 at (±1.1, ±0.95) | KiCad `SOT-23`: 1.48 × 0.6 at (±0.938, ±0.95) | ✅ their 0° pin 1 bottom-right = KiCad 180° |
| Q4 C20917 (new) | SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR | 1.0 × 0.65 at (±1.0, ±0.95) | KiCad `SOT-23` | ✅ as Q3; symbol pins G=1, S=2, D=3 = KiCad `Q_NMOS_GSD` |
| R15/R17/R18 C25804/C22775/C25803 | R0603 | 0.806 × 0.864 at ±0.75 | `R_0603_1608Metric` 0.8 × 0.95 at ±0.825 | ✅ |
| R16 C175430 (new) | (2512, not fetched — generic) | standard 2512 | `R_2512_6332Metric` 1.23 × 3.35 at ±2.962 | ✅ generic chip resistor |

**SOT-23 rotation note.** EasyEDA's SOT-23/SOT-23-5 zero orientation is
KiCad's rotated 180° (pin 1 bottom-right vs top-left). Whether JLC's
placement database uses that or the reel orientation is exactly what
"Confirm Parts Placement" exists for: rev A's preview was accepted with
raw KiCad rotations for Q3/D_ESD1/D_ESD2/U5/D_FLY1, so rev B keeps them and
gives Q4 the same treatment; the well-known community rotation table
(JLCKicadTools) would instead add 180° to SOT-23 and SOD-123. **If Q3
looks flipped in the preview, Q4 will too — rotate both 180°;** the pin-1
silk dots (item 6) make that a one-glance check. D_FLY1's cathode bar
likewise.

### 4. Q3 base pull-down

R15 = 10 kΩ 0603 (C25804, same line as R5, basic) from Q3 base (net
`Q3B`) to GND at (65.5, 44.6), directly below R12. Hand-routed: a 0.3 mm
F.Cu stub from R15.2 up to the existing Q3B corner at (66.325, 43.009);
R15.1 lands in the F.Cu GND pour (DRC connectivity confirmed). Designator:
the task named it R14 but R14 is already the 33 Ω LED data resistor
(unchanged since rev A), so the new parts are **R15–R18**, not R14–R17.

### 5. Power-bank keep-alive load (SPEC §2.7)

| ref | part | LCSC | JLC | stock today | price @1 |
|---|---|---|---|---|---|
| Q4 | AO3400A N-MOSFET SOT-23 | C20917 | basic | 1 125 867 | $0.068 |
| R16 | 47 Ω 2512 **2 W** Ever Ohms CRH2512J47R0E04Z | C175430 | extended | 10 641 | $0.042 |
| R17 | 100 Ω 0603 | C22775 | basic | 15 118 133 | $0.009 |
| R18 | 100 kΩ 0603 | C25803 | basic | 23 595 498 | $0.004 |

No basic-library 47 Ω 2512 exists at JLC (searched; basic hits are 0603/
0805 only). C175430 (2 W, ±5 %) was chosen over the 1 W UNI-ROYAL C15261
(17 728 in stock, $0.092) — twice the rating at half the price; C15261 is
the drop-in alternate. P23 = J5 position 18 (pins 35+36) → `KEEPALIVE`.

Placement (all top, outside the dev-board zone x > 64.05 and the antenna
keepout): R16 (68.9, 19.2) 0°, Q4 (75.0, 19.3) 270° (gate top-right,
source top-left, drain bottom), R18 (75.0, 14.4) 270°, R17 (75.5, 11.6) 0°.
Routing: +5V tapped from the LED rail with a via at (63.2, 2.12) on the
y = 2.12 rail between D2 and D1, B.Cu down x = 63.2 and diagonally to a via
at (65.938, 16.9), F.Cu into R16.1 — all 0.5 mm. Drain R16.2 → Q4.3 on
F.Cu 0.5 mm. Gate node Q4.1 → R18.1 → R17.1 on F.Cu 0.25 mm. KEEPALIVE:
J5.35↔J5.36 link, then B.Cu from J5.36 down to y = 20.8, east to x = 76.8
(0.6 mm above the keepout), up the right margin (1.2 mm from the edge) to
a via at (76.8, 11.6) into R17.2. Nearest ADC-net copper (R10/R11/C17/C18
at x ≤ 39) is > 12 mm away. Silk `KEEP-ALIVE` (1.0 mm) at (67.5, 22.0),
inside the keepout strip (silk only, no copper there). Firmware: see §7
of SPEC and "Firmware" below.

### 6. Silkscreen polarity / orientation marks (all ≥ 0.15 mm stroke)

- D_FLY1: 0.3 mm cathode bar 1.15 mm beyond pad 1 (K). Netlist check:
  D_FLY1 pad 1 = `BZ_HI` = the 3V3 side → cathode toward the supply, anode
  on `BZ_DRV` — correct flyback polarity across the coil.
- D9: 0.25 mm bar over the cathode end (pad 1, net `D9K` → R8). The LED
  sits 0.8 mm from SW1's pad, so the bar is above pad 1 rather than
  beside it.
- D1–D8: a 1.0 mm "1" directly above each pad 1 (VDD, top-left), between
  the LED body and its 100 nF (in addition to the footprint's own 0.8 mm
  "1" on the left).
- BZ1: "+" ×2 and the triangle, per item 1.
- Q3 / Q4: filled 0.2 mm-radius dot outside pad 1 (base / gate).
- Board name front and back: `HITSCAN v2b  rev B  2026-08` (front 1.0 mm,
  back 1.5 mm).
- All marks are off pads and clear of exposed copper; the only DRC silk
  warnings are the same rev A cosmetics (ref designators touching part
  outlines, sub-0.8 mm text).

### 7. `VERIFY-BEFORE-ORDERING.md`

Added — the concrete jlcpcb.com click-path used on rev A, updated for the
rev B file names, BZ1's four pads, the SOT-23 rotation check and the order
remark. ORDERING.md and HANDOFF.md point at it.

### 8. Socket contact check (no change)

JLC's own attribute tables (jlcpcb.com/partdetail) today:

| part | hole type attribute | notes |
|---|---|---|
| C319202 BOOMELE 2.54-1×19P | **Square Hole**, Top, 2.54 mm | standard stamped-contact female header |
| C2977589 ZHOURI 2.54-2×20 | **Square Hole**, 8.5 mm insulation, 2.5 A, row spacing 2.54 | standard stamped-contact female header |
| C2718488 BOOMELE 2.54-1×4P | **Square Hole**, contact material Bronze, 3 A | standard stamped-contact female header |

LCSC's "Square Hole" is the stamped dual-leaf (bellows) contact family
that accepts 0.64 mm square header pins and 0.5–0.6 mm round leads;
machined/turned-pin sockets are listed as "Circular Hole". All three are
the right type — the dev board's square pins and the axial resistor legs
both seat.

## Stock / basic-extended check (jlcpcb.com, 2026-08-31)

| LCSC | part | refs | JLC lib | stock | price @1–49 |
|---|---|---|---|---|---|
| C94599 | MLT-8530 | BZ1 | **extended** (rev A notes said basic) | 83 206 | $0.208 |
| C14663 | 100 nF 0603 | C8–C18 | basic | 69 M | $0.015 |
| C96123 | 47 µF 1206 | C20, C21 | **basic** (was extended at the rev A check) | 970 440 | $0.253 |
| C2761795 | WS2812B-B/T | D1–D8 | extended | 192 921 | $0.086 |
| C12624 | KT-0603G green | D9 | extended | 261 515 | $0.012 |
| C2841440 | PESD5V0S2BT | D_ESD1/2 | extended | **901** (low; 10 needed) | $0.044 |
| C81598 | 1N4148W | D_FLY1 | basic | 1.79 M | $0.012 |
| C474952 | KF128-5.08-2P-AA | J1/J2/J6 | extended, hand-solder THT | 37 880 | $0.191 |
| C319202 | 2.54-1×19 female | J4 | extended, THT | 5 484 | $0.171 |
| C2977589 | 2.54-2×20 female | J5 | extended, THT | 46 447 | $0.317 |
| C2146 | S8050 | Q3 | basic | 645 930 | $0.017 |
| C20917 | AO3400A | Q4 | basic | 1.13 M | $0.068 |
| C21190 | 1 kΩ 0603 | R8/R10/R11 | basic | 32 M | $0.003 |
| C23179 | 470 Ω 0603 | R12 | basic | 6.7 M | $0.003 |
| C17561 | 22 Ω 0805 | R13 | basic | 2.06 M | $0.005 |
| C23140 | 33 Ω 0603 | R14 | basic | 6.3 M | $0.003 |
| C25804 | 10 kΩ 0603 | R5, R15 | basic | 32 M | $0.003 |
| C175430 | 47 Ω 2512 2 W | R16 | extended | 10 641 | $0.042 |
| C22775 | 100 Ω 0603 | R17 | basic | 15 M | $0.009 |
| C25803 | 100 kΩ 0603 | R18 | basic | 23.6 M | $0.004 |
| C318884 | TS-1187A-B-A-B | SW1 | basic | 940 281 | $0.021 |
| C7484 | SN74AHCT1G125DBVR | U5 | extended | 27 558 | $0.100 |
| C2718488 | 2.54-1×4 female | XRLIM1/2, XRS1/2 | extended, THT | 162 895 | $0.078 |

23 BOM lines: 13 basic, 10 extended. Not used: C50982 (2×20, stock 0 —
confirms the rev A swap), C72043 (0603 green, stock 1), C2297 (0805 part).
C2841440 at 901 pcs is the only line that could run out — any SOT-23 dual
TVS with common pin 3 (e.g. PESD5V0S2BT from another maker) drops in.

## Cost estimate, qty 5 (HASL lead-free, economic assembly, before shipping)

Parts ≈ $3.35/board at the 1–49 tiers (BZ1 0.21, WS2812B ×8 0.69, 47 µF ×2
0.51, KF128 ×3 0.57, sockets 0.17 + 0.32 + 4 × 0.08, U5 0.10, rest < 0.30)
→ ~$17 + JLC's attrition extras ≈ **$19**. Extended-part feeder fees
10 × $3 = **$30** (rev A: 8 lines, but C96123 went basic and C12624 +
C175430 are extended). Setup + stencil ≈ $9.5, SMT + THT labour ≈ $19,
PCB ≈ $10. **Total ≈ $88 (≈ $17.5/board)**, vs ≈ $80 estimated for rev A;
qty 30 ≈ $240. ±30 %.

## Firmware

`firmware/vest/main.cpp`: `#ifdef KEEPALIVE_PIN` block — `pinMode(OUTPUT)` +
`LOW` in `setup()`; `serviceKeepAlive()` at the top of `loop()` (runs in
calibration mode too) drives HIGH for `KEEPALIVE_ON_MS` every
`KEEPALIVE_PERIOD_MS` with `millis()`, compiled out entirely when
`KEEPALIVE_ON_MS` is 0 (pin still LOW). `platformio.ini` `[v2_base]` (which
both `vest-v2` and `vest-v2-cal` extend) adds
`-D KEEPALIVE_PIN=23 -D KEEPALIVE_ON_MS=0 -D KEEPALIVE_PERIOD_MS=8000`.

`pio run -e vest-v2 -e vest-v2-cal` (scratch copy, Espressif 32 7.0.1,
arduino-esp32 3.20017): **both SUCCESS** — vest-v2 RAM 6.9 % (22 656 B),
Flash 23.7 % (310 525 B).

## Verification status (rev B)

```
ERC (kicad-cli 9.0.3, --severity-all):  0 errors, 0 warnings
DRC (kicad-cli 9.0.3, --severity-error): 0 violations, 0 unconnected, 0 footprint errors
DRC --severity-all: only warnings — 48 silk_overlap, 37 text_height,
  12 silk_over_copper, 2 silk_edge_clearance — the rev A cosmetic set
  (ref designators over part outlines, small labels, H1/H2 refs at the
  corner arcs); none involve the new parts or marks.
gen_pcb.py: socket geometry inner 22.86 / outer 25.40 mm, courtyard
  overlaps 0, zone check clean.
```

Gerbers: same layer set and options as rev A (Protel extensions, X2
attributes, Excellon metric decimal merged PTH/NPTH, Gerber X2 drill map);
Edge_Cuts geometry identical to rev A (segments emitted in a different
order only); drill file differs only by the three new vias and the
0.016 mm stitch-via move.

## Engineering calls made without asking (all logged)

1. **New designators R15–R18** instead of the requested R14–R17 (R14 is
   taken by the LED data 33 Ω; renaming it would break the rev A CPL/BOM
   identity test).
2. **D9 → C12624, not C2297.** The rev A order-time swap to C2297 put an
   0805 LED on the 0603 footprint (found by the item 3 cross-check — the
   same class of error as the buzzer). Options were an 0805 footprint for
   D9 (needs a local re-route: the D9K track runs under the bigger pad 2)
   or an 0603 part; the 0603 part keeps the board copper identical to
   rev A. Costs one extended feeder fee (+$3).
3. **BZ1 x = 72.1 (+0.1 mm)** for courtyard clearance to D_FLY1, see item 1.
4. **BZ1 is extended, not basic** at JLC today; design.py flag corrected.
5. **R16 = 2 W part** (C175430) rather than a 1 W one — same 2512 land.
6. **SOT-23/SOD-123 CPL rotations left as rev A** (accepted preview),
   Q4 like Q3; the community table says +180 — the preview decides.
7. **KEEPALIVE runs on B.Cu below the group** instead of a north route:
   every F.Cu path east from J5 crosses the LED_D1 diagonal, and a north
   B.Cu lane crosses the +5V descent.
8. **`KEEP-ALIVE` label sits inside the antenna keepout strip** (y = 22):
   the only 1 mm-tall space near the group; the keepout forbids copper,
   not silk.
9. **D9 cathode bar above the LED**, not beside it (SW1's pad is 0.8 mm
   away on that side).
10. `pos_raw.csv` is no longer produced (gen_fab reads the board); the rev A
    one stays under `fab/revA-as-ordered/`.

## Open items for the owner (rev B)

1. Upload `fab/hitscan-v2b-revB-gerbers.zip`, `fab/bom.csv`, `fab/cpl.csv`
   and walk `VERIFY-BEFORE-ORDERING.md`. The two things that changed
   visually vs the rev A preview: BZ1 (four pads, "+" at the top-left pad)
   and the five small parts right of J5 / under R12.
2. In the placement preview, compare Q3, Q4, U5, D_ESD1/2 and D_FLY1 pin-1
   (dot / cathode bar) with `renders/top.png`; rotate 180° if flipped.
3. Keep-alive stays disabled in firmware until the bank is tested; enable
   per SPEC §7 if the bank sleeps.
4. Stock at order time: C2841440 (901), C319202 (5 484), C175430 (10 641).
