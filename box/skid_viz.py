"""Render the hip-box stack: bank + printed skid + carrier + dev board,
inside a Pelican 1010 interior. Produces skid.png."""
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Rectangle

BOX = (111.0, 73.0, 43.0)
BANK = (95.0, 62.0, 14.0)
BOARD = (78.0, 58.0, 1.6)
HOLE_INSET = 4.0
PLATE_T, POST_H = 2.0, 6.0
SOCK_H, DEV = 8.5, (56.0, 28.0, 1.6)
MOD_H = 3.6

BL, BW, BH = BANK
BDL, BDW, BDT = BOARD

fig = plt.figure(figsize=(13, 6.2))
ax = fig.add_subplot(121, projection="3d")

def block(ax, size, origin, fc, ec="0.25", alpha=1.0, lw=0.5):
    L, W, H = size; x0, y0, z0 = origin
    v = np.array([[x0,y0,z0],[x0+L,y0,z0],[x0+L,y0+W,z0],[x0,y0+W,z0],
                  [x0,y0,z0+H],[x0+L,y0,z0+H],[x0+L,y0+W,z0+H],[x0,y0+W,z0+H]])
    f = [[0,1,2,3],[4,5,6,7],[0,1,5,4],[2,3,7,6],[1,2,6,5],[0,3,7,4]]
    ax.add_collection3d(Poly3DCollection([v[i] for i in f], facecolors=fc, edgecolors=ec, linewidths=lw, alpha=alpha))

Lb, Wb, Hb = BOX
for z in (0, Hb):
    ax.plot([0,Lb,Lb,0,0],[0,0,Wb,Wb,0],[z]*5, color="0.55", lw=1)
for x, y in ((0,0),(Lb,0),(Lb,Wb),(0,Wb)):
    ax.plot([x,x],[y,y],[0,Hb], color="0.55", lw=1)

bx0 = (Lb - BL)/2; by0 = (Wb - BW)/2
block(ax, (BL, BW, BH), (bx0, by0, 0), "#3d4a58", alpha=0.95)
skid = trimesh.load("skid.stl")
skid.apply_translation([bx0 + BL/2, by0 + BW/2, BH])
ax.add_collection3d(Poly3DCollection(skid.vertices[skid.faces], facecolors="#e07a3f", edgecolors="none", alpha=0.95))

zc = BH + PLATE_T + POST_H
cx0 = bx0 + BL/2 - BDL/2; cy0 = by0 + BW/2 - BDW/2
block(ax, (BDL, BDW, BDT), (cx0, cy0, zc), "#1f2622", alpha=0.98)
sx0 = cx0 + 6
block(ax, (48.3, 2.5, SOCK_H), (sx0, cy0 + 4, zc + BDT), "#111")
block(ax, (48.3, 5.1, SOCK_H), (sx0, cy0 + 4 + 22.86 - 2.6, zc + BDT), "#111")
for i in range(4):
    block(ax, (10.2, 2.5, SOCK_H), (cx0 + 8 + i*17, cy0 + BDW - 12, zc + BDT), "#111")
for i in range(8):
    block(ax, (5, 5, 1.6), (cx0 + 6 + i*8, cy0 + BDW - 6, zc + BDT), "#e9e9e0", ec="#c99a3b")
zd = zc + BDT + SOCK_H
block(ax, (DEV[0], DEV[1], DEV[2]), (sx0 - 3, cy0 + 3, zd), "#2e7d5b", alpha=0.85)
block(ax, (25.5, 18, MOD_H), (sx0 - 3 + DEV[0] - 27, cy0 + 8, zd + DEV[2]), "#cfd3ce", alpha=0.9)
block(ax, (8, 8, 3), (sx0 - 3 - 6, cy0 + 13, zd + DEV[2]), "#8c8c86")

ax.set_xlim(0, Lb); ax.set_ylim(0, Wb); ax.set_zlim(0, Hb)
ax.set_box_aspect((Lb, Wb, Hb))
ax.view_init(elev=24, azim=-58)
ax.set_axis_off()
ax.set_title("Pelican 1010 interior - bank / skid (orange) / carrier / dev board", fontsize=10)

ax2 = fig.add_subplot(122)
def rect(x, y, w, h, fc, ec="0.25", lw=0.8):
    ax2.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw))
rect(0, 0, Lb, Hb, "none", "0.4", 1.2)
rect(bx0, 0, BL, BH, "#3d4a58")
rect(bx0, BH, BL, PLATE_T, "#e07a3f")
for hx in (cx0 + HOLE_INSET, cx0 + BDL - HOLE_INSET):
    rect(hx - 3.5, BH + PLATE_T, 7, POST_H, "#e07a3f")
rect(cx0, zc, BDL, BDT, "#1f2622")
rect(sx0, zc + BDT, 48.3, SOCK_H, "#111")
zd = zc + BDT + SOCK_H
rect(sx0 - 3, zd, DEV[0], DEV[2], "#2e7d5b")
rect(sx0 - 3 + DEV[0] - 27, zd + DEV[2], 25.5, MOD_H, "#cfd3ce")
top = zd + DEV[2] + MOD_H
ax2.text(Lb/2, Hb - 2, f"headroom ~ {Hb - top:.0f} mm", ha="center", va="top", fontsize=8)
ax2.text(Lb + 3, Hb/2, f"{Hb:.0f} mm interior", va="center", fontsize=8)
ax2.text(bx0 - 3, top/2, f"stack ~ {top:.0f} mm", va="center", ha="right", fontsize=8)
ax2.set_xlim(-30, Lb + 40); ax2.set_ylim(-6, Hb + 8)
ax2.set_aspect("equal"); ax2.axis("off")
ax2.set_title("side elevation (long axis)", fontsize=10)
plt.tight_layout()
plt.savefig("skid.png", dpi=170, bbox_inches="tight")
print("wrote skid.png; stack top", top)
