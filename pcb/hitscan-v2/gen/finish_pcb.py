#!/usr/bin/env python3
"""Import the freerouting .ses, then stitch stranded GND pads/islands to the
back-side GND plane with collision-checked vias, fill zones and save."""
import json, math, os, subprocess, sys

sys.path.insert(0, "/opt/q/usr/lib/python3/dist-packages")
HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.normpath(os.path.join(HERE, ".."))
BOARD_PATH = os.path.join(PRJ, "hitscan-v2.kicad_pcb")
SES = os.path.join(PRJ, "hitscan-v2.ses")

import pcbnew


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


board = pcbnew.LoadBoard(BOARD_PATH)
try:
    ok = pcbnew.ImportSpecctraSES(board, SES)
except TypeError:
    ok = pcbnew.ImportSpecctraSES(SES)
print("SES import:", ok, "tracks:", len(board.GetTracks()))

GNDNET = board.GetNetsByName()["GND"]
VIA_R = 0.3          # via radius mm
CLR = 0.25           # clearance margin
HOLE_MIN = 0.5       # hole-to-hole


def seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def collect_obstacles():
    obs = []   # (kind, netcode, layerset, geometry...)
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            obs.append(("via", t.GetNetCode(),
                        pcbnew.ToMM(p.x), pcbnew.ToMM(p.y),
                        pcbnew.ToMM(t.GetWidth()) / 2,
                        pcbnew.ToMM(t.GetDrillValue()) / 2))
        else:
            s, e = t.GetStart(), t.GetEnd()
            obs.append(("trk", t.GetNetCode(), t.GetLayer(),
                        pcbnew.ToMM(s.x), pcbnew.ToMM(s.y),
                        pcbnew.ToMM(e.x), pcbnew.ToMM(e.y),
                        pcbnew.ToMM(t.GetWidth()) / 2))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            p = pad.GetPosition()
            bb = pad.GetBoundingBox()
            r = max(pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())) / 2
            th = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            drill = pcbnew.ToMM(pad.GetDrillSizeX()) / 2 if th else 0
            obs.append(("pad", pad.GetNetCode(),
                        pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), r, th, drill))
    return obs


def via_ok(x, y, obs):
    if not (1.2 < x < 70.8 and 1.2 < y < 50.8):
        return False
    if x > 66.0 and 8.0 < y < 42.0:   # antenna keepout region
        return False
    for o in obs:
        if o[0] == "via":
            _, net, ox, oy, r, dr = o
            d = math.hypot(x - ox, y - oy)
            if d < VIA_R + r + (0 if net == GNDNET.GetNetCode() else CLR):
                return False
            if d < HOLE_MIN + 0.3 + dr:
                return False
        elif o[0] == "trk":
            _, net, layer, x1, y1, x2, y2, r = o
            if net == GNDNET.GetNetCode():
                continue
            if seg_dist(x, y, x1, y1, x2, y2) < VIA_R + r + CLR:
                return False
        else:
            _, net, ox, oy, r, th, dr = o
            d = math.hypot(x - ox, y - oy)
            if net != GNDNET.GetNetCode() and d < VIA_R + r + CLR:
                return False
            if th and d < HOLE_MIN + 0.3 + dr:
                return False
    return True


def add_via(x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetWidth(mm(0.6))
    v.SetDrill(mm(0.3))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(GNDNET)
    board.Add(v)


def add_track(x1, y1, x2, y2, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pt(x1, y1)); t.SetEnd(pt(x2, y2))
    t.SetWidth(mm(0.3)); t.SetLayer(layer)
    t.SetNet(GNDNET)
    board.Add(t)


def stitch_pad(px, py, obs):
    """Find a via spot near (px,py) with a clear straight track to it."""
    best = None
    for radius in [x * 0.25 for x in range(3, 24)]:
        for k in range(16):
            a = k * math.pi / 8
            x = round(px + radius * math.cos(a), 3)
            y = round(py + radius * math.sin(a), 3)
            if not via_ok(x, y, obs):
                continue
            # straight GND track from pad to via must clear other nets
            clear = True
            for o in obs:
                if o[0] == "trk":
                    _, net, layer, x1, y1, x2, y2, r = o
                    if net == GNDNET.GetNetCode() or layer != pcbnew.F_Cu:
                        continue
                    if _segseg(px, py, x, y, x1, y1, x2, y2) < 0.15 + r + CLR:
                        clear = False; break
                elif o[0] == "pad":
                    _, net, ox, oy, rr, th, dr = o
                    if net == GNDNET.GetNetCode():
                        continue
                    if seg_dist(ox, oy, px, py, x, y) < 0.15 + rr + CLR:
                        clear = False; break
                elif o[0] == "via":
                    _, net, ox, oy, rr, dr = o
                    if net == GNDNET.GetNetCode():
                        continue
                    if seg_dist(ox, oy, px, py, x, y) < 0.15 + rr + CLR:
                        clear = False; break
            if clear:
                return (x, y)
    return None


def _segseg(ax, ay, bx, by, cx, cy, dx, dy):
    # min distance between segments AB and CD
    def ccw(px, py, qx, qy, rx, ry):
        return (qx - px) * (ry - py) - (qy - py) * (rx - px)
    d1 = ccw(cx, cy, dx, dy, ax, ay)
    d2 = ccw(cx, cy, dx, dy, bx, by)
    d3 = ccw(ax, ay, bx, by, cx, cy)
    d4 = ccw(ax, ay, bx, by, dx, dy)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(seg_dist(ax, ay, cx, cy, dx, dy), seg_dist(bx, by, cx, cy, dx, dy),
               seg_dist(cx, cy, ax, ay, bx, by), seg_dist(dx, dy, ax, ay, bx, by))


def drc_unconnected():
    out = "/tmp/hitscan_drc.json"
    subprocess.run(["/opt/q/run", "kicad-cli", "pcb", "drc", "--format", "json",
                    "--severity-error", "-o", out, BOARD_PATH],
                   capture_output=True)
    d = json.load(open(out))
    return d


# --- manual finish: connections freerouting left incomplete (frozen .ses) ---
def fix_track(net, x1, y1, x2, y2, width=0.3, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pt(x1, y1)); t.SetEnd(pt(x2, y2))
    t.SetWidth(mm(width)); t.SetLayer(layer)
    t.SetNet(board.GetNetsByName()[net])
    board.Add(t)


def fix_via(net, x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(board.GetNetsByName()[net])
    board.Add(v)


# +5V: U5 pin 5 to C8 pin 1 (level shifter supply), west approach
fix_track("+5V", 55.14, 5.05, 55.14, 4.1, 0.5)
fix_track("+5V", 55.14, 4.1, 49.4, 4.1, 0.5)
fix_track("+5V", 49.4, 4.1, 49.4, 6.78, 0.5)
fix_track("+5V", 49.4, 6.78, 50.1, 6.78, 0.5)
# +5V: F1 pin 2 across to the C21 bulk cap via the back layer
fix_track("+5V", 12.0, 33.0, 13.6, 33.0, 0.5)
fix_via("+5V", 13.6, 33.0)
fix_track("+5V", 13.6, 33.0, 13.6, 31.4, 0.5, layer=pcbnew.B_Cu)
fix_track("+5V", 13.6, 31.4, 4.0, 31.4, 0.5, layer=pcbnew.B_Cu)
fix_track("+5V", 4.0, 31.4, 4.0, 17.0, 0.5, layer=pcbnew.B_Cu)
fix_track("+5V", 4.0, 17.0, 11.9, 15.6, 0.5, layer=pcbnew.B_Cu)
fix_track("+5V", 11.9, 15.6, 12.5, 15.6, 0.5, layer=pcbnew.B_Cu)
fix_via("+5V", 12.5, 15.6)
fix_track("+5V", 12.5, 15.6, 12.5, 16.7, 0.5)
# EN: module pin 3 to the auto-reset cluster; threads the free F lane at
# y=20.8, hops the module's third pad row and the buzzer cluster on B.Cu,
# and joins the existing EN web at (34.6, 21.0).
fix_track("EN", 65.2, 16.25, 65.2, 20.8, 0.25)
fix_track("EN", 65.2, 20.8, 53.5, 20.8, 0.25)
fix_via("EN", 53.5, 20.8)
fix_track("EN", 53.5, 20.8, 48.7, 20.8, 0.25, layer=pcbnew.B_Cu)
fix_via("EN", 48.7, 20.8)
fix_track("EN", 48.7, 20.8, 40.1, 20.8, 0.25)
fix_via("EN", 40.1, 20.8)
fix_track("EN", 40.1, 20.8, 39.8, 25.4, 0.25, layer=pcbnew.B_Cu)
fix_track("EN", 39.8, 25.4, 38.9, 24.4, 0.25, layer=pcbnew.B_Cu)
fix_track("EN", 38.9, 24.4, 35.3, 23.7, 0.25, layer=pcbnew.B_Cu)
fix_via("EN", 35.3, 23.7)
fix_track("EN", 35.3, 23.7, 34.6, 23.7, 0.25)
# GND: U4 pin 2 is boxed in by USB tracks on every side -> via-in-pad
# (0.3 mm drill in the SOT-23-6 GND pad; JLC-acceptable, see NOTES.md)
fix_via("GND", 15.5, 20.85)

# GND bridges for regions fenced off by routing (found with gen/gnd_graph.py)
# Reroute the IO0 leg that fences the Q3 GND pocket: delete its two front
# segments and swing IO0 west of Q2 instead, opening the pocket southward.
def remove_track(net, x1, y1, x2, y2):
    tol = pcbnew.FromMM(0.05)
    for t in list(board.GetTracks()):
        if t.GetClass() == "PCB_VIA" or t.GetNetname() != net:
            continue
        a, b = t.GetStart(), t.GetEnd()
        for (p1, p2) in ((a, b), (b, a)):
            if abs(p1.x - mm(x1)) < tol and abs(p1.y - mm(y1)) < tol and \
               abs(p2.x - mm(x2)) < tol and abs(p2.y - mm(y2)) < tol:
                board.Remove(t)
                return True
    print(f"  WARN: track {net} ({x1},{y1})-({x2},{y2}) not found for removal")
    return False


remove_track("IO0", 33.44, 29.49, 33.44, 25.50)
remove_track("IO0", 36.00, 32.05, 33.44, 29.49)
fix_track("IO0", 33.44, 25.5, 32.9, 26.2, 0.3)
fix_track("IO0", 32.9, 26.2, 32.9, 31.4, 0.3)
remove_track("IO0", 36.00, 32.94, 36.00, 32.05)
remove_track("IO0", 36.41, 33.35, 36.00, 32.94)
remove_track("IO0", 37.08, 33.35, 36.41, 33.35)
fix_track("IO0", 32.9, 31.4, 32.9, 33.75, 0.3)
fix_via("IO0", 32.9, 33.75)
# C10 group: its back island hops to the main back plane over the front layer
fix_via("GND", 58.5, 19.5)
fix_track("GND", 58.5, 19.5, 51.8, 19.5, 0.25)
fix_via("GND", 51.8, 19.5)
# D_ESD2 pin 3: stitching via inside the HI2/S2 pocket
fix_track("GND", 40.54, 47.5, 41.9, 47.9, 0.3)
fix_via("GND", 41.9, 47.9)
# tiny island by J5 pin 2
fix_track("GND", 61.77, 47.5, 61.0, 48.2, 0.3)
# mid-board region to the main plane: C4.2 down to a via, then across the
# socket-group gap on the back layer
fix_track("GND", 34.95, 35.2, 35.3, 36.2, 0.25)
fix_via("GND", 35.3, 36.2)
fix_track("GND", 35.3, 36.2, 30.0, 40.5, 0.25, layer=pcbnew.B_Cu)
# C10 pocket: via to the main back plane west of the LED data line
fix_track("GND", 53.32, 14.3, 54.3, 13.9, 0.25)
fix_via("GND", 54.3, 13.9)

# fill first so connectivity is known, then iterate stitching
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
pcbnew.SaveBoard(BOARD_PATH, board)

for it in range(6):
    d = drc_unconnected()
    uc = d.get("unconnected_items", [])
    gnd_pads = []
    others = []
    for x in uc:
        for i in x.get("items", []):
            desc = i.get("description", "")
            if "[GND]" in desc and ("Pad" in desc or "pad" in desc):
                gnd_pads.append((i["pos"]["x"], i["pos"]["y"], desc))
                break
        else:
            others.append(x)
    print(f"iter {it}: unconnected={len(uc)} gnd-pad-fixes={len(gnd_pads)}")
    if not gnd_pads:
        break
    obs = collect_obstacles()
    fixed = 0
    seen = set()
    for px, py, desc in gnd_pads:
        key = (round(px, 1), round(py, 1))
        if key in seen:
            continue
        seen.add(key)
        spot = stitch_pad(px, py, obs)
        if spot:
            add_via(*spot)
            if (spot[0] - px) ** 2 + (spot[1] - py) ** 2 > 0.01:
                add_track(px, py, spot[0], spot[1])
            obs = collect_obstacles()
            fixed += 1
            print(f"  stitched {desc[:50]} via at {spot}")
        else:
            print(f"  NO SPOT for {desc[:60]} at ({px},{py})")
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(BOARD_PATH, board)
    if fixed == 0:
        break

d = drc_unconnected()
print("final unconnected:", len(d.get("unconnected_items", [])))
for x in d.get("unconnected_items", [])[:20]:
    print("  ", "; ".join(i.get("description","") for i in x["items"])[:130])
print("violations:", len(d.get("violations", [])))


# --- island analysis: any front islands left disconnected? -----------------
for z in board.Zones():
    if z.GetIsRuleArea() or z.GetNetname() != "GND":
        continue
    layer = z.GetLayer()
    polys = z.GetFilledPolysList(layer)
    print("zone layer", layer, "outlines:", polys.OutlineCount())


# --- island stitching: tie every leftover fill island to the main planes ---
def stitch_islands():
    added_total = 0
    for rounds in range(3):
        filler2 = pcbnew.ZONE_FILLER(board)
        filler2.Fill(board.Zones())
        obs = collect_obstacles()
        added = 0
        for z in board.Zones():
            if z.GetIsRuleArea() or z.GetNetname() != "GND":
                continue
            layer = z.GetLayer()
            polys = z.GetFilledPolysList(layer)
            if polys.OutlineCount() <= 1:
                continue
            # find the biggest outline (main plane) and skip it
            areas = []
            for i in range(polys.OutlineCount()):
                bb = polys.Outline(i).BBox()
                areas.append(bb.GetWidth() * float(bb.GetHeight()))
            main = areas.index(max(areas))
            gnd_vias = [(pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
                        for t in board.GetTracks()
                        if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
            for i in range(polys.OutlineCount()):
                if i == main:
                    continue
                o = polys.Outline(i)
                if any(o.PointInside(pt(vx, vy), 0, True) for vx, vy in gnd_vias):
                    continue  # already tied by a via
                bb = o.BBox()
                x1, y1 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
                x2, y2 = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
                placed = False
                step = 0.4
                yy = y1 + 0.4
                while yy < y2 and not placed:
                    xx = x1 + 0.4
                    while xx < x2 and not placed:
                        inside = all(o.PointInside(pt(xx + dx, yy + dy), 0, True)
                                     for dx in (-0.42, 0.42) for dy in (-0.42, 0.42))
                        if inside and via_ok(xx, yy, obs):
                            add_via(xx, yy)
                            obs = collect_obstacles()
                            added += 1
                            placed = True
                        xx += step
                    yy += step
                if not placed:
                    print(f"  island (layer {layer}) at ({x1:.1f},{y1:.1f})-({x2:.1f},{y2:.1f}): no via spot")
        added_total += added
        print(f"island round {rounds}: {added} vias")
        if added == 0:
            break
    filler3 = pcbnew.ZONE_FILLER(board)
    filler3.Fill(board.Zones())
    pcbnew.SaveBoard(BOARD_PATH, board)
    return added_total


stitch_islands()
d = drc_unconnected()
print("post-island unconnected:", len(d.get("unconnected_items", [])),
      "violations:", len(d.get("violations", [])))
