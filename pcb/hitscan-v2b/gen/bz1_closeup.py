#!/usr/bin/env python3
"""renders/bz1-closeup.png: 2D plot of the BZ1 corner straight from the
finished board — F.Cu pads/tracks (red), B.Cu tracks (blue), vias, F.SilkS
(white), antenna keepout (hatched box) and the board edge. Meant for the
JLC placement check: four pads, "+" at pad 1, triangle toward the
mechanical pads, tracks entering pads 1 and 2 only.

Run with the questing python: /opt/q/run python3.13 gen/bz1_closeup.py
"""
import os, sys

sys.path.insert(0, "/opt/q/usr/lib/python3/dist-packages")
HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import pcbnew
import design
from PIL import Image, ImageDraw, ImageFont

X0, Y0, X1, Y1 = 60.0, 27.0, 78.6, 47.0
SC = 60  # px/mm
T = pcbnew.ToMM
board = pcbnew.LoadBoard(os.path.join(PRJ, "hitscan-v2b.kicad_pcb"))
im = Image.new("RGB", (int((X1 - X0) * SC), int((Y1 - Y0) * SC)), (28, 40, 28))
d = ImageDraw.Draw(im)


def P(x, y):
    return ((x - X0) * SC, (y - Y0) * SC)


def font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/opt/q/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


# board edge + antenna keepout
d.rectangle([P(X0, Y0), P(design.BOARD_W, Y1)], outline=(255, 230, 0), width=3)
kx1, ky1, kx2, ky2 = design.ANT_KEEPOUT
d.rectangle([P(kx1, ky1), P(kx2, ky2)], outline=(120, 120, 255), width=2)
d.text(P(62, 29.3), "antenna keepout (no copper)", fill=(120, 120, 255), font=font(18))

# tracks / vias
for t in board.GetTracks():
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition(); r = T(t.GetWidth()) / 2
        d.ellipse([P(T(p.x) - r, T(p.y) - r), P(T(p.x) + r, T(p.y) + r)], fill=(200, 200, 200))
        continue
    s, e = t.GetStart(), t.GetEnd()
    col = (220, 60, 60) if t.GetLayer() == pcbnew.F_Cu else (70, 90, 220)
    d.line([P(T(s.x), T(s.y)), P(T(e.x), T(e.y))], fill=col, width=max(2, int(T(t.GetWidth()) * SC)))

# pads (rotation-aware bbox is fine: everything here is 0/90/270)
for fp in board.GetFootprints():
    for pad in fp.Pads():
        bb = pad.GetBoundingBox()
        l, tp, r, b = T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())
        if r < X0 or l > X1 or b < Y0 or tp > Y1:
            continue
        d.rectangle([P(l, tp), P(r, b)], fill=(235, 190, 90), outline=(255, 255, 255))
        if fp.GetReference() == "BZ1":
            c = pad.GetPosition()
            d.text(P(T(c.x) - 0.55, T(c.y) - 0.6), pad.GetName(), fill=(0, 0, 0), font=font(40))
            lbl = pad.GetNetname() or "no net (mech)"
            d.text(P(l, b + 0.05), lbl, fill=(255, 255, 255), font=font(16))

# silkscreen (footprint + board drawings)
def draw_shape(s):
    if s.GetLayer() != pcbnew.F_SilkS:
        return
    w = max(2, int(T(s.GetWidth()) * SC))
    st = s.GetShape()
    if st == pcbnew.SHAPE_T_SEGMENT:
        a, b = s.GetStart(), s.GetEnd()
        d.line([P(T(a.x), T(a.y)), P(T(b.x), T(b.y))], fill=(255, 255, 255), width=w)
    elif st == pcbnew.SHAPE_T_CIRCLE:
        c = s.GetCenter(); r = T(s.GetRadius())
        d.ellipse([P(T(c.x) - r, T(c.y) - r), P(T(c.x) + r, T(c.y) + r)],
                  fill=(255, 255, 255) if s.IsFilled() else None, outline=(255, 255, 255), width=w)
    elif st == pcbnew.SHAPE_T_POLY:
        poly = s.GetPolyShape()
        pts = [P(T(poly.CVertex(i).x), T(poly.CVertex(i).y)) for i in range(poly.VertexCount())]
        d.polygon(pts, fill=(255, 255, 255) if s.IsFilled() else None, outline=(255, 255, 255))


for s in board.GetDrawings():
    if s.GetClass() == "PCB_SHAPE":
        draw_shape(s)
    elif s.GetClass() == "PCB_TEXT" and s.GetLayer() == pcbnew.F_SilkS:
        bb = s.GetBoundingBox()
        d.text(P(T(bb.GetLeft()), T(bb.GetTop())), s.GetText(), fill=(255, 255, 255),
               font=font(int(T(s.GetTextSize().y) * SC * 0.9)))
for fp in board.GetFootprints():
    for s in fp.GraphicalItems():
        if s.GetClass() == "PCB_SHAPE":
            draw_shape(s)
        elif s.GetClass() == "PCB_TEXT" and s.GetLayer() == pcbnew.F_SilkS and s.IsVisible():
            bb = s.GetBoundingBox()
            d.text(P(T(bb.GetLeft()), T(bb.GetTop())), s.GetText(), fill=(255, 255, 255),
                   font=font(int(T(s.GetTextSize().y) * SC * 0.9)))
    r = fp.Reference()
    if r.IsVisible() and r.GetLayer() == pcbnew.F_SilkS:
        bb = r.GetBoundingBox()
        if X0 < T(bb.GetLeft()) < X1 and Y0 < T(bb.GetTop()) < Y1:
            d.text(P(T(bb.GetLeft()), T(bb.GetTop())), r.GetText(), fill=(255, 255, 255),
                   font=font(int(T(r.GetTextSize().y) * SC * 0.9)))

# legend
bz = board.FindFootprintByReference("BZ1")
pos = bz.GetPosition()
d.text(P(60.3, 27.1), f"BZ1 centre ({T(pos.x):.1f}, {T(pos.y):.1f}) rot {bz.GetOrientationDegrees():.0f}  "
       f"| pads 2.4x2.4 at +/-3.6 | red = F.Cu, blue = B.Cu", fill=(255, 255, 255), font=font(16))
d.text(P(60.3, 27.8), "pad 1 (+) = BZ_HI (3V3 via R13), pad 2 = BZ_DRV (Q3 collector), pads 3/4 = mechanical only",
       fill=(255, 255, 255), font=font(16))
d.text(P(60.3, 28.5), f"board edge x = {design.BOARD_W:.0f} mm -> pad 3/4 edge clearance "
       f"{design.BOARD_W - (T(pos.x) + 3.6 + 1.2):.2f} mm", fill=(255, 255, 255), font=font(16))
out = os.path.join(PRJ, "renders", "bz1-closeup.png")
im.save(out)
print("wrote", out, im.size)
