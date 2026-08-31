# Verify before ordering — the jlcpcb.com click-path for Hitscan v2b rev B

This is the exact sequence used on rev A (order SMT026073160442, later
cancelled at JLC's engineering review because the old buzzer footprint had
two pads instead of four). Rev B's files: `fab/hitscan-v2b-revB-gerbers.zip`,
`fab/bom.csv`, `fab/cpl.csv`. Keep `renders/top.png` and
`renders/bz1-closeup.png` open in another tab — they are what the previews
must match. Options (black 1.6 mm FR-4, HASL lead-free, Economic assembly,
top side) are in `ORDERING.md` §2–3.

## 1. Gerber upload → preview

- [ ] Home page → **Add gerber file** → `fab/hitscan-v2b-revB-gerbers.zip`.
- [ ] Preview renders a **78 × 58 mm rounded rectangle** (detected size
      "78 x 58 mm") with **4 mounting holes** in the corners, a long
      double-row + single-row socket field, 8 square LED pads along the top
      edge, three screw-terminal footprints along the bottom, the buzzer
      square at the right edge. Bottom view: mostly copper pour with the
      board name.
- [ ] Nothing else on this page needs changing; "Confirm Production file"
      may stay No (rev A) or Yes (a free human look — harmless).

## 2. PCB Assembly → BOM / CPL

- [ ] Toggle **PCB Assembly** on: Economic · Top Side · PCBA qty = PCB qty ·
      Tooling holes "Added by JLCPCB" · Parts selection "By Customer" ·
      **Confirm Parts Placement = Yes**. Next → Next.
- [ ] Upload BOM `fab/bom.csv`, CPL `fab/cpl.csv` → **Process BOM & CPL**.
- [ ] Parts-matching page: **23 rows, every row green** (matched by the
      "LCSC Part #" column — do not let it auto-substitute). Rev A's two
      swaps are already in the file: J5 = **C2977589** (2×20 female,
      ZHOURI) and D9 = **C12624** (0603 green LED, KENTO). BZ1 = C94599.
- [ ] Generic-header rows (J4, J5, XRLIM1/2 + XRS1/2) may show the
      "This part has multiple types of parts, please confirm…" boilerplate
      — benign, it is the same part number; confirm and move on.
- [ ] THT rows (J1/J2/J6, J4, J5, XR*) show as through-hole / hand-solder
      with "fixture needed" wording — expected; JLC solders them.
- [ ] H1–H4 (mounting holes) are absent from the BOM on purpose.
- [ ] If any row is "shortfall"/out of stock: alternates are in
      `NOTES.md` (rev A "Parts / BOM notes" and rev B "Stock" table). Do
      not accept a different package.

## 3. Component placement preview — the screen that matters

Compare with `renders/top.png`. Silk marks were added in rev B so every
polarised part can be checked in one glance.

- [ ] **Every through-hole part is centred on its holes** (J1/J2/J6 on
      their two big holes, J4 on the 19-hole row, J5 on the 2×20 field, each
      XR socket on its 4 holes). Rev A's CPL had to be hand-fixed for this;
      rev B's `gen_fab.py` writes pad-centre positions, so it should simply
      be right. If a THT part sits half a body off its holes, stop — that
      is a file problem, not something to fix by dragging.
- [ ] **D1–D8 (WS2812B)**: all 8 identical; JLC's part image pin-1 corner
      must sit at the **top-left** of each footprint, where the silk "1"
      is printed above the pad. The CPL already carries the +180° that rev
      A's preview needed, so expect them to be right; if all 8 are wrong,
      rotate all 8 by 180°.
- [ ] **BZ1**: the buzzer image covers **FOUR pads** (two on the left edge,
      two on the right edge); its "+" / pin-1 side must be at the
      **top-left pad**, where the silk "+" is (see `bz1-closeup.png`). All
      four pads are meant to be soldered; the right-hand pair are the
      mechanical tabs.
- [ ] **SOT-23 parts (Q3, Q4, D_ESD1, D_ESD2) and SOT-23-5 (U5)**: pin 1
      of the part image must be at the silk dot (Q3, Q4) / at the same
      corner as in `top.png` (D_ESD1/2, U5). JLC sometimes rotates SOT-23
      by 180° vs KiCad — if Q3 is flipped, Q4 will be too: rotate all the
      flipped ones by 180° in the preview.
- [ ] **D_FLY1** (SOD-123 diode below R13): cathode band of the part image
      toward the silk bar (the bar is on the pad-1 / R13 side).
- [ ] **D9** (0603 LED next to R8): cathode (green/marked end) at the pad
      under the silk bar (left pad, toward SW1).
- [ ] **J1/J2/J6 screw terminals**: wire entries face the **bottom board
      edge** (toward the `HITSCAN v2b rev B` text), screws up. Rotate 180°
      if the openings face the sockets.
- [ ] **Keep-alive group** (right of J5's end): R16 is the big 2512
      resistor, Q4 the SOT-23 with the dot, R17/R18 the two 0603s above it.
      Non-polarised except Q4.
- [ ] Tick **Confirm Parts Placement** (it is what makes JLC send you the
      placement image before soldering) and proceed.

## 4. DFM / engineering messages

- [ ] The DFM tool flags **"via too close to pad"** on the ten LED-row
      capacitor GND pads: that is the deliberate via-in-pad (0.3 mm drill)
      on those pads — advisory only, accept.
- [ ] Any message about the buzzer pad count would mean the wrong BZ1
      footprint — it cannot happen with rev B files, but if it does, stop.

## 5. Order remark (paste into "Remark" / the engineer's note box)

> Polarised parts, please place per silkscreen: D1–D8 WS2812B pin 1 at the
> printed "1" (top-left pad); BZ1 buzzer "+" terminal at the top-left pad
> (all four pads soldered, right pair are mechanical); D_FLY1 and D9
> cathode at the silk bar; Q3 and Q4 pin 1 at the silk dot. THT sockets
> and screw terminals are positioned at part centre in the CPL. Via-in-pad
> on the LED capacitor GND pads is intentional.

## 6. After payment

JLC emails the placement image within a day or two because "Confirm Parts
Placement" is on — check the same six items as §3 on that image and reply
"confirmed" (or ask for the rotation fix). Then: `HANDOFF.md` for what to do
when the boards arrive.
