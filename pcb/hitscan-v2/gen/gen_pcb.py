#!/usr/bin/env python3
"""Build hitscan-v2.kicad_pcb from design.py using the pcbnew API.

Creates the outline, places every footprint, assigns nets, adds the antenna
keepout, GND zones (unfilled at this stage), mounting holes and silkscreen,
then saves and exports a Specctra DSN for freerouting.

Run with the questing python: /opt/q/run python3.13 gen/gen_pcb.py
"""
import os, sys

sys.path.insert(0, "/opt/q/usr/lib/python3/dist-packages")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pcbnew
import design

PRJ = os.path.normpath(os.path.join(HERE, ".."))
BOARD_PATH = os.path.join(PRJ, "hitscan-v2.kicad_pcb")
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

# design rules come from hitscan-v2.kicad_pro (loaded alongside the board)
try:
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = mm(0.25)
    ds.m_MinClearance = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.2)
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
    import math
    a1 = math.atan2(sy - cy, sx - cx)
    a2 = math.atan2(ey - cy, ex - cx)
    # midpoint angle along the short way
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
    if lib == "hitscan-v2":
        path = os.path.join(PRJ, "hitscan-v2.pretty")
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
    if c.get("dnp"):
        fp.SetAttributes(fp.GetAttributes()
                         | pcbnew.FP_EXCLUDE_FROM_POS_FILES
                         | pcbnew.FP_EXCLUDE_FROM_BOM)
        try:
            fp.SetDNP(True)
        except AttributeError:
            pass
    if c["ref"].startswith("H"):
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    for pad in fp.Pads():
        net = c["pins"].get(pad.GetName())
        if net and net != "NC":
            pad.SetNet(nets[net])
    board.Add(fp)

# antenna keepout: provided by the module footprint's built-in keepout zone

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


silk("HITSCAN v2", 37.8, 44.1, 0.9)
silk("CHEST", 29.5, 43.5, 0.8)
silk("+", 28.2, 44.4, 0.7)
silk("S", 30.8, 44.4, 0.7)
silk("BACK", 45.5, 43.5, 0.8)
silk("+", 44.2, 44.4, 0.7)
silk("S", 46.8, 44.4, 0.7)
silk("EXT RST", 60.5, 43.9, 0.7)
silk("RESET (GAME)", 58.5, 36.4, 0.8)
silk("RST", 12.5, 7.3, 0.7)
silk("BOOT", 22, 7.3, 0.7)
silk("HP: D1 -> D8", 33, 18.6, 0.8)
silk("D1", 61, 13.9, 0.6)
silk("D8", 5, 13.9, 0.6)
# resistor socket labels + live-hole bars (holes 1 & 4)
for (sx, sy, lbl, ly) in [(22, 38.4, "22R LIMIT", 36.0), (40, 38.4, "22R LIMIT", 36.0)]:
    silk(lbl, sx, ly, 0.7)
    silk_line(sx - 3.81, ly + 0.7, sx + 3.81, ly + 0.7, 0.2)
    silk_line(sx - 3.81, ly + 0.7, sx - 3.81, ly + 1.2, 0.2)
    silk_line(sx + 3.81, ly + 0.7, sx + 3.81, ly + 1.2, 0.2)
for (sx, sy, lbl, lx, ly) in [(22, 42.0, "100R SENSE", 30, 43.3), (40, 42.0, "100R SENSE", 48, 43.3)]:
    silk(lbl, lx, ly, 0.7)
    silk_line(sx - 3.81, sy + 2.0, sx + 3.81, sy + 2.0, 0.2)
    silk_line(sx - 3.81, sy + 2.0, sx - 3.81, sy + 1.6, 0.2)
    silk_line(sx + 3.81, sy + 2.0, sx + 3.81, sy + 1.6, 0.2)
# J6 debug pad labels
for i, lbl in enumerate(["3V3", "GND", "TX", "RX", "EN", "IO0"]):
    silk(lbl, 16 - 6.35 + i * 2.54, 47.2, 0.45)
silk("USB 5V", 4.7, 20.3, 0.6)
# back silk
silk("HITSCAN v2  rev2.0  2026", 36, 22, 1.5, layer=pcbnew.B_SilkS)
silk("MAY THE ODDS BE EVER IN YOUR FAVOR", 36, 27, 1.0, layer=pcbnew.B_SilkS)

pcbnew.SaveBoard(BOARD_PATH, board)
print("saved", BOARD_PATH)
print("footprints:", len(board.GetFootprints()), "nets:", board.GetNetCount())

# report key pad positions for orientation sanity
for ref, pads in [("J3", ["A6", "A1"]), ("U1", ["1", "2", "39"]), ("D1", ["4", "2"]),
                  ("U5", ["2", "4"]), ("D8", ["4", "2"])]:
    fp = board.FindFootprintByReference(ref)
    for pname in pads:
        for pad in fp.Pads():
            if pad.GetName() == pname:
                p = pad.GetPosition()
                print(f"{ref}.{pname} at ({pcbnew.ToMM(p.x):.2f},{pcbnew.ToMM(p.y):.2f})")
                break

# footprint bounding boxes vs board edge / overlap quick check
print("--- courtyard/bbox overlaps (bbox-based, informational) ---")
fps = list(board.GetFootprints())
boxes = []
for fp in fps:
    bb = fp.GetBoundingBox(False)
    boxes.append((fp.GetReference(),
                  pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                  pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
for i in range(len(boxes)):
    for j in range(i + 1, len(boxes)):
        r1, l1, t1, rt1, b1 = boxes[i]
        r2, l2, t2, rt2, b2 = boxes[j]
        if l1 < rt2 and l2 < rt1 and t1 < b2 and t2 < b1:
            pass  # bbox overlap is common (silk refs); courtyard DRC decides

dsn = os.path.join(PRJ, "hitscan-v2.dsn")
ok = None
try:
    ok = pcbnew.ExportSpecctraDSN(board, dsn)
except TypeError:
    ok = pcbnew.ExportSpecctraDSN(dsn)
print("DSN export:", ok, dsn)
