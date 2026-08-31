# Hitscan v2b — where things stand

Read in this order: `SPEC.md` (design intent), `NOTES.md` (what was built,
deviations, checks — the "Rev B (2026-08)" section at the end is the
current state), `ORDERING.md` (fab flow), `VERIFY-BEFORE-ORDERING.md` (the
jlcpcb.com tick-list). `fab/` holds the rev B upload set
(`hitscan-v2b-revB-gerbers.zip`, `bom.csv`, `cpl.csv`); the cancelled rev A
upload set is preserved under `fab/revA-as-ordered/` for diffing only.

Status: **rev B ready to order.** Rev A (JLC order SMT026073160442,
2026-07-30) was cancelled/refunded at JLC's engineering review — the
buzzer footprint had two pads, the real MLT-8530 has four. Rev B fixes
the buzzer land pattern, bakes the rev A CPL/BOM hand-fixes into the
generators, adds a Q3 base pull-down and a firmware-switched power-bank
keep-alive load (P23), and adds polarity silk for every polarised part.
Upload the three rev B files with "Confirm Parts Placement" on and walk
`VERIFY-BEFORE-ORDERING.md`; approve JLC's placement image before they
solder.

Still to do before vests: buy 5 matching 38-pin ESP32 dev boards
(0.9" row spacing, GND at left pin 2); confirm power-bank thickness and
print `box/skid.py`; on arrival flash `./flash.sh vest-v2-cal`, seat
22 Ω / 100 Ω axials in the sockets, wire the pads, retune HIT_THRESHOLD.
If the power bank still sleeps between hits, enable the keep-alive pulse
(`KEEPALIVE_ON_MS`, see `SPEC.md` §7) and reflash.

Visual explainers (Claude artifacts, share via their Share menu):
- v2b annotated render: https://claude.ai/code/artifact/ea0f58f7-706d-4e34-8cb6-174fc63f1102
- v2a (integrated module) render + Pelican fit: https://claude.ai/code/artifact/885beb65-42e7-40d3-9f84-6837a195fca5
