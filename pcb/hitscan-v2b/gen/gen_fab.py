#!/usr/bin/env python3
"""Generate the JLCPCB assembly BOM and CPL from design.py + the KiCad pos file."""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design

PRJ = os.path.normpath(os.path.join(HERE, ".."))

# ---- BOM (grouped by LCSC part + footprint) --------------------------------
NAME = {  # comment shown to JLC when multiple values share one part
    "C474952": "KF128-5.08-2P screw terminal",
    "C318884": "TS-1187A-B-A-B tact switch",
    "C2718488": "Female header 1x4 2.54mm (resistor socket)",
    "C319202": "Female header 1x19 2.54mm (dev board socket)",
    "C50982": "Female header 2x20 2.54mm (dev board socket)",
}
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
    refs = sorted(g["refs"], key=lambda r: (r.rstrip("0123456789"),
                                            int("0" + "".join(ch for ch in r if ch.isdigit()))))
    rows.append([comment, ",".join(refs), fp.split(":")[1], lcsc])
with open(os.path.join(PRJ, "fab", "bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    w.writerows(rows)
print(f"bom.csv: {len(rows)} lines")

# ---- CPL -------------------------------------------------------------------
skip = {c["ref"] for c in design.COMPONENTS if not c["lcsc"]}
out = []
with open(os.path.join(PRJ, "fab", "pos_raw.csv")) as f:
    for row in csv.DictReader(f):
        if row["Ref"] in skip:
            continue
        out.append([row["Ref"], f'{float(row["PosX"]):.4f}mm',
                    f'{-float(row["PosY"]):.4f}mm', float(row["Rot"]),
                    "Top" if row["Side"] == "top" else "Bottom"])
with open(os.path.join(PRJ, "fab", "cpl.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Rotation", "Layer"])
    w.writerows(out)
print(f"cpl.csv: {len(out)} placements")
