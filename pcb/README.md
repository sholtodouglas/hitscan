# Hitscan v2 — vest controller PCB (design spec)

**Goal: an assembled board straight from JLCPCB. Zero soldering by the owner.**
Owner's total assembly per vest: plug USB-C from the power bank into the
board, poke the two pad pigtails into push terminals, poke four axial
resistors into their sockets, screw the board to standoffs. That's it.

This document is the source of truth. The KiCad project, Gerbers, BOM and
CPL under `pcb/hitscan-v2/` are generated from it — if they disagree, this
file wins and the files get regenerated.

Sibling design: **`pcb/hitscan-v2b/`** (spec: `pcb/hitscan-v2b/SPEC.md`) is
the carrier-board variant — the owner's existing 38-pin ESP32 dev board
plugs into two socket strips, and everything the dev board already provides
(USB, USB-serial, LDO, auto-reset) is deleted. v2a (this file) stays the
integrated-module fleet option.

Supersedes the v1 through-hole carrier design (deleted; see git history at
`28b8cec`). v1 assumed a socketed 30-pin dev board and hand assembly.

---

## 1. What the board is

One board in the Pelican 1010 Micro hip box. It replaces the ESP32 dev board,
the perfboard, the WS2812 ring and its cable, and the buzzer/button wiring.

```
                    ┌───────────── Hitscan v2 (≈ 72 × 52 mm) ─────────────┐
   USB-C ─────────► │ [USB-C]  PTC  CH340C  LDO      D9 D10  BOOT  RST   │
   (power + flash)  │                                                    │
                    │      ┌──────────────────┐   [BZ1]                    │
                    │      │ ESP32-WROOM-32E │            SW1 (reset)     │
                    │      │  (antenna →     │            J5  (ext reset) │
                    │      │   overhangs top │                            │
                    │      │   edge, no Cu   │   RLIM1 RS1   RLIM2 RS2    │
                    │      │   under it)     │   [====][====][====][====] │ ← 1×4 sockets,
                    │      └──────────────────┘                            │   resistors plug in
                    │  D1 D2 D3 D4 D5 D6 D7 D8   ← 8× WS2812B in a row      │
                    │  ● ●  ● ●  (M3 holes ×4)                           │
                    │        [ J1 CHEST ]      [ J2 BACK ]  ← push       │
                    │        [   +   S  ]      [   +   S ]     terminals   │
                    └────────────────────────────────────────────────────┘
```

## 2. Circuit

### 2.1 Power

```
USB-C receptacle (J3, 16-pin, USB2.0 only)
  VBUS ── F1 (PTC 750 mA hold, 1206) ── net 5V ──┬── U2 AMS1117-3.3 ── net 3V3
                                                 ├── WS2812B ×8 VDD
                                                 └── C bulk 100 µF
  CC1 ── R 5.1k ── GND
  CC2 ── R 5.1k ── GND        (mandatory: PD banks won't power up without them)
  D+ / D− ── U4 ESD (USBLC6-2SC6) ── CH340C UD+ / UD−
  SHIELD ── GND (0 Ω / direct)
  GND ── GND
```

- `5V` decoupling: 100 µF electrolytic-polymer or 2× 47 µF ceramic near the
  LED chain, plus 10 µF at the LDO input.
- `3V3` decoupling: 22 µF **tantalum** (case-B, low-ESR is NOT wanted here)
  at the LDO output — genuine AMS1117 needs its ESR zero for stability. If
  you'd rather stay all-ceramic, substitute a ceramic-stable LDO (AP2112K-3.3,
  HT7833, ME6211-3.3) and note it in NOTES.md. Plus 10 µF + 100 nF at the
  ESP32 module `3V3` pin (as close as possible); 100 nF at every IC VDD.
- Power LED: `3V3 ── D9 (green 0603) ── 1 kΩ ── GND`.

### 2.2 ESP32-WROOM-32E-N4 (U1)

| Module pin | Net | Notes |
|---|---|---|
| 3V3 | 3V3 | 10 µF + 100 nF right at pin |
| GND (all) + EP | GND | exposed pad to GND, thermal vias |
| EN | EN | 10 kΩ → 3V3, 1 µF → GND, → SW3 (RST tact) to GND, → auto-reset Q |
| IO0 | IO0 | 10 kΩ → 3V3, → SW2 (BOOT tact) to GND, → auto-reset Q |
| TXD0 (IO1) | TXD0 | → CH340C RXD |
| RXD0 (IO3) | RXD0 | → CH340C TXD (via 470 Ω series is fine) |
| IO32 | ADC_CHEST | ← 1 kΩ ← S1 node; 100 nF S-side of ADC pin to GND |
| IO33 | ADC_BACK | ← 1 kΩ ← S2 node; 100 nF to GND |
| IO5 | LED_DATA_3V3 | → U5 level shifter input |
| IO18 | BUZZ | → 470 Ω → Q3 base (buzzer driver) |
| IO19 | RESET_BTN | → SW1 (game reset tact) to GND; also → J5 pin 1 (ext reset terminal, J5 pin 2 = GND). Internal pull-up in firmware; **also** fit 10 kΩ ext pull-up to 3V3 |
| IO2 | LED_STATUS | → D10 (blue 0603) → 1 kΩ → GND |
| IO12 (MTDI) | — | **leave unconnected** (strapping) |
| all other IO | — | unconnected; do NOT tie to GND/3V3 |

Strapping sanity: IO0 pulled up (run mode), IO2 pulled down through
D10+1k (fine, must not be high), IO5 has module-internal pull-up and the
level shifter input is high-Z at reset (fine), IO12 floating (module default
3.3 V flash), IO15 floating (has internal pull-up; harmless).

**Antenna keepout:** the module sits at a board edge with its antenna
region overhanging or over a full copper cut-out on ALL layers; no copper,
no traces, no ground pour within the antenna keepout per Espressif's
hardware design guidelines (≥ 15 mm clear beyond the antenna, both sides).

### 2.3 USB-serial + auto-reset (U3 CH340C, Q1/Q2)

CH340C at 3.3 V: `VCC = 3V3`, `V3 = 3V3` (tie V3 to VCC when running at
3.3 V), 100 nF at VCC. Internal oscillator — no crystal.

```
CH340C TXD ──────────► ESP32 RXD0
CH340C RXD ◄────────── ESP32 TXD0
CH340C DTR ── R 10k ── Q1 base ; Q1: NPN (S8050), C → EN,  E → RTS-line
CH340C RTS ── R 10k ── Q2 base ; Q2: NPN (S8050), C → IO0, E → DTR-line
```
(Standard NodeMCU/ESP32-DevKitC cross-coupled auto-program circuit —
copy it exactly from the ESP32-DevKitC-V4 reference schematic. DTR→Q1
base with emitter tied to RTS; RTS→Q2 base with emitter tied to DTR.)

Manual fallback: SW2 BOOT (IO0→GND) and SW3 RST (EN→GND) tact switches,
so the board is flashable even if auto-reset misbehaves.

Unpopulated 1×6 2.54 mm debug pad row J6: 3V3, GND, TXD0, RXD0, EN, IO0
(labelled on silk). No connector fitted.

### 2.4 Pad divider channels (×2, identical — CHEST and BACK)

This is the hit sensor. Each Velostat pad connects via a 2-pin push-spring
terminal. **Both resistors in each channel are pluggable, not soldered** —
each resistor position is a 1×4 2.54 mm female header; the axial resistor's
legs push into holes 1 and 4 (7.62 mm span, standard ¼ W lead spacing when
bent). Holes 2 and 3 of each socket are NC (they exist only for spacing).

```
3V3 ── XRLIM1 [socket: 22 Ω] ── HI1 ── J1.1 (pad +)
                                        J1.2 (pad S) ── S1 ──┬── XRS1 [socket: 100 Ω] ── GND
                                                               └── 1 kΩ ── IO32
                                                                          └─ 100 nF ── GND
        D_ESD1: dual TVS (SOT-23, e.g. PESD5V0S2BT or SP0503BAHT) on J1.1 / J1.2 to GND
```

Channel 2 identical: `XRLIM2`, `HI2`, J2, `S2`, `XRS2`, IO33, D_ESD2.

- Sockets: XRLIM1, XRLIM2 silk-labelled `22R LIMIT`; XRS1, XRS2 labelled
  `100R SENSE`. Ship the boards with those values noted in the README; the
  owner plugs them from a resistor kit. Silk arrows show which two holes take
  the legs (mark holes 1 & 4 with a bar joining them).
- Worst case (pad shorted to 0 Ω): I = 3.3 V / (22 + 100) Ω ≈ 27 mA →
  16 mW in the limiter, 73 mW in the sense resistor — any ¼ W leaded part is
  fine, and the on-board 1 kΩ/100 nF SMDs see nothing.
- The push terminals: 2-pin, 2.54 mm (KF141R-2.54-2P or the 3.81 mm
  KF141V-3.81-2P — pick whichever JLC can place). Silk: `J1 CHEST` `J2 BACK`,
  pins `+` and `S`. Wire orientation doesn't matter (it's a resistive pad).
  **If JLC cannot assemble push-spring terminals, fall back to 5.08 mm screw
  terminals (KF128) — owner uses a small screwdriver instead. Note the
  substitution in the README.**

### 2.5 HP display — 8× WS2812B (D1–D8)

- Chain: IO5 → U5 pin A (SN74AHCT1G125, SOT-23-5, VCC = 5V) → U5 pin Y →
  33 Ω → D1 DIN; D1 DOUT → D2 DIN … → D8. D8 DOUT unconnected (or a test
  pad). **U5 pin 1 (/OE, active-low) tied hard to GND** — floating /OE
  tri-states the buffer and every board's LEDs are dead. 100 nF at U5 VCC.
- Each LED: VDD = 5V, 100 nF at each VDD pin.
- Placement: single straight row along the long edge opposite the pad
  terminals, 8 mm pitch, D1 nearest the ESP32 end. LEDs face up (top side —
  same side as everything else; board is mounted component-side toward the
  clear lid).
- Firmware maps HP → number of lit LEDs starting at D1.

### 2.6 Buzzer (BZ1, passive)

```
3V3 ── 22 Ω (0805) ── BZ1 (MLT-8530 passive magnetic transducer) ──┬── Q3 collector (S8050)
                                             D_FLY (1N4148W) across BZ1, cathode toward 3V3 side
Q3 emitter ── GND ;  Q3 base ── 470 Ω ── IO18
```
(MLT-8530 is a 3.6 V-rated ~16 Ω coil — run it from 3V3, not 5V; the 22 Ω
caps peak coil current ≈ 90 mA so Q3 stays saturated and cool.)
Firmware drives IO18 with `tone()` (build flag `BUZZER_PASSIVE=1`).

### 2.7 Reset

- SW1: 6×6 mm SMD tact, IO19 → GND. Game reset (lid open).
- J5: 2-pin push terminal in parallel with SW1 (pin 1 = IO19, pin 2 = GND)
  for a future glove-friendly external button on a pigtail. Silk: `EXT RST`.
- SW3 (chip reset / EN) and SW2 (BOOT) as in §2.3 — small, near USB, silk
  `RST` `BOOT` so nobody confuses SW3 with the game reset.

## 3. Bill of materials (per board)

Prefer **JLCPCB "basic" parts** wherever one exists; every substitution
is fine as long as function and footprint hold. The generated `bom.csv`
must list the exact LCSC number chosen for every line and note basic vs
extended. Quantities per board.

| Refs | Qty | Part | Package | Notes |
|---|---|---|---|---|
| U1 | 1 | ESP32-WROOM-32E-N4 | module | Espressif; N8 flash also fine |
| U2 | 1 | AMS1117-3.3 | SOT-223 | basic; 22 µF tantalum on output (or ceramic-stable LDO swap) |
| U3 | 1 | CH340C | SOP-16 | 3V3 supply, V3→3V3 |
| U4 | 1 | USBLC6-2SC6 | SOT-23-6 | USB D± ESD |
| U5 | 1 | SN74AHCT1G125 (or 74AHCT1G125GW) | SOT-23-5/SC-70-5 | 3V3→5V level shift for LED data |
| Q1–Q3 | 3 | S8050 (or MMBT3904) | SOT-23 | 2× auto-reset, 1× buzzer |
| D1–D8 | 8 | WS2812B (Worldsemi 5050) | 5×5 mm | RGB |
| D9 | 1 | LED green | 0603 | power |
| D10 | 1 | LED blue | 0603 | status (IO2) |
| D_FLY | 1 | 1N4148W | SOD-123 | buzzer flyback |
| D_ESD1,2 | 2 | dual TVS array (PESD5V0S2BT / SP0503BAHT class) | SOT-23 | pad line ESD |
| BZ1 | 1 | MLT-8530 passive buzzer | 8.5×8.5 mm SMD | basic at JLC |
| F1 | 1 | PTC resettable fuse 750 mA hold | 1206 | 5V input |
| J3 | 1 | USB-C receptacle 16-pin (HRO TYPE-C-31-M-12 class) | SMD | power + data |
| J1, J2 | 2 | 2-pin push-spring terminal (KF141R-2.54-2P class) | THT | pads; screw-terminal fallback |
| J5 | 1 | 2-pin push-spring terminal (same family) | THT | ext reset |
| XRLIM1, XRLIM2, XRS1, XRS2 | 4 | 1×4 female header, 2.54 mm, THT | THT | resistor sockets |
| J6 | 0 | 1×6 2.54 mm pads | — | **DNP**, footprint only |
| SW1, SW2, SW3 | 3 | 6×6×5 SMD tact | SMD | game reset, BOOT, RST |
| R (5.1k) | 2 | 5.1 kΩ | 0603 | CC1, CC2 |
| R (10k) | 5 | 10 kΩ | 0603 | EN, IO0, IO19 pull-ups; Q1/Q2 base |
| R (1k) | 4 | 1 kΩ | 0603 | D9, D10, 2× ADC series |
| R (470) | 1 | 470 Ω | 0603 | Q3 base |
| R (22, SMD) | 1 | 22 Ω | 0805 | buzzer series |
| R (33) | 1 | 33 Ω | 0603 | LED data series |
| C (100n) | 14 | 100 nF | 0603 | decoupling everywhere |
| C (1µ) | 1 | 1 µF | 0603 | EN RC |
| C (10µ) | 3 | 10 µF | 0805 | LDO in, module 3V3 |
| C (22µ) | 1 | 22 µF **tantalum**, case-A/B | 3216/3528 | LDO out (ESR needed) |
| C (100µ) | 1 | 100 µF | polymer / 2×47 µF 1206 | 5V bulk near LEDs |
| H1–H4 | 4 | M3 mounting hole, plated, GND | — | 3.2 mm |

**Not on the board / not from JLC** (owner already has): 22 Ω and 100 Ω
axial ¼ W resistors ×2 each (from kit), USB-A→C cable, power bank, M3
standoffs.

## 4. Mechanical

- Outline: rectangular, **≤ 72 × 52 mm**, corner radius 3 mm, 1.6 mm FR4,
  2 layers, ENIG, black soldermask, white silk. Must lie flat on the floor of
  a Pelican 1010 Micro (interior floor ≈ 100 × 62 mm — leave room for the
  power bank beside/under it and for the M8 socket nuts on the short wall).
- USB-C receptacle on a short edge, flush, so a cable can enter with the
  connector body inside the box; keep ≥ 25 mm clear board-edge-to-box-wall
  budget in the README notes for the plug + cable bend.
- 4× M3 plated holes (3.2 mm), 4 mm inset from corners, on GND, with a
  keep-out ring for the screw head.
- ESP32 module at the opposite short edge from USB-C, antenna overhanging
  or over a full-depth cut-out, per §2.2.
- All connectors/sockets/switches/LEDs on the **top** side. Bottom side:
  SMD passives only if needed, no THT protrusions taller than the standoff
  height would foul.
- Silkscreen must include: board name `HITSCAN v2`, every terminal's
  function (`CHEST + S`, `BACK + S`, `EXT RST`), resistor socket values
  (`22R LIMIT`, `100R SENSE`) with a bar marking the two live holes, `BOOT`,
  `RST`, `RESET` (game), LED order arrow `D1 → D8 = HP`, and a `MAY THE
  ODDS` easter egg somewhere unobtrusive.

## 5. Design-rule / self-check list (must all pass before delivery)

1. ERC: 0 errors (warnings only for intentionally-NC module pins).
2. DRC: 0 errors, 0 unconnected. Clearance ≥ 0.2 mm, track ≥ 0.25 mm
   (5V and LED chain ≥ 0.5 mm), via 0.6/0.3, matching JLC 2-layer caps.
3. Every footprint cross-checked against the datasheet of the exact LCSC
   part chosen (pin 1, pitch, courtyard) — especially USB-C, module,
   WS2812B rotation/pinout, MLT-8530, terminal blocks.
4. Antenna keepout honoured on both copper layers and both pours.
5. USB D+/D− routed as a short, roughly length-matched pair; CC resistors
   present.
6. No 5 V net reaches any ESP32 IO. WS2812B data goes through the buffer.
7. BOM: every line has an LCSC number that is in stock at generation
   time; basic/extended flagged; JLC-assemblable THT parts confirmed
   assemblable (else the documented fallback applied).
8. CPL rotations sanity-checked against JLC's known rotation offsets for
   SOT-23, SOIC, USB-C (list any manual fixes in the README so the owner
   can correct them in JLC's placement preview).
9. Board fits the 72 × 52 mm envelope; holes at stated positions.
10. Renders (top 3D-ish + copper layers) committed so the owner can look
    before ordering.

## 6. Deliverables (in `pcb/hitscan-v2/`)

- KiCad project: `hitscan-v2.kicad_pro`, `.kicad_sch`, `.kicad_pcb`,
  plus any local footprint/symbol libs.
- `fab/hitscan-v2-gerbers.zip` — Gerbers + drill, JLC naming.
- `fab/bom.csv` — JLC assembly BOM (`Comment,Designator,Footprint,LCSC Part #`).
- `fab/cpl.csv` — JLC placement (`Designator,Mid X,Mid Y,Rotation,Layer`).
- `renders/top.png`, `renders/bottom.png`, `renders/schematic.pdf`.
- `ORDERING.md` — click-by-click JLCPCB order steps, board options
  (2-layer, 1.6 mm, ENIG, black/white, assembly top side, tooling holes by
  JLC), which parts are basic/extended, expected cost for qty 5 and qty 30,
  and the owner's 4-step "final assembly" (plug USB-C, seat 4 resistors,
  push in 4 pad wires, mount).
- `NOTES.md` — every assumption, substitution, or open question hit during
  layout, plus anything from §5 that needs a human eye.

## 7. Firmware coupling

`platformio.ini` env `vest-v2` builds the game firmware for this board:
`SENSOR_MODE=MODE_PRESSURE`, `SENSOR_PIN=32`, `SENSOR_PIN2=33`,
`BUZZER_PASSIVE=1`, `NUM_LEDS=8`, `HIT_THRESHOLD=2000`, `DEBOUNCE_MS=1000`
(all set explicitly in the env's `build_flags`).
`vest-v2-cal` = same with `CALIBRATION=1` (prints the max of the two channels; unplug one pad to see the other alone).
