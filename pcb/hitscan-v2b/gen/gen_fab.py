#!/usr/bin/env python3
"""Generate the JLCPCB assembly BOM and CPL from design.py + the finished
hitscan-v2b.kicad_pcb (rev B: reads the board directly with pcbnew, no
intermediate KiCad position file).

CPL conventions baked in from the rev A JLC round-trip (NOTES.md "Post-build
corrections" / "Rev B"):
  * through-hole parts are reported at the centroid of their pads — KiCad
    anchors PinSocket/TerminalBlock footprints at pin 1, JLCPCB places by
    part centre;
  * WS2812B (D1-D8) carry a +180 deg rotation correction (JLC's reel
    orientation vs KiCad's footprint zero, confirmed in JLC's preview);
  * SOT-23 / SOT-23-5 / SOD-123 keep KiCad's rotation (accepted as-is in the
    rev A placement preview; Q4 follows Q3's convention).

Run with the questing python: /opt/q/run python3.13 gen/gen_fab.py
"""
import csv, os, re, sys

sys.path.insert(0, "/opt/q/usr/lib/python3/dist-packages")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew
import design

PRJ = os.path.normpath(os.path.join(HERE, ".."))
BOARD_PATH = os.path.join(PRJ, "hitscan-v2b.kicad_pcb")

# ---- BOM (grouped by LCSC part + footprint) --------------------------------
NAME = {  # comment shown to JLC when multiple values share one part
    "C474952": "KF128-5.08-2P screw terminal",
    "C318884": "TS-1187A-B-A-B tact switch",
    "C2718488": "Female header 1x4 2.54mm (resistor socket)",
    "C319202": "Female header 1x19 2.54mm (dev board socket)",
    "C2977589": "Female header 2x20 2.54mm straight (dev board socket)",
    "C12624": "LED green 0603 (power indicator)",
    "C175430": "47R 2512 2W (keep-alive load)",
}
ROT_FIX = {  # footprint name -> degrees to add for JLC's placement convention
    "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm": 180,
}


def natkey(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", ref)]


groups = {}
for c in design.COMPONENTS:
    if not c["lcsc"]:   # mounting holes etc. — nothing to order or place
        continue
    key = (c["lcsc"], c["fp"])
    groups.setdefault(key, {"vals": [], "refs": []})
    groups[key]["vals"].append(c["value"])
    groups[key]["refs"].append(c["ref"])
rows = []
for (lcsc, fp), g in sorted(groups.items(), key=lambda kv: kv[1]["refs"][0]):
    comment = NAME.get(lcsc) or g["vals"][0]
    refs = sorted(g["refs"], key=natkey)
    rows.append([comment, ",".join(refs), fp.split(":")[1], lcsc])
with open(os.path.join(PRJ, "fab", "bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    w.writerows(rows)
print(f"bom.csv: {len(rows)} lines")

# ---- CPL -------------------------------------------------------------------
board = pcbnew.LoadBoard(BOARD_PATH)
skip = {c["ref"] for c in design.COMPONENTS if not c["lcsc"]}
out = []
for fp in sorted(board.GetFootprints(), key=lambda f: natkey(f.GetReference())):
    ref = fp.GetReference()
    if ref in skip:
        continue
    pads = list(fp.Pads())
    tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in pads)
    if tht:   # JLC places THT parts by the centre of the pin field
        xs = [pcbnew.ToMM(p.GetPosition().x) for p in pads]
        ys = [pcbnew.ToMM(p.GetPosition().y) for p in pads]
        x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    else:
        x, y = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
    rot = fp.GetOrientationDegrees() + ROT_FIX.get(fp.GetFPIDAsString().split(":")[-1], 0)
    rot = rot % 360
    if rot > 180:
        rot -= 360
    side = "Bottom" if fp.IsFlipped() else "Top"
    out.append([ref, f"{x:.4f}mm", f"{y:.4f}mm", float(round(rot, 1)), side])
with open(os.path.join(PRJ, "fab", "cpl.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Rotation", "Layer"])
    w.writerows(out)
print(f"cpl.csv: {len(out)} placements")
