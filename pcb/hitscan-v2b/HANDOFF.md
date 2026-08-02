# Hitscan v2b — where things stand

Read in this order: `SPEC.md` (design intent), `NOTES.md` (what was built,
deviations, checks), `ORDERING.md` (fab flow). `fab/` holds the exact
files uploaded to JLCPCB (`hitscan-v2b-gerbers.zip`, `bom.csv`, `cpl.csv`).

Status: 5 assembled boards ordered from JLCPCB (2026-07-30) with
"Confirm Parts Placement" on — approve JLC's placement image before they
solder (check WS2812B D1–D8 pin-1 orientation).

Still to do before vests: buy 5 matching 38-pin ESP32 dev boards
(0.9" row spacing, GND at left pin 2); confirm power-bank thickness and
print `box/skid.py`; on arrival flash `./flash.sh vest-v2-cal`, seat
22 Ω / 100 Ω axials in the sockets, wire the pads, retune HIT_THRESHOLD.

Visual explainers (Claude artifacts, share via their Share menu):
- v2b annotated render: https://claude.ai/code/artifact/ea0f58f7-706d-4e34-8cb6-174fc63f1102
- v2a (integrated module) render + Pelican fit: https://claude.ai/code/artifact/885beb65-42e7-40d3-9f84-6837a195fca5
