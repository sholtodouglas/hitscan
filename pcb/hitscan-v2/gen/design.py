"""Hitscan v2 — single source of truth for the schematic and board generators.

Everything here is derived from pcb/README.md (the design spec). The
schematic generator (gen_sch.py) and the board generator (gen_pcb.py) both
import this module, so the schematic and layout cannot disagree.

Coordinates:
  sch  : (x, y) mm on an A2 sheet, y down.
  pcb  : (x, y) mm from board top-left corner, y down. Board is 72 x 52.
"""

# ---------------------------------------------------------------- nets ----
GND = "GND"
V5 = "+5V"
V33 = "+3V3"
VBUS = "VBUS"

# --------------------------------------------------------------- parts ----
# sym: (library, symbol-name) from KiCad stock libs (base symbols only —
#      derived symbols are referenced through their parent so the embedded
#      lib_symbols stay self-contained; Value carries the real part name).
# fp:  full footprint id ("Lib:Name"); hitscan-v2:* live in the project
#      .pretty dir.
# pins: pad/pin-number -> net name, or "NC" for an intentional no-connect.
# lcsc: LCSC part number for the JLC BOM ("" = not populated / no part).
# jlc:  'b' basic, 'e' extended, '' = DNP/no part.
# pcb: (x, y, rot_degrees) board placement, top side (all parts on top).

COMPONENTS = [
    # ---- USB-C, protection, fuse -------------------------------------
    dict(ref="J3", value="TYPE-C-31-M-12", sym=("Connector", "USB_C_Receptacle_USB2.0_16P"),
         fp="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
         lcsc="C165948", jlc="e", desc="USB-C receptacle 16P USB2.0",
         sch=(40, 70), pcb=(3.65, 26, 270),
         pins={"A1": GND, "A12": GND, "B1": GND, "B12": GND,
               "A4": VBUS, "A9": VBUS, "B4": VBUS, "B9": VBUS,
               "A5": "CC1", "B5": "CC2",
               "A7": "USB_DM", "B7": "USB_DM",
               "A6": "USB_DP", "B6": "USB_DP",
               "A8": "NC", "B8": "NC", "S1": GND}),
    dict(ref="R1", value="5.1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C23186", jlc="b", desc="CC1 pulldown",
         sch=(62, 62), pcb=(11.5, 20, 90), pins={"1": "CC1", "2": GND}),
    dict(ref="R2", value="5.1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C23186", jlc="b", desc="CC2 pulldown",
         sch=(70, 62), pcb=(11.5, 30, 90), pins={"1": "CC2", "2": GND}),
    dict(ref="F1", value="PTC 750mA", sym=("Device", "Polyfuse"), fp="Fuse:Fuse_1206_3216Metric",
         lcsc="C883127", jlc="b", desc="PTC resettable fuse 750 mA 1206",
         sch=(62, 44), pcb=(11.5, 25, 90), pins={"1": VBUS, "2": V5}),
    dict(ref="U4", value="USBLC6-2SC6", sym=("Power_Protection", "USBLC6-2P6"),
         fp="Package_TO_SOT_SMD:SOT-23-6",
         lcsc="C7519", jlc="e", desc="USB ESD array",
         sch=(40, 96), pcb=(15.5, 20, 90),
         pins={"1": "USB_DM", "3": "USB_DP", "6": "USB_DM", "4": "USB_DP",
               "5": VBUS, "2": GND}),

    # ---- LDO ----------------------------------------------------------
    dict(ref="U2", value="AMS1117-3.3", sym=("Regulator_Linear", "AP1117-15"),
         fp="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
         lcsc="C6186", jlc="b", desc="LDO 3.3 V SOT-223",
         sch=(105, 44), pcb=(10, 39, 180), pins={"3": V5, "2": V33, "1": GND}),
    dict(ref="C1", value="10u", sym=("Device", "C"), fp="Capacitor_SMD:C_0805_2012Metric",
         lcsc="C15850", jlc="b", desc="LDO input",
         sch=(93, 52), pcb=(10, 33, 0), pins={"1": V5, "2": GND}),
    dict(ref="C2", value="22u tant", sym=("Device", "C_Polarized"),
         fp="Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B",
         lcsc="C8020", jlc="e", desc="LDO output, tantalum (ESR for AMS1117)",
         sch=(117, 52), pcb=(3.4, 36.5, 90), pins={"1": V33, "2": GND}),
    dict(ref="C19", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="3V3 at LDO",
         sch=(129, 52), pcb=(12, 48.3, 0), pins={"1": V33, "2": GND}),
    dict(ref="D9", value="LED green", sym=("Device", "LED"), fp="LED_SMD:LED_0603_1608Metric",
         lcsc="C72043", jlc="b", desc="power LED",
         sch=(145, 44), pcb=(17, 48.3, 0), pins={"2": V33, "1": "D9K"}),
    dict(ref="R8", value="1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C21190", jlc="b", desc="power LED series",
         sch=(153, 44), pcb=(21.5, 48.3, 0), pins={"1": "D9K", "2": GND}),

    # ---- CH340C + auto-reset ------------------------------------------
    dict(ref="U3", value="CH340C", sym=("Interface_USB", "CH340C"), fp="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
         lcsc="C84681", jlc="b", desc="USB-UART, internal osc, 3V3",
         sch=(40, 140), pcb=(21.5, 28, 270),
         pins={"16": V33, "4": V33, "1": GND, "5": "USB_DP", "6": "USB_DM",
               "2": "RXD0", "3": "TXD0", "13": "DTR", "14": "RTS",
               "7": "NC", "8": "NC", "9": "NC", "10": "NC", "11": "NC",
               "12": "NC", "15": "NC"}),
    dict(ref="C7", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="CH340 VCC",
         sch=(62, 128), pcb=(15, 28, 90), pins={"1": V33, "2": GND}),
    dict(ref="R6", value="10k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C25804", jlc="b", desc="DTR -> Q1 base",
         sch=(70, 150), pcb=(28.5, 21, 90), pins={"1": "DTR", "2": "Q1B"}),
    dict(ref="R7", value="10k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C25804", jlc="b", desc="RTS -> Q2 base",
         sch=(70, 168), pcb=(28.5, 25.5, 90), pins={"1": "RTS", "2": "Q2B"}),
    dict(ref="Q1", value="S8050", sym=("Transistor_BJT", "Q_NPN_BEC"), fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C2146", jlc="b", desc="auto-reset EN",
         sch=(88, 150), pcb=(32.5, 21, 0),
         pins={"1": "Q1B", "2": "RTS", "3": "EN"}),
    dict(ref="Q2", value="S8050", sym=("Transistor_BJT", "Q_NPN_BEC"), fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C2146", jlc="b", desc="auto-reset IO0",
         sch=(88, 168), pcb=(32.5, 25.5, 0),
         pins={"1": "Q2B", "2": "DTR", "3": "IO0"}),

    # ---- EN / IO0 / boot buttons ---------------------------------------
    dict(ref="R3", value="10k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C25804", jlc="b", desc="EN pull-up",
         sch=(120, 140), pcb=(35.5, 21, 90), pins={"1": V33, "2": "EN"}),
    dict(ref="C5", value="1u", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C15849", jlc="b", desc="EN RC delay",
         sch=(128, 148), pcb=(35.5, 25.5, 90), pins={"1": "EN", "2": GND}),
    dict(ref="R4", value="10k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C25804", jlc="b", desc="IO0 pull-up",
         sch=(120, 162), pcb=(40, 28.5, 90), pins={"1": V33, "2": "IO0"}),
    dict(ref="SW3", value="RST", sym=("Switch", "SW_Push"), fp="hitscan-v2:SW_SMD_TS-1187A",
         lcsc="C318884", jlc="b", desc="chip reset (EN)",
         sch=(140, 148), pcb=(12.5, 4, 0), pins={"1": "EN", "2": GND}),
    dict(ref="SW2", value="BOOT", sym=("Switch", "SW_Push"), fp="hitscan-v2:SW_SMD_TS-1187A",
         lcsc="C318884", jlc="b", desc="boot (IO0)",
         sch=(140, 162), pcb=(22, 4, 0), pins={"1": "IO0", "2": GND}),

    # ---- ESP32 module ---------------------------------------------------
    dict(ref="U1", value="ESP32-WROOM-32E-N4", sym=("RF_Module", "ESP32-WROOM-32E"),
         fp="hitscan-v2:ESP32-WROOM-32E_Hitscan",
         lcsc="C701341", jlc="e", desc="WiFi/BT module, antenna overhangs board edge",
         sch=(230, 120), pcb=(62.5, 25, 270),
         pins={"2": V33, "1": GND, "15": GND, "38": GND, "39": GND,
               "3": "EN", "25": "IO0",
               "35": "TXD0", "34": "RXD0",
               "8": "ADC_CHEST", "9": "ADC_BACK",
               "29": "LED_DATA_3V3", "30": "BUZZ", "31": "RESET_BTN",
               "24": "LED_STATUS",
               "4": "NC", "5": "NC", "6": "NC", "7": "NC", "10": "NC",
               "11": "NC", "12": "NC", "13": "NC", "14": "NC", "16": "NC",
               "17": "NC", "18": "NC", "19": "NC", "20": "NC", "21": "NC",
               "22": "NC", "23": "NC", "26": "NC", "27": "NC", "28": "NC",
               "32": "NC", "33": "NC", "36": "NC", "37": "NC"}),
    dict(ref="C3", value="10u", sym=("Device", "C"), fp="Capacitor_SMD:C_0805_2012Metric",
         lcsc="C15850", jlc="b", desc="module 3V3 bulk",
         sch=(205, 70), pcb=(56.5, 36.1, 0), pins={"1": V33, "2": GND}),
    dict(ref="C6", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="module 3V3 HF",
         sch=(217, 70), pcb=(60.5, 14.3, 0), pins={"1": V33, "2": GND}),
    dict(ref="C4", value="10u", sym=("Device", "C"), fp="Capacitor_SMD:C_0805_2012Metric",
         lcsc="C15850", jlc="b", desc="3V3 mid-board bulk",
         sch=(229, 70), pcb=(34, 35.2, 0), pins={"1": V33, "2": GND}),
    dict(ref="D10", value="LED blue", sym=("Device", "LED"), fp="LED_SMD:LED_0603_1608Metric",
         lcsc="C72041", jlc="b", desc="status LED (IO2)",
         sch=(272, 96), pcb=(42, 35.6, 180), pins={"2": "LED_STATUS", "1": "D10K"}),
    dict(ref="R9", value="1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C21190", jlc="b", desc="status LED series",
         sch=(280, 96), pcb=(46.5, 35.6, 180), pins={"1": "D10K", "2": GND}),

    # ---- Reset (game) ----------------------------------------------------
    dict(ref="R5", value="10k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C25804", jlc="b", desc="IO19 pull-up",
         sch=(272, 140), pcb=(53, 37, 90), pins={"1": V33, "2": "RESET_BTN"}),
    dict(ref="SW1", value="RESET", sym=("Switch", "SW_Push"), fp="hitscan-v2:SW_SMD_TS-1187A",
         lcsc="C318884", jlc="b", desc="game reset",
         sch=(280, 150), pcb=(58, 40, 0), pins={"1": "RESET_BTN", "2": GND}),
    dict(ref="J5", value="EXT RST", sym=("Connector", "Screw_Terminal_01x02"),
         fp="hitscan-v2:TermSpring_KF141V-2.54-2P",
         lcsc="C475114", jlc="e", desc="external reset pigtail",
         sch=(292, 150), pcb=(60.5, 47.5, 0), pins={"1": "RESET_BTN", "2": GND}),

    # ---- Pad channel 1 (CHEST) -------------------------------------------
    dict(ref="XRLIM1", value="22R LIMIT", sym=("Connector", "Conn_01x04_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
         lcsc="C2718488", jlc="e", desc="socket for 22R limit resistor (holes 1+4)",
         sch=(40, 205), pcb=(18.19, 38.4, 90),
         pins={"1": V33, "2": "NC", "3": "NC", "4": "HI1"}),
    dict(ref="XRS1", value="100R SENSE", sym=("Connector", "Conn_01x04_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
         lcsc="C2718488", jlc="e", desc="socket for 100R sense resistor (holes 1+4)",
         sch=(40, 222), pcb=(18.19, 42.0, 90),
         pins={"1": "S1", "2": "NC", "3": "NC", "4": GND}),
    dict(ref="J1", value="CHEST", sym=("Connector", "Screw_Terminal_01x02"),
         fp="hitscan-v2:TermSpring_KF141V-2.54-2P",
         lcsc="C475114", jlc="e", desc="chest pad push terminal",
         sch=(62, 205), pcb=(29.5, 47.5, 0), pins={"1": "HI1", "2": "S1"}),
    dict(ref="R10", value="1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C21190", jlc="b", desc="ADC1 series",
         sch=(80, 214), pcb=(28.5, 40.5, 90), pins={"1": "S1", "2": "ADC_CHEST"}),
    dict(ref="C17", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="ADC1 filter",
         sch=(92, 222), pcb=(31.5, 40.5, 90), pins={"1": "ADC_CHEST", "2": GND}),
    dict(ref="D_ESD1", value="PESD5V0S2BT", sym=("Device", "D_TVS_Dual_AAC"),
         fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C2841440", jlc="e", desc="pad line TVS",
         sch=(62, 232), pcb=(35.4, 47.5, 0),
         pins={"1": "HI1", "2": "S1", "3": GND}),

    # ---- Pad channel 2 (BACK) --------------------------------------------
    dict(ref="XRLIM2", value="22R LIMIT", sym=("Connector", "Conn_01x04_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
         lcsc="C2718488", jlc="e", desc="socket for 22R limit resistor (holes 1+4)",
         sch=(130, 205), pcb=(36.19, 38.4, 90),
         pins={"1": V33, "2": "NC", "3": "NC", "4": "HI2"}),
    dict(ref="XRS2", value="100R SENSE", sym=("Connector", "Conn_01x04_Socket"),
         fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
         lcsc="C2718488", jlc="e", desc="socket for 100R sense resistor (holes 1+4)",
         sch=(130, 222), pcb=(36.19, 42.0, 90),
         pins={"1": "S2", "2": "NC", "3": "NC", "4": GND}),
    dict(ref="J2", value="BACK", sym=("Connector", "Screw_Terminal_01x02"),
         fp="hitscan-v2:TermSpring_KF141V-2.54-2P",
         lcsc="C475114", jlc="e", desc="back pad push terminal",
         sch=(152, 205), pcb=(45.5, 47.5, 0), pins={"1": "HI2", "2": "S2"}),
    dict(ref="R11", value="1k", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C21190", jlc="b", desc="ADC2 series",
         sch=(170, 214), pcb=(47.5, 40.5, 90), pins={"1": "S2", "2": "ADC_BACK"}),
    dict(ref="C18", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="ADC2 filter",
         sch=(182, 222), pcb=(50.5, 40.5, 90), pins={"1": "ADC_BACK", "2": GND}),
    dict(ref="D_ESD2", value="PESD5V0S2BT", sym=("Device", "D_TVS_Dual_AAC"),
         fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C2841440", jlc="e", desc="pad line TVS",
         sch=(152, 232), pcb=(39.6, 47.5, 0),
         pins={"1": "HI2", "2": "S2", "3": GND}),

    # ---- Level shifter + WS2812B chain ------------------------------------
    dict(ref="U5", value="SN74AHCT1G125", sym=("74xGxx", "74LVC1G125"),
         fp="Package_TO_SOT_SMD:SOT-23-5",
         lcsc="C7484", jlc="e", desc="LED data level shifter, /OE hard to GND",
         sch=(205, 205), pcb=(54, 6, 0),
         pins={"1": GND, "2": "LED_DATA_3V3", "3": GND, "4": "LED_DATA_5V", "5": V5}),
    dict(ref="C8", value="100n", sym=("Device", "C"), fp="Capacitor_SMD:C_0603_1608Metric",
         lcsc="C14663", jlc="b", desc="U5 VCC",
         sch=(193, 214), pcb=(50.5, 6, 90), pins={"1": V5, "2": GND}),
    dict(ref="R14", value="33R", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C23140", jlc="b", desc="LED data series",
         sch=(222, 205), pcb=(58, 4.5, 0), pins={"1": "LED_DATA_5V", "2": "LED_D1"}),
    dict(ref="C20", value="47u", sym=("Device", "C"), fp="Capacitor_SMD:C_1206_3216Metric",
         lcsc="C96123", jlc="e", desc="5V bulk near LEDs",
         sch=(240, 214), pcb=(28.5, 15.7, 90), pins={"1": V5, "2": GND}),
    dict(ref="C21", value="47u", sym=("Device", "C"), fp="Capacitor_SMD:C_1206_3216Metric",
         lcsc="C96123", jlc="e", desc="5V bulk near LEDs",
         sch=(252, 214), pcb=(12.5, 15.7, 90), pins={"1": V5, "2": GND}),
]

# WS2812B chain D1..D8 (D1 nearest the ESP32 / right end, 8 mm pitch)
_led_x = [61, 53, 45, 37, 29, 21, 13, 5]  # y=10.5
for _i in range(8):
    _din = "LED_D1" if _i == 0 else f"LED_C{_i}"
    _dout = "NC" if _i == 7 else f"LED_C{_i+1}"
    COMPONENTS.append(dict(
        ref=f"D{_i+1}", value="WS2812B", sym=("LED", "WS2812B"),
        fp="LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm",
        lcsc="C2761795", jlc="e", desc="HP pixel",
        sch=(40 + _i * 32, 285), pcb=(_led_x[_i], 10.5, 0),
        pins={"1": V5, "3": GND, "4": _din, "2": _dout}))
    _cap_pcb = {0: (64.5, 14.3, 0), 1: (52.5, 14.3, 0), 2: (48, 14.3, 0)}.get(
        _i, (_led_x[_i] + 3.5, 15.2, 90))
    COMPONENTS.append(dict(
        ref=f"C{9+_i}", value="100n", sym=("Device", "C"),
        fp="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", jlc="b", desc="WS2812 VDD",
        sch=(40 + _i * 32, 302), pcb=_cap_pcb,
        pins={"1": V5, "2": GND}))

COMPONENTS += [
    # ---- Buzzer -----------------------------------------------------------
    dict(ref="R13", value="22R", sym=("Device", "R"), fp="Resistor_SMD:R_0805_2012Metric",
         lcsc="C17561", jlc="b", desc="buzzer series",
         sch=(40, 340), pcb=(36.5, 17, 0), pins={"1": V33, "2": "BZ_HI"}),
    dict(ref="BZ1", value="MLT-8530", sym=("Device", "Buzzer"), fp="hitscan-v2:Buzzer_MLT-8530",
         lcsc="C94599", jlc="b", desc="passive magnetic transducer",
         sch=(56, 340), pcb=(44, 21.5, 0), pins={"1": "BZ_HI", "2": "BZ_DRV"}),
    dict(ref="D_FLY1", value="1N4148W", sym=("Device", "D"), fp="Diode_SMD:D_SOD-123",
         lcsc="C81598", jlc="b", desc="buzzer flyback",
         sch=(56, 356), pcb=(37.9, 21.5, 90), pins={"1": "BZ_HI", "2": "BZ_DRV"}),
    dict(ref="Q3", value="S8050", sym=("Transistor_BJT", "Q_NPN_BEC"), fp="Package_TO_SOT_SMD:SOT-23",
         lcsc="C2146", jlc="b", desc="buzzer driver",
         sch=(72, 348), pcb=(36, 29, 270),
         pins={"1": "Q3B", "2": GND, "3": "BZ_DRV"}),
    dict(ref="R12", value="470R", sym=("Device", "R"), fp="Resistor_SMD:R_0603_1608Metric",
         lcsc="C23179", jlc="b", desc="Q3 base",
         sch=(88, 348), pcb=(36, 32.5, 0), pins={"1": "BUZZ", "2": "Q3B"}),

    # ---- Debug pads (DNP) --------------------------------------------------
    dict(ref="J6", value="DEBUG", sym=("Connector", "Conn_01x06_Pin"),
         fp="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
         lcsc="", jlc="", desc="debug pads, DNP",
         sch=(130, 340), pcb=(9.65, 45.7, 90), dnp=True,
         pins={"1": V33, "2": GND, "3": "TXD0", "4": "RXD0", "5": "EN", "6": "IO0"}),

    # ---- Mounting holes -----------------------------------------------------
    dict(ref="H1", value="M3", sym=("Mechanical", "MountingHole_Pad"),
         fp="MountingHole:MountingHole_3.2mm_M3_Pad", lcsc="", jlc="",
         desc="mounting hole", sch=(170, 340), pcb=(4, 4, 0), pins={"1": GND}),
    dict(ref="H2", value="M3", sym=("Mechanical", "MountingHole_Pad"),
         fp="MountingHole:MountingHole_3.2mm_M3_Pad", lcsc="", jlc="",
         desc="mounting hole", sch=(178, 340), pcb=(68, 4, 0), pins={"1": GND}),
    dict(ref="H3", value="M3", sym=("Mechanical", "MountingHole_Pad"),
         fp="MountingHole:MountingHole_3.2mm_M3_Pad", lcsc="", jlc="",
         desc="mounting hole", sch=(186, 340), pcb=(4, 48, 0), pins={"1": GND}),
    dict(ref="H4", value="M3", sym=("Mechanical", "MountingHole_Pad"),
         fp="MountingHole:MountingHole_3.2mm_M3_Pad", lcsc="", jlc="",
         desc="mounting hole", sch=(194, 340), pcb=(68, 48, 0), pins={"1": GND}),
]

# PWR_FLAG anchors (schematic only)
PWR_FLAGS = [(GND, (300, 40)), (V5, (310, 40)), (VBUS, (330, 40))]  # +3V3 is driven by U2 VO

BOARD_W = 72.0
BOARD_H = 52.0
CORNER_R = 3.0

# antenna keepout: strip at the right board edge under the module RF end,
# both copper layers, no tracks / no pours (the antenna itself overhangs).
ANT_KEEPOUT = (66.5, 14.0, 72.0, 36.0)  # x1,y1,x2,y2

NET_CLASSES = {
    "Power": dict(nets=[V5, VBUS, V33, GND, "BZ_HI", "BZ_DRV"], track=0.5, clearance=0.2),
    "LedChain": dict(nets=["LED_D1"] + [f"LED_C{i}" for i in range(1, 8)] +
                          ["LED_DATA_5V"], track=0.5, clearance=0.2),
    "Default": dict(nets=[], track=0.3, clearance=0.2),
}


def all_nets():
    nets = set()
    for c in COMPONENTS:
        for net in c["pins"].values():
            if net != "NC":
                nets.add(net)
    return sorted(nets)


def bom_lines():
    """Group by (value, fp, lcsc) -> JLC BOM lines. DNP/no-part excluded."""
    groups = {}
    for c in COMPONENTS:
        if not c["lcsc"] or c.get("dnp"):
            continue
        key = (c["value"], c["fp"], c["lcsc"], c["jlc"])
        groups.setdefault(key, []).append(c["ref"])
    return groups
