# Ordering Hitscan v2 from JLCPCB — click by click

Everything you upload is in this folder. You never open KiCad. Total hands-on
time: ~15 minutes on jlcpcb.com, then 4 assembly steps per board when the
package arrives.

## 1. Upload the board

1. Go to <https://jlcpcb.com> and log in (create a free account if needed).
2. On the home page, click **"Add gerber file"** and upload
   `fab/hitscan-v2-gerbers.zip`.
3. Wait for the preview to render. It should show a 72 × 52 mm rounded
   rectangle. Check the detected size says **72 x 52 mm**.

## 2. Board options (left column, top section)

| Option | Set to |
|---|---|
| Base Material | FR-4 |
| Layers | 2 |
| Dimensions | 72 x 52 mm (auto-detected) |
| PCB Qty | **5** (or 30 — see costs below) |
| Product Type | Industrial/Consumer electronics |
| Different Design | 1 |
| Delivery Format | Single PCB |
| PCB Thickness | **1.6 mm** |
| PCB Color | **Black** |
| Silkscreen | White (auto with black) |
| Surface Finish | **ENIG** (this is the spec; HASL(lead-free) works too and saves ~$16 — see NOTES.md) |
| Outer Copper Weight | 1 oz |
| Via Covering | Tented |
| Min via hole size/diameter | 0.3 mm ↑ is fine (board's smallest via drill is 0.3 mm; the ESP32 pad thermal holes are 0.2 mm — if the checker flags them pick "0.2mm+" here, it adds a few dollars) |
| Board Outline Tolerance | ±0.2 mm |
| Confirm Production file | No (or Yes if you want a human check, +$0) |
| Mark on PCB | **Order Number (Specify Position)** — the JLCJLCJLCJLC marker is already handled: if asked, choose "Remove Mark" (+$1.5) or leave it; there is no marker text on this board so JLC will place their order number somewhere — "Specify Position" is not set up, so just pick **Remove Mark** if you don't want a serial printed |
| Electrical Test | Flying Probe (included) |

## 3. PCB Assembly section (toggle ON)

1. Flip **PCB Assembly** on (right under the board options).
2. Settings:
   - **PCBA Type: Economic**
   - **Assembly Side: Top Side**
   - **PCBA Qty: same as PCB qty** (5 or 30)
   - Tooling holes: **Added by JLCPCB** (default)
   - Parts Selection: **By Customer**
   - Confirm Parts Placement: **Yes** (free; lets you check rotations, see §5)
3. Click **Next**, confirm the PCB preview, click **Next** again.
4. **Upload BOM**: `fab/bom.csv`. **Upload CPL (positions)**: `fab/cpl.csv`.
   Click **Process BOM & CPL**.
5. Parts matching page: every line should auto-match by the **LCSC Part #**
   column. Check:
   - All 28 lines matched, none "shortfall". If a part is out of stock, use
     the search button on that line — acceptable substitutes are listed in
     `NOTES.md` §Substitutions.
   - `J6`, `H1–H4` are intentionally absent (not assembled).
   - THT parts (J1, J2, J5 push terminals and the 4 female headers) show as
     "Hand-soldering / Through-hole" — that is expected; JLC solders them.
     If JLC refuses to assemble the KF141V push terminals, see the
     fallback in NOTES.md (KF128 screw terminals, same footprint pitch is NOT
     guaranteed — re-ask for a board revision instead of substituting blind).

## 4. Placement preview — the one screen you must eyeball

On the **component placement preview**, compare against
`renders/top.png` in this folder:

1. **U1 (ESP32 module)**: antenna end must hang over the RIGHT board edge.
2. **D1–D8 (LEDs)**: 8 identical parts in the top row. JLC's WS2812B stock
   orientation is often rotated 180° vs KiCad — if the preview shows pin-1
   dots pointing differently than the render, click the part and rotate it
   so the pin-1 corner matches. (All 8 must match each other.)
3. **J3 (USB-C)**: connector opening faces LEFT, off the board edge.
4. **U2/U3/U4/U5/Q1–Q3/D_ESD1–2 (SOT/SOIC parts)**: pin 1 as in the render;
   JLC sometimes rotates SOT-23 by 180°.
5. **BZ1 (buzzer)**: its two pads sit on the LEFT side of the part body —
   confirm the part outline covers the pads (see NOTES.md, this footprint
   was derived from a community source and should be sanity-checked here).
6. THT terminals J1/J2/J5: wire-entry from the top.

Fix anything with the rotate buttons in the preview — this is normal JLC
workflow and takes a minute.

## 5. Checkout

- Shipping: pick the cheapest tracked option you tolerate; boards are small.
- Payment: card/PayPal.
- Production time: usually 3–5 days + shipping.

## Costs (2026 ballpark, before shipping/tax)

| | Qty 5 | Qty 30 |
|---|---|---|
| PCB (2-layer, ENIG, black) | ~$25 | ~$45 |
| Assembly setup + stencil | ~$15 | ~$15 |
| Extended-part feeder fees (10 lines × $3, once per order) | ~$30 | ~$30 |
| Parts (≈$6.5/board) | ~$33 | ~$195 |
| SMT + THT labor | ~$10 | ~$55 |
| **Total** | **≈ $115 (≈ $23/board)** | **≈ $340 (≈ $11.5/board)** |

Choosing HASL instead of ENIG saves ~$16/order. Shipping to AU/US is
typically $15–30. Prices drift; treat this as ±30%.

## Final assembly per vest (the owner's 4 steps, zero soldering)

1. **Plug USB-C** from the power bank into J3 (left edge).
2. **Seat 4 resistors**: bend a **22 Ω** ¼ W axial resistor's legs to
   7.62 mm and push into holes **1 and 4** (the outer two, joined by the
   silk bar) of each socket marked `22R LIMIT` (XRLIM1, XRLIM2). Same with
   **100 Ω** into each socket marked `100R SENSE` (XRS1, XRS2). The middle
   two holes of every socket are not connected — only the outer pair counts.
3. **Push in 4 pad wires**: chest pad pigtail into J1 (`CHEST`), back pad
   into J2 (`BACK`). Either wire in either hole of its terminal — polarity
   does not matter. (J5 `EXT RST` stays empty unless you add the glove
   button later.)
4. **Mount**: M3 screws/standoffs through the 4 corner holes, component
   side toward the Pelican 1010 lid. Keep the right board edge (antenna)
   a few mm clear of metal.

To flash firmware: connect USB-C to a laptop, `./flash.sh vest-v2`
(auto-reset is on-board; if it ever misbehaves, hold BOOT, tap RST,
release BOOT, then flash).
