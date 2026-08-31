#!/usr/bin/env python3
"""Build hitscan-v2b.kicad_pcb from design.py using the pcbnew API.

Creates the outline, places every footprint, assigns nets, adds the antenna
keepout rule area, GND zones (unfilled at this stage), silkscreen (including
the dev-board outline and socket legends), verifies the J4/J5 socket
geometry against the spec, then saves and exports a Specctra DSN for
freerouting.

Run with the questing python: /opt/q/run python3.13 gen/gen_pcb.py
"""
import itertools
import math
import os, sys

sys.path.insert(0, "/opt/q/usr/lib/python3/dist-packages")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pcbnew
import design

PRJ = os.path.normpath(os.path.join(HERE, ".."))
BOARD_PATH = os.path.join(PRJ, "hitscan-v2b.kicad_pcb")
STOCK_FP = os.environ.get("KICAD9_FOOTPRINT_DIR", "/opt/q/usr/share/kicad/footprints")

W, H, R = design.BOARD_W, design.BOARD_H, design.CORNER_R


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


# --------------------------------------------------------------- board ----
# always start from an empty board (avoids SWIG issues with item removal)
if os.path.exists(BOARD_PATH):
    os.remove(BOARD_PATH)
b = pcbnew.NewBoard(BOARD_PATH)
b.Save(BOARD_PATH)
del b
board = pcbnew.LoadBoard(BOARD_PATH)

# design rules also live in hitscan-v2b.kicad_pro; set them here too so the
# board is correct even when regenerated without the project file present
try:
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = mm(0.25)
    ds.m_MinClearance = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_CopperEdgeClearance = mm(0.3)
except AttributeError:
    pass  # rules already come from the project file

# ---------------------------------------------------------------- nets ----
nets = {}
for name in design.all_nets():
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni

# ------------------------------------------------------------- outline ----
def edge_line(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(x1, y1)); s.SetEnd(pt(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)


def edge_arc(cx, cy, sx, sy, ex, ey):
    """90-degree corner arc from (sx,sy) to (ex,ey) around center (cx,cy)."""
    a1 = math.atan2(sy - cy, sx - cx)
    a2 = math.atan2(ey - cy, ex - cx)
    da = (a2 - a1)
    while da > math.pi: da -= 2 * math.pi
    while da < -math.pi: da += 2 * math.pi
    amid = a1 + da / 2
    mxp = cx + R * math.cos(amid)
    myp = cy + R * math.sin(amid)
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(pt(sx, sy), pt(mxp, myp), pt(ex, ey))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)


edge_line(R, 0, W - R, 0)
edge_line(W, R, W, H - R)
edge_line(W - R, H, R, H)
edge_line(0, H - R, 0, R)
edge_arc(R, R, 0, R, R, 0)
edge_arc(W - R, R, W - R, 0, W, R)
edge_arc(W - R, H - R, W, H - R, W - R, H)
edge_arc(R, H - R, R, H, 0, H - R)

# ---------------------------------------------------------- footprints ----
def load_fp(fpid):
    lib, name = fpid.split(":")
    if lib == "hitscan-v2b":
        path = os.path.join(PRJ, "hitscan-v2b.pretty")
    else:
        path = os.path.join(STOCK_FP, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError(f"footprint not found: {fpid}")
    return fp


for c in design.COMPONENTS:
    fp = load_fp(c["fp"])
    fp.SetReference(c["ref"])
    fp.SetValue(c["value"])
    x, y, rot = c["pcb"]
    fp.SetPosition(pt(x, y))
    fp.SetOrientationDegrees(rot)
    if c["ref"].startswith("H"):
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    unused = set(c["pins"])
    for pad in fp.Pads():
        net = c["pins"].get(pad.GetName())
        unused.discard(pad.GetName())
        if net and net != "NC":
            pad.SetNet(nets[net])
    if unused:
        raise SystemExit(f"{c['ref']}: pins entries match no pad on {c['fp']}: {sorted(unused)}")
    board.Add(fp)


# --- ref-designator tidy-up: move refs off the owner-facing labels, hide
# the LED-cap refs that would clip the board edge (assembly uses the CPL) ---
REF_TWEAKS = {  # ref -> (x, y, size)
    "J1": (13.04, 52.5, 0.7), "J2": (29.54, 52.5, 0.7), "J6": (60.54, 52.5, 0.7),
    "SW1": (44.0, 52.6, 0.6), "BZ1": (72.0, 33.3, 0.7),
    "XRLIM1": (8.2, 44.75, 0.45), "XRS1": (19.7, 44.75, 0.45),
    "XRLIM2": (31.2, 44.75, 0.45), "XRS2": (42.7, 44.75, 0.45),
    "D9": (48.5, 49.5, 0.45), "R8": (54.2, 49.5, 0.45),
    # rev B parts
    "R15": (63.3, 44.6, 0.5), "R16": (68.9, 16.7, 0.5), "Q4": (75.0, 22.1, 0.5),
    "R17": (73.3, 11.3, 0.5), "R18": (73.6, 13.7, 0.5),
}
HIDE_REFS = {c["ref"] for c in design.COMPONENTS
             if c.get("led_cap") and "0603" in c["fp"]}
for fp in board.GetFootprints():
    r = fp.GetReference()
    if r in REF_TWEAKS:
        x, y, size = REF_TWEAKS[r]
        txt = fp.Reference()
        txt.SetPosition(pt(x, y))
        txt.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        txt.SetTextThickness(mm(max(0.1, size * 0.16)))
        txt.SetTextAngleDegrees(0)
        txt.SetKeepUpright(True)
    elif r in HIDE_REFS:
        fp.Reference().SetVisible(False)


def pad_pos(ref, name):
    pad = board.FindFootprintByReference(ref).FindPadByNumber(name)
    if pad is None:
        raise KeyError(f"{ref}.{name}")
    p = pad.GetPosition()
    return (round(pcbnew.ToMM(p.x), 3), round(pcbnew.ToMM(p.y), 3))


# ------------------------------------------ socket geometry verification ----
j4_1, j4_19 = pad_pos("J4", "1"), pad_pos("J4", "19")
j5_1, j5_2 = pad_pos("J5", "1"), pad_pos("J5", "2")
j5_39, j5_40 = pad_pos("J5", "39"), pad_pos("J5", "40")
print("J4.1", j4_1, "J4.19", j4_19)
print("J5.1", j5_1, "J5.2", j5_2, "J5.39", j5_39, "J5.40", j5_40)
assert j4_1 == (design.SOCK_X1, design.J4_Y), "J4 pin 1 placement"
assert j4_19 == (round(design.SOCK_X1 + 18 * design.SOCK_PITCH, 3), design.J4_Y), "J4 direction"
assert j5_1[0] == j4_1[0], "pin-1 ends aligned (same x)"
assert j5_39[0] == round(design.J5_LAST_PIN_X, 3), "J5 position 20 at antenna end"
inner = round(j4_1[1] - max(j5_1[1], j5_2[1]), 3)
outer = round(j4_1[1] - min(j5_1[1], j5_2[1]), 3)
print(f"J4<->J5 measured: inner {inner} mm (want 22.86), outer {outer} mm (want 25.40)")
assert inner == 22.86 and outer == 25.40, "socket column spacing"
assert j5_1[1] == j5_39[1] and j5_2[1] == j5_40[1], "J5 rows straight"

# --------------------------------------------------- antenna keepout ----
kx1, ky1, kx2, ky2 = design.ANT_KEEPOUT
z = pcbnew.ZONE(board)
z.SetIsRuleArea(True)
z.SetDoNotAllowTracks(True)
z.SetDoNotAllowVias(True)
try:
    z.SetDoNotAllowZoneFills(True)
except AttributeError:
    z.SetDoNotAllowCopperPour(True)
try:
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
except AttributeError:
    pass
ls = pcbnew.LSET()
ls.AddLayer(pcbnew.F_Cu)
ls.AddLayer(pcbnew.B_Cu)
z.SetLayerSet(ls)
ol = z.Outline()
ol.NewOutline()
for xx, yy in [(kx1, ky1), (kx2, ky1), (kx2, ky2), (kx1, ky2)]:
    ol.Append(mm(xx), mm(yy))
z.SetZoneName("antenna_keepout")
board.Add(z)

# ------------------------------------------------------------ GND zones ----
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(nets[design.GND])
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetThermalReliefGap(mm(0.4))
    z.SetThermalReliefSpokeWidth(mm(0.5))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    try:
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_AREA)
        z.SetMinIslandArea(int(10e12))  # 10 mm^2 in nm^2
    except AttributeError:
        pass
    ol = z.Outline()
    ol.NewOutline()
    for xx, yy in [(-1, -1), (W + 1, -1), (W + 1, H + 1), (-1, H + 1)]:
        ol.Append(mm(xx), mm(yy))
    z.SetAssignedPriority(0)
    board.Add(z)

# ------------------------------------------------------------ silkscreen ----
def silk(text, x, y, size=0.8, layer=pcbnew.F_SilkS, rot=0, thick=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(thick if thick else max(0.12, size * 0.16)))
    t.SetPosition(pt(x, y))
    t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def silk_line(x1, y1, x2, y2, w=0.15, layer=pcbnew.F_SilkS):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(x1, y1)); s.SetEnd(pt(x2, y2))
    s.SetLayer(layer); s.SetWidth(mm(w))
    board.Add(s)


silk("HITSCAN v2b  rev B  2026-08", 39, 56.2, 1.0)

# dev-board printed outline + orientation labels (visible when unpopulated)
silk_line(4, 11.3, 58.5, 11.3, 0.2)
silk_line(58.5, 11.3, 58.5, 39.3, 0.2)
silk_line(58.5, 39.3, 4, 39.3, 0.2)
silk_line(4, 39.3, 4, 11.3, 0.2)
silk("<- USB THIS END", 14.8, 26.5, 0.8)
silk("ANTENNA THIS END ->", 46.5, 26.5, 0.8)
silk("NO PIN", design.J5_LAST_PIN_X, 19.3, 0.5, rot=90)
silk("1", 5.3, design.J4_Y, 0.7)
silk("1", 5.3, design.J5_OUTER_Y, 0.7)

# J5 row legend, each line vertically aligned with the row it names,
# placed beyond the dev-board outline so it stays visible when populated
silk('OUTER ROW = 1.0" BOARD', 67, design.J5_OUTER_Y, 0.6)
silk('INNER ROW = 0.9" BOARD', 67, design.J5_INNER_Y, 0.6)

# LED row
silk("HP: D1 -> D8", 61, 8.9, 0.7)
silk("D1", 67, 8.9, 0.5)
silk("D8", 11, 8.9, 0.5)

# terminals
silk("CHEST", 13.04, 45.45, 0.65)
silk("+", 10.5, 45.9, 0.6)
silk("S", 15.58, 45.9, 0.6)
silk("BACK", 29.54, 45.45, 0.65)
silk("+", 27.0, 45.9, 0.6)
silk("S", 32.08, 45.9, 0.6)
silk("EXT RST", 60.54, 45.4, 0.7)
silk("RESET (GAME)", 44, 46.4, 0.7)
silk("PWR", 51.5, 46.3, 0.5)

# resistor socket labels + live-hole bars (holes 1 & 4)
for cx, lbl in [(10.0, "22R LIMIT"), (21.51, "100R SENSE"),
                (33.01, "22R LIMIT"), (44.51, "100R SENSE")]:
    silk(lbl, cx, 40.45, 0.65)
    silk_line(cx - 3.81, 41.35, cx + 3.81, 41.35, 0.2)
    silk_line(cx - 3.81, 41.35, cx - 3.81, 41.85, 0.2)
    silk_line(cx + 3.81, 41.35, cx + 3.81, 41.85, 0.2)

# ---- rev B polarity / orientation marks (>= 1.0 mm text, 0.15+ mm stroke) ----
def silk_poly(points, layer=pcbnew.F_SilkS):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
    pts = pcbnew.VECTOR_VECTOR2I()
    for xx, yy in points:
        pts.append(pt(xx, yy))
    s.SetPolyPoints(pts)
    s.SetLayer(layer); s.SetWidth(mm(0.1)); s.SetFilled(True)
    board.Add(s)


def silk_dot(x, y, r=0.2, layer=pcbnew.F_SilkS):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(pt(x, y)); s.SetEnd(pt(x + r, y))
    s.SetLayer(layer); s.SetWidth(mm(0.1)); s.SetFilled(True)
    board.Add(s)


# WS2812B D1-D8: a 1.0 mm "1" straight above pad 1 (VDD, top-left corner),
# between the LED body and its decoupling cap.
for c in design.COMPONENTS:
    if c["value"] == "WS2812B":
        x1, y1 = pad_pos(c["ref"], "1")
        silk("1", x1, 1.5, 1.0, thick=0.18)

# D_FLY1: bold cathode bar just beyond pad 1 (K = BZ_HI side; the diode's
# stock silk bar is 0.12 mm and easy to miss in JLC's preview).
kx, ky = pad_pos("D_FLY1", "1")
silk_line(kx - 0.9, ky + 1.15, kx + 0.9, ky + 1.15, 0.3)

# D9: bold cathode bar over pad 1 (K, net D9K) — the LED sits between SW1
# and R8, so the mark goes above the cathode end rather than beside it
kx, ky = pad_pos("D9", "1")
silk_line(kx - 0.45, ky - 1.1, kx + 0.45, ky - 1.1, 0.25)

# Q3 / Q4: pin-1 dot beside pad 1 (base / gate)
for ref in ("Q3", "Q4"):
    px, py = pad_pos(ref, "1")
    silk_dot(px + 1.05, py - 0.75)

# keep-alive group label (inside the antenna keepout strip: silk only)
silk("KEEP-ALIVE", 67.5, 22.0, 1.0, thick=0.16)

# back silk
silk("HITSCAN v2b  rev B  2026-08", 39, 25, 1.5, layer=pcbnew.B_SilkS)
silk("MAY THE ODDS BE EVER IN YOUR FAVOR", 39, 30, 1.0, layer=pcbnew.B_SilkS)

pcbnew.SaveBoard(BOARD_PATH, board)
print("saved", BOARD_PATH)
print("footprints:", len(board.GetFootprints()), "nets:", board.GetNetCount())

# report key pad positions for orientation sanity
for ref, pads in [("J4", ["1", "2", "19"]), ("J5", ["19", "20", "23", "24"]),
                  ("D1", ["4", "2"]), ("U5", ["2", "4"]), ("D8", ["4", "2"]),
                  ("J1", ["1", "2"]), ("BZ1", ["1", "2"])]:
    for pname in pads:
        p = pad_pos(ref, pname)
        print(f"{ref}.{pname} at {p}")

# courtyard overlap quick check (front courtyards, bbox-of-polygon based)
courts = []
for fp in board.GetFootprints():
    poly = fp.GetCourtyard(pcbnew.F_CrtYd)
    if poly.OutlineCount() == 0:
        continue
    bb = poly.BBox()
    courts.append((fp.GetReference(),
                   pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                   pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
bad = 0
for (r1, l1, t1, rr1, b1), (r2, l2, t2, rr2, b2) in itertools.combinations(courts, 2):
    if l1 < rr2 and l2 < rr1 and t1 < b2 and t2 < b1:
        print(f"  courtyard bbox overlap: {r1} vs {r2}")
        bad += 1
print("courtyard bbox overlaps:", bad)
if bad:
    raise SystemExit("courtyard overlaps — fix placement before routing")

# dev-board zone rules (spec §3): nothing tall inside, owner parts outside
zx1, zy1, zx2, zy2 = design.DEV_ZONE
TALL = {c["ref"] for c in design.COMPONENTS if c.get("tall")}
for ref, l, t, rr, bt in courts:
    if ref in ("J4", "J5") or ref.startswith("H"):
        continue
    inside = l < zx2 and rr > zx1 and t < zy2 and bt > zy1
    if inside and ref in TALL:
        raise SystemExit(f"ZONE VIOLATION: tall/owner part {ref} intersects dev-board zone")

dsn = os.path.join(PRJ, "hitscan-v2b.dsn")
try:
    ok = pcbnew.ExportSpecctraDSN(board, dsn)
except TypeError:
    ok = pcbnew.ExportSpecctraDSN(dsn)
print("DSN export:", ok, dsn)
