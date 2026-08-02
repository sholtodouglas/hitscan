"""
Hitscan hip-box mounting skid - printed plate that turns the power bank
into a floor for the carrier board. Sticks to the bank with two strips of
foam mounting tape (dual-lock if you want it removable); board screws to
the four posts with M3x8 self-tappers into printed pilots. No inserts, no
soldering.

    python3 skid.py            -> skid.stl / skid.3mf + prints the height stack
    edit PARAMS below when the bank / board dims are known, re-run.
"""
from trimesh import creation, boolean
from shapely.geometry import box as sbox

# ------------------------------------------------------------------ PARAMS
BOX_FLOOR   = (104.0, 66.0, 43.0)   # Pelican 1010 usable floor L x W x height
BANK        = (95.0, 62.0, 14.0)    # power bank L x W x H  (ASSUMED - measure)
BOARD       = (78.0, 58.0)          # carrier board outline (v2b)
HOLE_INSET  = 4.0                   # board M3 holes inset from each corner
PLATE_T     = 2.0                   # skid plate thickness
PLATE_MARGIN= 0.0                   # plate = bank top face + this margin per side
CORNER_R    = 3.0
POST_H      = 6.0                   # board standoff height (clears bottom solder)
POST_OD     = 7.0
POST_PILOT  = 2.5                   # M3 self-tap pilot
TIE_BLOCK   = (8.0, 6.0, 7.0)       # zip-tie block L x W x H at the cable end
TIE_SLOT    = (3.6, 2.0)            # slot for a 3 mm cable tie
LIP_H       = 1.5                   # locating lip on the plate's long edges
STACK_ABOVE = dict(carrier=1.6, sockets=8.5, devboard=1.6, module=3.6)
SEG = 48
# -------------------------------------------------------------------------

BL, BW, BH = BANK
PL, PW = BL + 2*PLATE_MARGIN, BW + 2*PLATE_MARGIN
BDL, BDW = BOARD

plate2d = sbox(-(PL/2-CORNER_R), -(PW/2-CORNER_R), PL/2-CORNER_R, PW/2-CORNER_R)\
    .buffer(CORNER_R, quad_segs=12)
plate = creation.extrude_polygon(plate2d, height=PLATE_T)

hx, hy = BDL/2 - HOLE_INSET, BDW/2 - HOLE_INSET
posts, cuts = [], []
for sx in (-1, 1):
    for sy in (-1, 1):
        p = creation.cylinder(radius=POST_OD/2, height=POST_H, sections=SEG)
        p.apply_translation([sx*hx, sy*hy, PLATE_T + POST_H/2])
        posts.append(p)
        # pilot runs the full post plus 1.2 mm blind into the plate: an M3x8
        # through a 1.6 mm PCB needs ~6.4 mm of engagement, so 7.2 mm of hole.
        pd = POST_H + 1.2
        pilot = creation.cylinder(radius=POST_PILOT/2, height=pd + 0.2, sections=24)
        pilot.apply_translation([sx*hx, sy*hy, PLATE_T + POST_H + 0.2 - (pd + 0.2)/2])
        cuts.append(pilot)

lips = []
for sy in (-1, 1):
    lip = creation.box(extents=[BDL*0.5, 2.0, LIP_H])
    lip.apply_translation([0, sy*(BDW/2 + 1.2), PLATE_T + LIP_H/2])
    lips.append(lip)

tl, tw, th = TIE_BLOCK
ties = []
for sy in (-1, 1):
    b = creation.box(extents=[tl, tw, th])
    b.apply_translation([PL/2 - tl/2 - 3, sy*(PW/2 - tw/2 - 4), PLATE_T + th/2])
    slot = creation.box(extents=[TIE_SLOT[0], tw+1, TIE_SLOT[1]])
    slot.apply_translation([PL/2 - tl/2 - 3, sy*(PW/2 - tw/2 - 4), PLATE_T + th*0.55])
    ties.append(boolean.difference([b, slot], engine="manifold"))

skid = boolean.union([plate] + posts + lips + ties, engine="manifold")
skid = boolean.difference([skid] + cuts, engine="manifold")
skid.export("skid.stl"); skid.export("skid.3mf")

stack = dict(bank=BH, plate=PLATE_T, standoff=POST_H, **STACK_ABOVE)
total = sum(stack.values())
print(f"plate {PL:.0f} x {PW:.0f} x {PLATE_T:.0f} mm, posts at ±({hx:.1f}, {hy:.1f})")
print(f"watertight={skid.is_watertight}  vol={skid.volume/1000:.1f} cm3 (PLA ~{skid.volume*1.24/1000:.0f} g)")
print("height stack (mm): " + "  ".join(f"{k} {v}" for k, v in stack.items()))
print(f"total {total:.1f} of {BOX_FLOOR[2]:.0f} -> headroom {BOX_FLOOR[2]-total:.1f} mm")
