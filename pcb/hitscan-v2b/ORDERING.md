# Ordering Hitscan v2b from JLCPCB — click by click

**Rev B (2026-08):** upload `fab/hitscan-v2b-revB-gerbers.zip`, `fab/bom.csv`,
`fab/cpl.csv` and follow **`VERIFY-BEFORE-ORDERING.md`** for the tick-list
of what each preview screen must show (it supersedes §4 below). The rev A
files that JLC cancelled are kept under `fab/revA-as-ordered/` — do not
upload those.

v2b is the dev-board carrier: JLC assembles everything on the board, and your
existing 38-pin ESP32 dev board plugs into two socket strips. You never open
KiCad and you never solder. Total hands-on time: ~15 minutes on jlcpcb.com,
then 5 plug-in steps per board when the package arrives.

## 1. Upload the board

1. Go to <https://jlcpcb.com> and log in (create a free account if needed).
2. On the home page, click **"Add gerber file"** and upload
   `fab/hitscan-v2b-revB-gerbers.zip`.
3. Wait for the preview to render. It should show a 78 × 58 mm rounded
   rectangle. Check the detected size says **78 x 58 mm**.

## 2. Board options (left column, top section)

| Option | Set to |
|---|---|
| Base Material | FR-4 |
| Layers | 2 |
| Dimensions | 78 x 58 mm (auto-detected) |
| PCB Qty | **5** (or 30 — see costs below) |
| Product Type | Industrial/Consumer electronics |
| Different Design | 1 |
| Delivery Format | Single PCB |
| PCB Thickness | **1.6 mm** |
| PCB Color | **Black** |
| Silkscreen | White (auto with black) |
| Surface Finish | **HASL(lead-free)** or ENIG (spec allows either; ENIG adds ~$16) |
| Outer Copper Weight | 1 oz |
| Via Covering | Tented |
| Min via hole size/diameter | 0.3 mm ↑ (board's smallest drill is 0.3 mm vias; no exotic holes on this design) |
| Board Outline Tolerance | ±0.2 mm |
| Confirm Production file | No (or Yes if you want a human check, +$0) |
| Mark on PCB | **Remove Mark** (+~$1.5) if you don't want JLC's order number printed |
| Electrical Test | Flying Probe (included) |

## 3. PCB Assembly section (toggle ON)

1. Flip **PCB Assembly** on (right under the board options).
2. Settings:
   - **PCBA Type: Economic**
   - **Assembly Side: Top Side**
   - **PCBA Qty: same as PCB qty** (5 or 30)
   - Tooling holes: **Added by JLCPCB** (default)
   - Parts Selection: **By Customer**
   - Confirm Parts Placement: **Yes** (free; lets you check rotations, see §4)
3. Click **Next**, confirm the PCB preview, click **Next** again.
4. **Upload BOM**: `fab/bom.csv`. **Upload CPL (positions)**: `fab/cpl.csv`.
   Click **Process BOM & CPL**.
5. Parts matching page: every line should auto-match by the **LCSC Part #**
   column. Check:
   - All **23** lines matched, none "shortfall". If a part is out of stock,
     acceptable substitutes are listed in `NOTES.md` under
     "Parts / BOM notes" (rev A) and the rev B "Stock" table.
   - `H1–H4` (mounting holes) are intentionally absent (not assembled).
   - THT parts (J1/J2/J6 screw terminals, J4/J5 dev-board sockets, and the
     4 resistor sockets XRLIM1/2, XRS1/2) show as
     "Hand-soldering / Through-hole" — that is expected; JLC solders them
     (their pages say "PCB assembly fixture needed"; that fixture is their
     problem, not yours). If JLC refuses THT assembly of any of these,
     STOP and re-ask for a board revision — do not substitute a different
     footprint in the order dialog.

## 4. Placement preview — the one screen you must eyeball

Rev B: use the checklist in `VERIFY-BEFORE-ORDERING.md` §3 (it adds the
silk marks, the four-pad buzzer and the keep-alive parts). The rev A notes
below are kept for reference. On the **component placement preview**,
compare against `renders/top.png` in this folder:

1. **J4/J5 (dev-board sockets)**: two long socket strips, J5 (2×20) toward
   the top edge, J4 (1×19) below it, pin-1 (square pad) ends both at the
   LEFT. They are THT so orientation errors are nearly impossible, but
   check they are not swapped.
2. **D1–D8 (LEDs)**: 8 identical parts along the top edge. JLC's WS2812B
   stock orientation is often rotated 180° vs KiCad — if the preview shows
   pin-1 dots pointing differently than the render, click the part and
   rotate it so the pin-1 corner matches. (All 8 must match each other.)
3. **J1/J2/J6 (screw terminals)**: wire-entry openings must face the
   BOTTOM board edge (toward `HITSCAN v2b`), screws facing up. Rotate
   180° in the preview if the openings face the dev-board sockets.
4. **U5/Q3/D_ESD1/D_ESD2 (SOT parts)**: pin 1 as in the render; JLC
   sometimes rotates SOT-23 by 180°.
5. **BZ1 (buzzer)**: rev B — FOUR pads, two on the left edge (coil, "+"
   at the top-left one) and two on the right edge (mechanical tabs); the
   part image must cover all four (see `renders/bz1-closeup.png`).
6. **Q4 (keep-alive MOSFET, right of J5's end)**: pin 1 at the silk dot,
   same convention as Q3.

Fix anything with the rotate buttons in the preview — this is normal JLC
workflow and takes a minute.

## 5. Checkout

- Shipping: pick the cheapest tracked option you tolerate; boards are small.
- Payment: card/PayPal.
- Production time: usually 3–5 days + shipping.

## Costs (2026 ballpark, before shipping/tax, HASL)

| | Qty 5 | Qty 30 |
|---|---|---|
| PCB (2-layer, 78×58, black) | ~$10 | ~$30 |
| Assembly setup + stencil | ~$15 | ~$15 |
| Extended-part feeder fees (rev B: 10 lines × $3, once per order) | ~$30 | ~$30 |
| Parts (≈$3.4/board) | ~$19 | ~$105 |
| SMT + THT labor | ~$19 | ~$85 |
| **Total** | **≈ $88 (≈ $17.5/board)** | **≈ $240 (≈ $8/board)** |

ENIG instead of HASL adds ~$16/order. Shipping to AU/US is typically
$15–30. Prices drift; treat this as ±30%. (v2b is cheaper than v2a because
the ESP32 module, USB-C, USB-UART and power chain are gone — your dev
board carries them.)

## Final assembly per vest (the owner's 5 steps, zero soldering)

1. **Plug in the dev board**: component side up, its USB connector over the
   `<- USB THIS END` marking (left short edge), antenna over
   `ANTENNA THIS END ->`. The left pin column (5V/GND/…/3V3) goes into the
   single-row socket J4, the right column into the double-row socket J5 —
   **either J5 row works**: a 0.9"-wide board lands in the inner row, a
   1.0"-wide board in the outer row (see the silk legend beside J5).
   **Press the dev board evenly into both sockets, a little at each end in
   turn, until it bottoms out.** Pin 1 of both sockets (square pad, `1`
   mark) is at the USB end.
2. **Seat 4 resistors**: bend a **22 Ω** ¼ W axial resistor's legs to
   7.62 mm and push into holes **1 and 4** (the outer two, joined by the
   silk bar) of each socket marked `22R LIMIT` (XRLIM1, XRLIM2). Same with
   **100 Ω** into each socket marked `100R SENSE` (XRS1, XRS2). The middle
   two holes of every socket are not connected — only the outer pair counts.
3. **Screw in 4 pad wires**: chest pad pigtail into J1 (`CHEST`), back pad
   into J2 (`BACK`) — insert wire into the terminal opening, tighten the
   screw. `+` and `S` are marked; either wire in either position works
   (polarity does not matter for the pads). (J6 `EXT RST` stays empty
   unless you add the glove button later.)
4. **Plug USB** from the power bank into the dev board's own USB port
   (it overhangs the left board edge).
5. **Mount**: M3 screws/standoffs through the 4 corner holes. Keep the
   right board edge (antenna) a few mm clear of metal.

To flash firmware: unplug the dev board, flash it on your desk exactly as
you always have (`./flash.sh vest-v2`, dev board's own USB), plug it back
in. Or flash in place — the dev board's USB port stays reachable.
