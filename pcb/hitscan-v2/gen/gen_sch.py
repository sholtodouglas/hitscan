#!/usr/bin/env python3
"""Generate hitscan-v2.kicad_sch from design.py.

Strategy: embed the needed stock symbols verbatim in lib_symbols, place one
symbol instance per component, and attach a global label directly on every
connected pin's endpoint (global labels connect by exact position). NC pins
get no_connect markers. PWR_FLAG symbols make ERC happy about power nets.
"""
import os, re, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design

SYMDIR = os.environ.get("KICAD9_SYMBOL_DIR", "/opt/q/usr/share/kicad/symbols")
PROJECT = "hitscan-v2"
ROOT_UUID = str(uuid.uuid4())


def uid():
    return str(uuid.uuid4())


# ------------------------------------------------------------ lib parsing --
def extract_block(txt, name):
    i = txt.find(f'(symbol "{name}"')
    if i < 0:
        raise KeyError(name)
    depth = 0
    j = i
    while True:
        c = txt[j]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                break
        j += 1
    return txt[i:j + 1]


_libcache = {}


GRID = 1.27


def snap(v):
    return round(round(v / GRID) * GRID, 2)


def lib_symbol(lib, name):
    """Return (block_renamed_for_sch, pins{num:(x,y,rot)})."""
    key = (lib, name)
    if key in _libcache:
        return _libcache[key]
    txt = open(f"{SYMDIR}/{lib}.kicad_sym").read()
    block = extract_block(txt, name)
    if '(extends "' in block:
        raise ValueError(f"{lib}:{name} is derived; use its parent symbol")
    # rename top-level symbol to "Lib:Name" (inner unit names keep bare name)
    block = block.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
    pins = {}
    for m in re.finditer(
            r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]*)"',
            block, re.S):
        pins[m.group(4)] = (float(m.group(1)), float(m.group(2)), int(m.group(3)))
    if name == "CH340C":
        # V3 (pin 4) is tied to VCC when running at 3.3 V per the datasheet;
        # make it passive in our embedded copy so ERC doesn't flag two
        # power outputs (U2 VO + V3) on +3V3.
        i = block.find('(number "4"')
        j = block.rfind("(pin power_out", 0, i)
        block = block[:j] + "(pin passive" + block[j + len("(pin power_out"):]
    _libcache[key] = (block, pins)
    return _libcache[key]


def pin_endpoint(comp_at, pin):
    """Absolute schematic position of a pin's connection point (rot 0 only)."""
    px, py, prot = pin
    return (round(snap(comp_at[0]) + px, 4), round(snap(comp_at[1]) - py, 4)), prot


def label_angle(pin_rot):
    # pin rot: direction the pin points (toward the body). 0=right (pin on
    # left side) -> label text extends left = angle 180. 180 -> 0.
    # 270 = pin points down (sits on top) -> label up = 90. 90 -> 270.
    return {0: 180, 180: 0, 270: 90, 90: 270}[pin_rot]


# ----------------------------------------------------------------- output --
out = []
out.append(f'''(kicad_sch
\t(version 20250114)
\t(generator "eeschema")
\t(generator_version "9.0")
\t(uuid "{ROOT_UUID}")
\t(paper "A2")
\t(title_block
\t\t(title "Hitscan v2 — vest controller")
\t\t(date "2026-07-30")
\t\t(rev "v2.0")
\t\t(company "hitscan")
\t\t(comment 1 "Generated from pcb/README.md spec by gen/gen_sch.py")
\t)''')

# lib_symbols
seen = []
libsyms = []
for c in design.COMPONENTS:
    if c["sym"] not in seen:
        seen.append(c["sym"])
        libsyms.append(lib_symbol(*c["sym"])[0])
seen.append(("power", "PWR_FLAG"))
libsyms.append(lib_symbol("power", "PWR_FLAG")[0])
out.append("\t(lib_symbols")
for b in libsyms:
    out.append("\t\t" + b.replace("\n", "\n\t"))
out.append("\t)")

body = []


def prop(name, val, x, y, hide=True, rot=0):
    h = "\n\t\t\t\t(hide yes)" if hide else ""
    return (f'\t\t(property "{name}" "{val}"\n'
            f'\t\t\t(at {x} {y} {rot})\n'
            f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t){h}\n\t\t\t)\n\t\t)')


def add_symbol(lib, name, ref, value, fp, at, pins_nets, dnp=False, lcsc="", desc=""):
    block, pins = lib_symbol(lib, name)
    x, y = snap(at[0]), snap(at[1])
    s = [f'\t(symbol\n\t\t(lib_id "{lib}:{name}")\n\t\t(at {x} {y} 0)\n\t\t(unit 1)']
    s.append('\t\t(exclude_from_sim no)\n\t\t(in_bom %s)\n\t\t(on_board yes)\n\t\t(dnp %s)' %
             ("yes", "yes" if dnp else "no"))
    s.append(f'\t\t(uuid "{uid()}")')
    s.append(prop("Reference", ref, x, y - 2.54, hide=False))
    s.append(prop("Value", value, x, y + 2.54, hide=False))
    s.append(prop("Footprint", fp, x, y))
    s.append(prop("Datasheet", "", x, y))
    s.append(prop("Description", desc, x, y))
    if lcsc:
        s.append(prop("LCSC", lcsc, x, y))
    for num in pins:
        s.append(f'\t\t(pin "{num}"\n\t\t\t(uuid "{uid()}")\n\t\t)')
    s.append(f'\t\t(instances\n\t\t\t(project "{PROJECT}"\n\t\t\t\t(path "/{ROOT_UUID}"\n'
             f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)')
    s.append("\t)")
    body.append("\n".join(s))

    # labels / no-connects at pin endpoints (deduplicate stacked pins)
    done_pts = set()
    for num, pin in pins.items():
        net = pins_nets.get(num)
        (ex, ey), prot = pin_endpoint(at, pin)
        if net is None:
            raise ValueError(f"{ref}: pin {num} has no net assignment")
        if net == "NC":
            body.append(f'\t(no_connect\n\t\t(at {ex} {ey})\n\t\t(uuid "{uid()}")\n\t)')
            continue
        if (ex, ey) in done_pts:
            continue
        done_pts.add((ex, ey))
        ang = label_angle(prot)
        body.append(
            f'\t(global_label "{net}"\n\t\t(shape bidirectional)\n\t\t(at {ex} {ey} {ang})\n'
            f'\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t)\n'
            f'\t\t(uuid "{uid()}")\n'
            f'\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}"\n\t\t\t(at {ex} {ey} 0)\n'
            f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t\t(hide yes)\n\t\t\t)\n\t\t)\n\t)')


for c in design.COMPONENTS:
    lib, name = c["sym"]
    add_symbol(lib, name, c["ref"], c["value"], c["fp"], c["sch"], c["pins"],
               dnp=c.get("dnp", False), lcsc=c["lcsc"], desc=c.get("desc", ""))

# PWR_FLAG anchors
for i, (net, at) in enumerate(design.PWR_FLAGS):
    add_symbol("power", "PWR_FLAG", f"#FLG0{i+1}", "PWR_FLAG", "", at, {"1": net})

out.append("\n".join(body))
out.append(f'\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)')
out.append(")")

dst = os.path.join(HERE, "..", f"{PROJECT}.kicad_sch")
open(dst, "w").write("\n".join(out) + "\n")
print("wrote", os.path.normpath(dst), f"({len(design.COMPONENTS)} components)")
