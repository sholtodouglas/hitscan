#!/usr/bin/env python3
"""Diagnose GND connectivity: which fill islands are isolated from the rest?"""
import math, os, sys
sys.path.insert(0, "/opt/q/usr/lib/python3/dist-packages")
HERE = os.path.dirname(os.path.abspath(__file__))
import pcbnew

board = pcbnew.LoadBoard(os.path.join(HERE, "..", "hitscan-v2.kicad_pcb"))
gnd = board.GetNetsByName()["GND"].GetNetCode()


def mmp(v):
    return pcbnew.ToMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


# nodes
islands = []   # (layer, outline_index, chain)
for z in board.Zones():
    if z.GetIsRuleArea() or z.GetNetCode() != gnd:
        continue
    layer = z.GetLayer()
    polys = z.GetFilledPolysList(layer)
    for i in range(polys.OutlineCount()):
        islands.append((layer, i, polys.Outline(i)))

tracks = [t for t in board.GetTracks()
          if t.GetClass() != "PCB_VIA" and t.GetNetCode() == gnd]
vias = [t for t in board.GetTracks()
        if t.GetClass() == "PCB_VIA" and t.GetNetCode() == gnd]
pads = []
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNetCode() == gnd:
            pads.append((fp.GetReference() + "." + pad.GetName(), pad))

N = len(islands) + len(tracks) + len(vias) + len(pads)
parent = list(range(N))


def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    parent[find(a)] = find(b)


def isl_id(i): return i
def trk_id(i): return len(islands) + i
def via_id(i): return len(islands) + len(tracks) + i
def pad_id(i): return len(islands) + len(tracks) + len(vias) + i


def chain_contains(chain, p, slack=0):
    return chain.PointInside(p, slack, True)


# island <-> via
for ii, (layer, oi, chain) in enumerate(islands):
    for vi, v in enumerate(vias):
        if chain_contains(chain, v.GetPosition()):
            union(isl_id(ii), via_id(vi))
# island <-> pad (same layer SMD w/ spoke slack, THT always) - approx by center
for ii, (layer, oi, chain) in enumerate(islands):
    for pi, (name, pad) in enumerate(pads):
        th = pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
        if not th and not pad.IsOnLayer(layer):
            continue
        if chain_contains(chain, pad.GetPosition(), pcbnew.FromMM(1.2)):
            union(isl_id(ii), pad_id(pi))
# island <-> track endpoints (same layer)
for ii, (layer, oi, chain) in enumerate(islands):
    for ti, t in enumerate(tracks):
        if t.GetLayer() != layer:
            continue
        if chain_contains(chain, t.GetStart(), pcbnew.FromMM(0.1)) or \
           chain_contains(chain, t.GetEnd(), pcbnew.FromMM(0.1)):
            union(isl_id(ii), trk_id(ti))


def close(p, q, tol=0.15):
    return math.hypot(mmp(p.x) - mmp(q.x), mmp(p.y) - mmp(q.y)) <= tol


# track <-> track
for a in range(len(tracks)):
    for b in range(a + 1, len(tracks)):
        ta, tb = tracks[a], tracks[b]
        if ta.GetLayer() != tb.GetLayer():
            continue
        if close(ta.GetStart(), tb.GetStart()) or close(ta.GetStart(), tb.GetEnd()) \
           or close(ta.GetEnd(), tb.GetStart()) or close(ta.GetEnd(), tb.GetEnd()):
            union(trk_id(a), trk_id(b))
# track <-> via / pad
for ti, t in enumerate(tracks):
    for vi, v in enumerate(vias):
        if close(t.GetStart(), v.GetPosition(), 0.3) or close(t.GetEnd(), v.GetPosition(), 0.3):
            union(trk_id(ti), via_id(vi))
    for pi, (name, pad) in enumerate(pads):
        if not (pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or pad.IsOnLayer(t.GetLayer())):
            continue
        if pad.GetBoundingBox().Contains(t.GetStart()) or pad.GetBoundingBox().Contains(t.GetEnd()):
            union(trk_id(ti), pad_id(pi))
# via <-> pad (THT/via overlap unlikely, skip)

from collections import defaultdict
comps = defaultdict(list)
for ii, (layer, oi, chain) in enumerate(islands):
    bb = chain.BBox()
    comps[find(isl_id(ii))].append(
        f"island L{layer} ({mmp(bb.GetLeft()):.1f},{mmp(bb.GetTop()):.1f})-({mmp(bb.GetRight()):.1f},{mmp(bb.GetBottom()):.1f})")
for ti, t in enumerate(tracks):
    comps[find(trk_id(ti))].append(
        f"trk L{t.GetLayer()} ({mmp(t.GetStart().x):.1f},{mmp(t.GetStart().y):.1f})-({mmp(t.GetEnd().x):.1f},{mmp(t.GetEnd().y):.1f})")
for vi, v in enumerate(vias):
    comps[find(via_id(vi))].append(f"via ({mmp(v.GetPosition().x):.1f},{mmp(v.GetPosition().y):.1f})")
for pi, (name, pad) in enumerate(pads):
    comps[find(pad_id(pi))].append(f"pad {name}")

comps = sorted(comps.values(), key=len, reverse=True)
print(f"{len(comps)} GND components; largest has {len(comps[0])} items")
for c in comps[1:]:
    print("  ISOLATED:", "; ".join(c[:8]))
