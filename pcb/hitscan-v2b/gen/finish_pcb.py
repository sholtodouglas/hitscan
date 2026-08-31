#!/usr/bin/env python3
"""Import the freerouting .ses, hand-finish the connections freerouting left
incomplete, then stitch stranded GND pads/islands to the back-side GND plane
with collision-checked vias, fill zones and save.

Run with the questing python: /opt/q/run python3.13 gen/finish_pcb.py
"""
import json, math, os, subprocess, sys

sys.path.insert(0, "/opt/q/usr/lib/python3/dist-packages")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PRJ = os.path.normpath(os.path.join(HERE, ".."))
BOARD_PATH = os.path.join(PRJ, "hitscan-v2b.kicad_pcb")
SES = os.path.join(PRJ, "hitscan-v2b.ses")

import pcbnew
import design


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

# The frozen .ses also carries a placement section from the rev A board.
# design.py is the source of truth for placement, so re-apply it after the
# import (rev B: BZ1 changed footprint/rotation; its coil pads still sit on
# the rev A pad centres, so the imported BZ_HI/BZ_DRV wires stay connected).
for c in design.COMPONENTS:
    fp = board.FindFootprintByReference(c["ref"])
    x, y, rot = c["pcb"]
    fp.SetPosition(pt(x, y))
    fp.SetOrientationDegrees(rot)

GNDNET = board.GetNetsByName()[design.GND]
GND_CODE = GNDNET.GetNetCode()
VIA_R = 0.3          # via radius mm
CLR = 0.25           # clearance margin
HOLE_MIN = 0.5       # hole-to-hole
KX1, KY1, KX2, KY2 = design.ANT_KEEPOUT
W, H = design.BOARD_W, design.BOARD_H
F, B = pcbnew.F_Cu, pcbnew.B_Cu


def seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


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
    if not (1.2 < x < W - 1.2 and 1.2 < y < H - 1.2):
        return False
    # rounded corners: inside a corner square, stay 0.9 mm inside the arc
    R = design.CORNER_R
    for cx, cy in ((R, R), (W - R, R), (R, H - R), (W - R, H - R)):
        in_sq = (x < R if cx == R else x > W - R) and (y < R if cy == R else y > H - R)
        if in_sq and math.hypot(x - cx, y - cy) > R - 0.9:
            return False
    if KX1 - 0.4 < x < KX2 + 0.4 and KY1 - 0.4 < y < KY2 + 0.4:
        return False   # antenna keepout
    for o in obs:
        if o[0] == "via":
            _, net, ox, oy, r, dr = o
            d = math.hypot(x - ox, y - oy)
            if d < VIA_R + r + (0 if net == GND_CODE else CLR):
                return False
            if d < HOLE_MIN + 0.3 + dr:
                return False
        elif o[0] == "trk":
            _, net, layer, x1, y1, x2, y2, r = o
            if net == GND_CODE:
                continue
            if seg_dist(x, y, x1, y1, x2, y2) < VIA_R + r + CLR:
                return False
        else:
            _, net, ox, oy, r, th, dr = o
            d = math.hypot(x - ox, y - oy)
            if net != GND_CODE and d < VIA_R + r + CLR:
                return False
            if th and d < HOLE_MIN + 0.3 + dr:
                return False
    return True


def fix_track(net, x1, y1, x2, y2, width=0.5, layer=F):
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
    v.SetLayerPair(F, B)
    v.SetNet(board.GetNetsByName()[net])
    board.Add(v)


def add_via(x, y):
    fix_via(design.GND, x, y)


def add_track(x1, y1, x2, y2, layer=F):
    fix_track(design.GND, x1, y1, x2, y2, 0.3, layer)


def pad_xy(ref, name):
    pad = board.FindFootprintByReference(ref).FindPadByNumber(name)
    if pad is None:
        raise KeyError(f"{ref}.{name}")
    p = pad.GetPosition()
    return (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))


def stitch_pad(px, py, obs):
    """Find a via spot near (px,py) with a clear straight track to it."""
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
                    if net == GND_CODE or layer != F:
                        continue
                    if _segseg(px, py, x, y, x1, y1, x2, y2) < 0.15 + r + CLR:
                        clear = False; break
                else:   # pad and via tuples agree on their first 5 fields
                    _, net, ox, oy, rr = o[:5]
                    if net == GND_CODE:
                        continue
                    if seg_dist(ox, oy, px, py, x, y) < 0.15 + rr + CLR:
                        clear = False; break
            if clear:
                return (x, y)
    return None


def drc_unconnected():
    out = "/tmp/hitscan_v2b_drc.json"
    if os.path.exists(out):
        os.remove(out)   # never reuse a stale report
    r = subprocess.run(["/opt/q/run", "kicad-cli", "pcb", "drc", "--format", "json",
                        "--severity-error", "-o", out, BOARD_PATH],
                       capture_output=True)
    if not os.path.exists(out):
        raise SystemExit(f"kicad-cli drc failed (rc={r.returncode}): {r.stderr.decode()[-500:]}")
    return json.load(open(out))


# --- manual finish: connections freerouting left incomplete (frozen .ses) ---
# +3V3 to XRLIM1.1 (PTH, so B.Cu end-to-end): west along the y=41.6 lane
# between the J4 holes and the resistor-socket holes, ducking north around
# the S2 vertical at x=27.97, joining the routed +3V3 B.Cu web at
# (31.42, 40.78). Intermediate waypoints are routing choices against the
# frozen freerouting web and stay literal.
xrlim1_1 = pad_xy("XRLIM1", "1")
fix_track("+3V3", xrlim1_1[0], xrlim1_1[1], 6.8, 41.6, layer=B)
fix_track("+3V3", 6.8, 41.6, 26.9, 41.6, layer=B)
# ... the S2 B.Cu web owns the direct diagonal, so neck up through the
# J4 pin 8/9 hole gap (0.3 mm) and go around it to the north
fix_track("+3V3", 26.9, 41.6, 27.05, 40.3, 0.3, layer=B)
fix_track("+3V3", 27.05, 40.3, 27.05, 35.7, 0.3, layer=B)
fix_track("+3V3", 27.05, 35.7, 34.67, 35.7, layer=B)
fix_track("+3V3", 34.67, 35.7, 34.67, 36.9, layer=B)
fix_track("+3V3", 34.67, 36.9, 34.67, 39.1, 0.3, layer=B)  # J4 11/12 hole gap
fix_track("+3V3", 34.67, 39.1, 34.67, 40.78, layer=B)
# +5V trunk J4.1 -> C8/U5: north along the pin-1 column (x=8, clears the
# J5 pad rings by 0.26 mm), east above the J5 inner row, dropping into
# C8 pad 1 (the south pad); U5 pin 5 is fenced in by LED_DATA_3V3, so it
# hops the fence on B.Cu.
j4_1 = pad_xy("J4", "1")
c8_1 = pad_xy("C8", "1")   # (27.8, 20.27)
u5_5 = pad_xy("U5", "5")   # (32.14, 18.55)
fix_track("+5V", j4_1[0], j4_1[1], j4_1[0], 16.5)
fix_track("+5V", 8.0, 16.5, 28.6, 16.5)
fix_track("+5V", 26.6, 16.5, 26.6, c8_1[1])
fix_track("+5V", 26.6, c8_1[1], c8_1[0], c8_1[1])
fix_track("+5V", 28.6, 16.5, 29.4, 17.15)
fix_via("+5V", 29.4, 17.15)
fix_track("+5V", 29.4, 17.15, u5_5[0], 17.15, layer=B)
fix_via("+5V", u5_5[0], 17.15)
fix_track("+5V", u5_5[0], 17.15, u5_5[0], u5_5[1])
# ... and tie the trunk to the LED-row rail: neck through the J5 position
# 8/9 hole gap (both rows), then diagonal to C20 pin 1's routed stub.
fix_track("+5V", 27.05, 16.5, 27.05, 11.5, 0.3)  # J5 8/9 hole gap
fix_track("+5V", 27.05, 11.5, 29.52, 8.9)

# --- rev B additions (all hand-routed against the frozen rev A web) ---------
# Q3 base pull-down R15: pad 2 (Q3B) up to the Q3B corner at R12.2's stub.
r15_2 = pad_xy("R15", "2")
fix_track("Q3B", r15_2[0], r15_2[1], 66.325, 43.009, 0.3)
# Keep-alive: +5V from the LED rail (via on the y=2.12 rail between D2 and
# D1) down B.Cu to R16.1; R16.2 (drain) straight to Q4.3; gate node between
# Q4.1, R18.1 and R17.1; KEEPALIVE from J5 position 18 along B.Cu below the
# group (y=20.8, above the antenna keepout) and up the right margin to R17.2.
r16_1 = pad_xy("R16", "1"); r16_2 = pad_xy("R16", "2")
q4_1, q4_2, q4_3 = pad_xy("Q4", "1"), pad_xy("Q4", "2"), pad_xy("Q4", "3")
r17_1, r17_2 = pad_xy("R17", "1"), pad_xy("R17", "2")
r18_1 = pad_xy("R18", "1")
j5_35, j5_36 = pad_xy("J5", "35"), pad_xy("J5", "36")
fix_via("+5V", 63.2, 2.12)
fix_track("+5V", 63.2, 2.12, 63.2, 14.0, layer=B)
fix_track("+5V", 63.2, 14.0, r16_1[0], 14.0 + (r16_1[0] - 63.2), layer=B)
fix_track("+5V", r16_1[0], 14.0 + (r16_1[0] - 63.2), r16_1[0], 16.9, layer=B)
fix_via("+5V", r16_1[0], 16.9)
fix_track("+5V", r16_1[0], 16.9, r16_1[0], r16_1[1])
fix_track("KA_DRAIN", q4_3[0], q4_3[1], r16_2[0], q4_3[1])
fix_track("KA_GATE", q4_1[0], q4_1[1], q4_1[0], r18_1[1], 0.25)
fix_track("KA_GATE", q4_1[0], r18_1[1], r18_1[0], r18_1[1], 0.25)
fix_track("KA_GATE", r17_1[0], r17_1[1], r17_1[0], 12.7, 0.25)
fix_track("KA_GATE", r17_1[0], 12.7, r18_1[0], 12.7 + (r18_1[0] - r17_1[0]), 0.25)
fix_track("KA_GATE", r18_1[0], 12.7 + (r18_1[0] - r17_1[0]), r18_1[0], r18_1[1], 0.25)
fix_track("KEEPALIVE", j5_35[0], j5_35[1], j5_36[0], j5_36[1], 0.25)
fix_track("KEEPALIVE", j5_36[0], j5_36[1], j5_36[0], 20.8, 0.25, layer=B)
fix_track("KEEPALIVE", j5_36[0], 20.8, 76.8, 20.8, 0.25, layer=B)
fix_track("KEEPALIVE", 76.8, 20.8, 76.8, r17_2[1], 0.25, layer=B)
fix_via("KEEPALIVE", 76.8, r17_2[1])
fix_track("KEEPALIVE", 76.8, r17_2[1], r17_2[0], r17_2[1], 0.25)

# GND via-in-pad for the LED-row decoupling/bulk caps: the F.Cu pour strip
# along the top edge is too thin for a standalone stitching via, so tie each
# cap's GND pad straight down to the back plane (0.3 mm drill in the pad —
# JLC-acceptable, cosmetic only).
for c in design.COMPONENTS:
    if c.get("led_cap"):
        x, y = pad_xy(c["ref"], "2")
        add_via(x, y)

# fill first so connectivity is known, then iterate stitching
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
pcbnew.SaveBoard(BOARD_PATH, board)

board_dirty = False
for it in range(6):
    d = drc_unconnected()
    board_dirty = False
    uc = d.get("unconnected_items", [])
    gnd_pads = []
    for x in uc:
        for i in x.get("items", []):
            desc = i.get("description", "")
            if "[GND]" in desc and ("Pad" in desc or "pad" in desc):
                gnd_pads.append((i["pos"]["x"], i["pos"]["y"], desc))
                break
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
            obs.append(("via", GND_CODE, spot[0], spot[1], 0.3, 0.15))
            if (spot[0] - px) ** 2 + (spot[1] - py) ** 2 > 0.01:
                add_track(px, py, spot[0], spot[1])
                obs.append(("trk", GND_CODE, F, px, py, spot[0], spot[1], 0.15))
            fixed += 1
            print(f"  stitched {desc[:50]} via at {spot}")
        else:
            print(f"  NO SPOT for {desc[:60]} at ({px},{py})")
    if fixed == 0:
        break
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(BOARD_PATH, board)
    board_dirty = True

if board_dirty:
    d = drc_unconnected()
print("final unconnected:", len(d.get("unconnected_items", [])))
for x in d.get("unconnected_items", [])[:20]:
    print("  ", "; ".join(i.get("description", "") for i in x["items"])[:130])
print("violations:", len(d.get("violations", [])))
for x in d.get("violations", [])[:20]:
    print("  V:", x.get("description", "")[:60], "; ".join(
        i.get("description", "") for i in x.get("items", []))[:120])


# --- island stitching: tie every leftover fill island to the main planes ---
def stitch_islands():
    added = 0
    for rounds in range(3):
        filler2 = pcbnew.ZONE_FILLER(board)
        filler2.Fill(board.Zones())
        obs = collect_obstacles()
        added = 0
        for z in board.Zones():
            if z.GetIsRuleArea() or z.GetNetname() != design.GND:
                continue
            layer = z.GetLayer()
            polys = z.GetFilledPolysList(layer)
            if polys.OutlineCount() <= 1:
                continue
            areas = []
            for i in range(polys.OutlineCount()):
                bb = polys.Outline(i).BBox()
                areas.append(bb.GetWidth() * float(bb.GetHeight()))
            main = areas.index(max(areas))
            gnd_vias = [(pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
                        for t in board.GetTracks()
                        if t.GetClass() == "PCB_VIA" and t.GetNetCode() == GND_CODE]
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
                            obs.append(("via", GND_CODE, xx, yy, 0.3, 0.15))
                            added += 1
                            placed = True
                        xx += step
                    yy += step
                if not placed:
                    print(f"  island (layer {layer}) at ({x1:.1f},{y1:.1f})-({x2:.1f},{y2:.1f}): no via spot")
        print(f"island round {rounds}: {added} vias")
        if added == 0:
            break
    if added:   # last round placed vias that no fill has seen yet
        filler3 = pcbnew.ZONE_FILLER(board)
        filler3.Fill(board.Zones())
    pcbnew.SaveBoard(BOARD_PATH, board)


stitch_islands()
d = drc_unconnected()
n_uc = len(d.get("unconnected_items", []))
n_v = len(d.get("violations", []))
print("post-island unconnected:", n_uc, "violations:", n_v)
if n_uc or n_v:
    raise SystemExit("board is NOT clean — fix before generating fab outputs")
