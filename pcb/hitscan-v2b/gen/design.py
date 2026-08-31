"""Hitscan v2b — single source of truth for the schematic and board generators.

Everything here is derived from pcb/hitscan-v2b/SPEC.md. The schematic
generator (gen_sch.py) and the board generator (gen_pcb.py) both import this
module, so the schematic and layout cannot disagree.

v2b is a carrier board: the owner's 38-pin ESP32 dev board plugs into two
socket strips (J4 1x19, J5 2x20 — a 2x19 does not exist at LCSC, so the
spec §4 fallback (a) applies: position 20 sits beyond the antenna end and
is marked NO PIN). Everything the dev board provides (USB, UART, LDO,
auto-reset, EN/BOOT) is deleted.

Coordinates:
  sch  : (x, y) mm on an A2 sheet, y down.
  pcb  : (x, y) mm from board top-left corner, y down. Board is 78 x 58.

Board orientation: dev board USB end at the LEFT short edge, antenna end
toward the RIGHT. J5 (dev board right column) is the NORTH socket row,
J4 (left column) the SOUTH row — this is the spec §1 table rotated 90°
CCW so that "pin 1 = top of column" becomes "pin 1 = left end of row".
"""

# ---------------------------------------------------------------- nets ----
GND = "GND"
V5 = "+5V"
V33 = "+3V3"

# ------------------------------------------------------------- geometry ----
BOARD_W = 78.0
BOARD_H = 58.0
CORNER_R = 3.0

SOCK_X1 = 8.0          # pin 1 (USB end) x of both sockets
SOCK_PITCH = 2.54
J4_Y = 38.0            # J4 row (dev board LEFT column)
J5_INNER_Y = J4_Y - 22.86   # 15.14 — mates the 0.9" (22.86 mm) dev board
J5_OUTER_Y = J4_Y - 25.40   # 12.60 — mates a 1.0" (25.40 mm) dev board
J5_LAST_PIN_X = SOCK_X1 + 19 * SOCK_PITCH  # 56.26 (position 20, NO PIN)

# dev-board zone (spec §3): socket bbox + 6 mm beyond each end. Only SMD
# parts <= 2 mm tall may sit inside; every owner-facing part is outside.
DEV_ZONE = (0.25, 10.55, 64.05, 40.05)  # x1,y1,x2,y2

# antenna keepout strip: 20 x 8 mm beyond the last socket pin, centred
# between the rows (module antenna area). No pour/tracks/vias, both layers.
ANT_KEEPOUT = (56.3, 21.4, 76.5, 30.1)  # x1,y1,x2,y2

# --------------------------------------------------------------- parts ----
# sym: (library, symbol-name) from KiCad stock libs (base symbols only).
# fp:  full footprint id; hitscan-v2b:* live in the project .pretty dir.
# pins: pad/pin-number -> net name, or "NC" for an intentional no-connect.
# lcsc: LCSC part number for the JLC BOM ("" = not populated / no part).
# jlc:  'b' basic, 'e' extended, '' = DNP/no part.
# pcb: (x, y, rot_degrees) board placement, top side (all parts on top).

# J5 (2x20, Odd/Even numbering): position k (1..20) = pins 2k-1 and 2k,
# both columns of a position carry the same net (spec §1).
_J5_POS_NETS = {10: "LED_DATA_3V3", 11: "BUZZ", 12: "RESET_BTN",
                13: GND, 18: "KEEPALIVE",   # P23 -> power-bank keep-alive (rev B)
                19: GND}
_j5_pins = {}
for _k in range(1, 21):
    _net = _J5_POS_NETS.get(_k, "NC")
    _j5_pins[str(2 * _k - 1)] = _net
    _j5_pins[str(2 * _k)] = _net

# J4 (1x19): spec §1 left column.
_j4_pins = {str(_k): "NC" for _k in range(1, 20)}
_j4_pins.update({"1": V5, "2": GND, "6": GND,
                 "12": "ADC_BACK",     # P33 -> S2 channel via R11
                 "13": "ADC_CHEST",    # P32 -> S1 channel via R10
                 "19": V33})

COMPONENTS = [
    # ---- dev board sockets ------------------------------------------------
    dict(ref="J4", value="SOCKET 1x19", sym=("Connector", "Conn_01x19_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x19_P2.54mm_Vertical",
         lcsc="C319202", jlc="e", desc="female header 1x19 2.54mm (dev board left column)",
         sch=(60, 60), pcb=(SOCK_X1, J4_Y, 90), pins=_j4_pins),
    dict(ref="J5", value="SOCKET 2x20", sym=("Connector_Generic", "Conn_02x20_Odd_Even"),
         fp="Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical",
         lcsc="C2977589", jlc="e",   # ZHOURI 2.54-2*20 (rev A swap: C50982 stock 0)
         desc="female header 2x20 2.54mm (dev board right column; pos 20 NO PIN)",
         sch=(100, 60), pcb=(SOCK_X1, J5_OUTER_Y, 90), pins=_j5_pins),

    # ---- Pad channel 1 (CHEST) -------------------------------------------
    dict(ref="XRLIM1", tall=True, value="22R LIMIT", sym=("Connector", "Conn_01x04_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
         lcsc="C2718488", jlc="e", desc="socket for 22R limit resistor (holes 1+4)",
         sch=(40, 205), pcb=(6.19, 43.0, 90),
         pins={"1": V33, "2": "NC", "3": "NC", "4": "HI1"}),
    dict(ref="XRS1", tall=True, value="100R SENSE", sym=("Connector", "Conn_01x04_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
         lcsc="C2718488", jlc="e", desc="socket for 100R sense resistor (holes 1+4)",
         sch=(40, 222), pcb=(17.7, 43.0, 90),
         pins={"1": "S1", "2": "NC", "3": "NC", "4": GND}),
    dict(ref="J1", tall=True, value="CHEST", sym=("Connector", "Screw_Terminal_01x02"),
         fp="TerminalBlock:TerminalBlock_bornier-2_P5.08mm",
         lcsc="C474952", jlc="e", desc="chest pad screw terminal (KF128-5.08-2P)",
         sch=(62, 205), pcb=(10.5, 50.5, 0), pins={"1": "HI1", "2": "S1"}),
    dict(ref="R10", value="1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C21190", jlc="b", desc="ADC1 series",
         sch=(80, 214), pcb=(36.0, 34.5, 90), pins={"1": "S1", "2": "ADC_CHEST"}),
    dict(ref="C17", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="ADC1 filter",
         sch=(92, 222), pcb=(38.6, 34.5, 90), pins={"1": "ADC_CHEST", "2": GND}),
    dict(ref="D_ESD1", value="PESD5V0S2BT", sym=("Device", "D_TVS_Dual_AAC"),
         fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C2841440", jlc="e", desc="pad line TVS",
         sch=(62, 232), pcb=(20.5, 48.3, 0),
         pins={"1": "HI1", "2": "S1", "3": GND}),

    # ---- Pad channel 2 (BACK) --------------------------------------------
    dict(ref="XRLIM2", tall=True, value="22R LIMIT", sym=("Connector", "Conn_01x04_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
         lcsc="C2718488", jlc="e", desc="socket for 22R limit resistor (holes 1+4)",
         sch=(130, 205), pcb=(29.2, 43.0, 90),
         pins={"1": V33, "2": "NC", "3": "NC", "4": "HI2"}),
    dict(ref="XRS2", tall=True, value="100R SENSE", sym=("Connector", "Conn_01x04_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
         lcsc="C2718488", jlc="e", desc="socket for 100R sense resistor (holes 1+4)",
         sch=(130, 222), pcb=(40.7, 43.0, 90),
         pins={"1": "S2", "2": "NC", "3": "NC", "4": GND}),
    dict(ref="J2", tall=True, value="BACK", sym=("Connector", "Screw_Terminal_01x02"),
         fp="TerminalBlock:TerminalBlock_bornier-2_P5.08mm",
         lcsc="C474952", jlc="e", desc="back pad screw terminal (KF128-5.08-2P)",
         sch=(152, 205), pcb=(27.0, 50.5, 0), pins={"1": "HI2", "2": "S2"}),
    dict(ref="R11", value="1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C21190", jlc="b", desc="ADC2 series",
         sch=(170, 214), pcb=(33.4, 34.5, 90), pins={"1": "S2", "2": "ADC_BACK"}),
    dict(ref="C18", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="ADC2 filter",
         sch=(182, 222), pcb=(31.0, 34.5, 90), pins={"1": "ADC_BACK", "2": GND}),
    dict(ref="D_ESD2", value="PESD5V0S2BT", sym=("Device", "D_TVS_Dual_AAC"),
         fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C2841440", jlc="e", desc="pad line TVS",
         sch=(152, 232), pcb=(37.0, 48.3, 0),
         pins={"1": "HI2", "2": "S2", "3": GND}),

    # ---- Level shifter + WS2812B chain ------------------------------------
    dict(ref="U5", value="SN74AHCT1G125", sym=("74xGxx", "74LVC1G125"),
         fp="Package_TO_SOT_SMD:SOT-23-5",
         lcsc="C7484", jlc="e", desc="LED data level shifter, /OE hard to GND",
         sch=(205, 205), pcb=(31.0, 19.5, 0),
         pins={"1": GND, "2": "LED_DATA_3V3", "3": GND, "4": "LED_DATA_5V", "5": V5}),
    dict(ref="C8", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="U5 VCC",
         sch=(193, 214), pcb=(27.8, 19.5, 90), pins={"1": V5, "2": GND}),
    dict(ref="R14", value="33R", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C23140", jlc="b", desc="LED data series",
         sch=(222, 205), pcb=(34.7, 19.5, 0), pins={"1": "LED_DATA_5V", "2": "LED_D1"}),
    dict(ref="C20", value="47u", sym=("Device", "C"), fp="Capacitor_SMD:C_1206_3216Metric",
         lcsc="C96123", jlc="e", desc="5V bulk near LEDs", led_cap=True,
         sch=(240, 214), pcb=(31.0, 8.9, 0), pins={"1": V5, "2": GND}),
    dict(ref="C21", value="47u", sym=("Device", "C"), fp="Capacitor_SMD:C_1206_3216Metric",
         lcsc="C96123", jlc="e", desc="5V bulk near LEDs", led_cap=True,
         sch=(252, 214), pcb=(47.0, 8.9, 0), pins={"1": V5, "2": GND}),
]

# WS2812B chain D1..D8 (D1 at the RIGHT end of the top-edge row — the
# footprint's DIN pad faces right — 8 mm pitch)
for _i in range(8):
    _x = 67.0 - 8.0 * _i
    _din = "LED_D1" if _i == 0 else f"LED_C{_i}"
    _dout = "NC" if _i == 7 else f"LED_C{_i+1}"
    COMPONENTS.append(dict(
        ref=f"D{_i+1}", tall=True, value="WS2812B", sym=("LED", "WS2812B"),
        fp="LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm",
        lcsc="C2761795", jlc="e", desc="HP pixel",
        sch=(40 + _i * 32, 285), pcb=(_x, 4.8, 0),
        pins={"1": V5, "3": GND, "4": _din, "2": _dout}))
    COMPONENTS.append(dict(
        ref=f"C{9+_i}", value="100n", sym=("Device", "C"),
        fp="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", jlc="b", desc="WS2812 VDD", led_cap=True,
        sch=(40 + _i * 32, 302), pcb=(_x, 1.15, 0),
        pins={"1": V5, "2": GND}))

COMPONENTS += [
    # ---- Buzzer -----------------------------------------------------------
    dict(ref="R13", value="22R", sym=("Device", "R"), fp="Resistor_SMD:R_0805_2012Metric",
         lcsc="C17561", jlc="b", desc="buzzer series",
         sch=(40, 340), pcb=(65.1, 32.0, 0), pins={"1": V33, "2": "BZ_HI"}),
    # rev B: true 4-pad MLT-8530 land pattern (pads 1/2 = coil, 3/4 = mechanical
    # tabs, no net). At rot 270 pads 1/2 land on the rev A pad centres
    # (68.4, 32.4)/(68.4, 39.6) so the frozen BZ_HI/BZ_DRV routing is reused;
    # x nudged +0.1 mm so the 0.25 mm courtyard clears D_FLY1's courtyard.
    dict(ref="BZ1", tall=True, value="MLT-8530", sym=("Device", "Buzzer"), fp="hitscan-v2b:Buzzer_MLT-8530",
         lcsc="C94599", jlc="e", desc="passive magnetic transducer (4-pad SMD, 2 coil + 2 mechanical)",
         sch=(56, 340), pcb=(72.1, 36.0, 270), pins={"1": "BZ_HI", "2": "BZ_DRV"}),
    dict(ref="D_FLY1", value="1N4148W", sym=("Device", "D"), fp="Diode_SMD:D_SOD-123",
         lcsc="C81598", jlc="b", desc="buzzer flyback",
         sch=(56, 356), pcb=(65.8, 36.0, 90), pins={"1": "BZ_HI", "2": "BZ_DRV"}),
    dict(ref="Q3", value="S8050", sym=("Transistor_BJT", "Q_NPN_BEC"), fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C2146", jlc="b", desc="buzzer driver",
         sch=(72, 348), pcb=(69.0, 43.2, 270),
         pins={"1": "Q3B", "2": GND, "3": "BZ_DRV"}),
    dict(ref="R12", value="470R", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C23179", jlc="b", desc="Q3 base",
         sch=(88, 348), pcb=(65.5, 42.5, 0), pins={"1": "BUZZ", "2": "Q3B"}),
    # rev B: base pull-down so the buzzer cannot chirp while P18 floats at boot
    dict(ref="R15", value="10k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C25804", jlc="b", desc="Q3 base pull-down (rev B)",
         sch=(104, 356), pcb=(65.5, 44.6, 0), pins={"1": GND, "2": "Q3B"}),

    # ---- Power-bank keep-alive load (rev B, SPEC 2.7) ----------------------
    # P23 (J5 pos 18) -> R17 100R -> Q4 gate; R18 100k gate pull-down; Q4 drain
    # -> R16 47R 2W 2512 -> 5V. ~106 mA pulses keep a 5000 mAh bank awake.
    dict(ref="Q4", value="AO3400A", sym=("Transistor_FET", "Q_NMOS_GSD"), fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C20917", jlc="b", desc="keep-alive load switch (N-MOSFET, rev B)",
         sch=(232, 348), pcb=(75.0, 19.3, 270),
         pins={"1": "KA_GATE", "2": GND, "3": "KA_DRAIN"}),
    dict(ref="R16", value="47R 2W", sym=("Device", "R"), fp="Resistor_SMD:R_2512_6332Metric",
         lcsc="C175430", jlc="e", desc="keep-alive load 47R 2512 2W (rev B)",
         sch=(232, 320), pcb=(68.9, 19.2, 0), pins={"1": V5, "2": "KA_DRAIN"}),
    dict(ref="R17", value="100R", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C22775", jlc="b", desc="keep-alive gate series (rev B)",
         sch=(212, 348), pcb=(75.5, 11.6, 0), pins={"1": "KA_GATE", "2": "KEEPALIVE"}),
    dict(ref="R18", value="100k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C25803", jlc="b", desc="keep-alive gate pull-down, hard-off at boot (rev B)",
         sch=(222, 362), pcb=(75.0, 14.4, 270), pins={"1": "KA_GATE", "2": GND}),

    # ---- Reset (game) ------------------------------------------------------
    dict(ref="R5", value="10k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C25804", jlc="b", desc="P19 pull-up",
         sch=(272, 140), pcb=(38.5, 20.0, 90), pins={"1": V33, "2": "RESET_BTN"}),
    dict(ref="SW1", tall=True, value="RESET", sym=("Switch", "SW_Push"), fp="hitscan-v2b:SW_SMD_TS-1187A",
         lcsc="C318884", jlc="b", desc="game reset",
         sch=(280, 150), pcb=(44.0, 50.5, 0), pins={"1": "RESET_BTN", "2": GND}),
    dict(ref="J6", tall=True, value="EXT RST", sym=("Connector", "Screw_Terminal_01x02"),
         fp="TerminalBlock:TerminalBlock_bornier-2_P5.08mm",
         lcsc="C474952", jlc="e", desc="external reset screw terminal (KF128-5.08-2P)",
         sch=(292, 150), pcb=(58.0, 50.5, 0), pins={"1": "RESET_BTN", "2": GND}),

    # ---- Power indicator ---------------------------------------------------
    # rev B: C72043 (basic) is down to 1 pc; rev A was ordered with C2297, which
    # turned out to be an 0805 part (KT-0805G) on this 0603 footprint. C12624
    # (Hubei KENTO KT-0603G) is a true 0603, cathode = pad 1 like KiCad's.
    dict(ref="D9", tall=True, value="LED green", sym=("Device", "LED"), fp="LED_SMD:LED_0603_1608Metric",
         lcsc="C12624", jlc="e", desc="power LED (3V3 = dev board seated)",
         sch=(145, 44), pcb=(49.8, 48.0, 0), pins={"2": V33, "1": "D9K"}),
    dict(ref="R8", value="1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C21190", jlc="b", desc="power LED series",
         sch=(153, 44), pcb=(53.2, 48.0, 0), pins={"1": "D9K", "2": GND}),

    # ---- Mounting holes -----------------------------------------------------
    dict(ref="H1", value="M3", sym=("Mechanical", "MountingHole_Pad"),
         fp="MountingHole:MountingHole_3.2mm_M3_Pad", lcsc="", jlc="",
         desc="mounting hole", sch=(170, 340), pcb=(4, 4, 0), pins={"1": GND}),
    dict(ref="H2", value="M3", sym=("Mechanical", "MountingHole_Pad"),
         fp="MountingHole:MountingHole_3.2mm_M3_Pad", lcsc="", jlc="",
         desc="mounting hole", sch=(178, 340), pcb=(74, 4, 0), pins={"1": GND}),
    dict(ref="H3", value="M3", sym=("Mechanical", "MountingHole_Pad"),
         fp="MountingHole:MountingHole_3.2mm_M3_Pad", lcsc="", jlc="",
         desc="mounting hole", sch=(186, 340), pcb=(4, 54, 0), pins={"1": GND}),
    dict(ref="H4", value="M3", sym=("Mechanical", "MountingHole_Pad"),
         fp="MountingHole:MountingHole_3.2mm_M3_Pad", lcsc="", jlc="",
         desc="mounting hole", sch=(194, 340), pcb=(74, 54, 0), pins={"1": GND}),
]

# PWR_FLAG anchors (schematic only) — all three rails come in through the
# sockets (passive pins), so each needs a flag for ERC.
PWR_FLAGS = [(GND, (300, 40)), (V5, (310, 40)), (V33, (320, 40))]

# Net classes (Power/LedChain at 0.5 mm track) are defined in
# hitscan-v2b.kicad_pro, which kicad-cli and freerouting both read.

def all_nets():
    nets = set()
    for c in COMPONENTS:
        for net in c["pins"].values():
            if net != "NC":
                nets.add(net)
    return sorted(nets)
