---
name: verify
description: Build-and-check recipe for this repo's two deliverable surfaces — the generated KiCad PCB projects under pcb/hitscan-v2*/ and the ESP32 firmware envs in platformio.ini.
---

# Verifying changes in this repo

## PCB generator pipeline (pcb/hitscan-v2b/, same shape as pcb/hitscan-v2/)

The deliverable IS the generated files; the surface is the gen pipeline plus
kicad-cli's ERC/DRC verdicts and the 3D renders.

Toolchain (fresh containers lack it — full rebuild recipe lives in
pcb/hitscan-v2b/NOTES.md "Toolchain" and the session memory):
KiCad 9.0.3 extracted to /opt/q with the `/opt/q/run` loader wrapper,
freerouting-1.9.0.jar in /opt/q, Xvfb installed.

Drive it end-to-end (from the board directory, e.g. pcb/hitscan-v2b/):

```bash
/opt/q/run python3.13 gen/gen_sch.py
/opt/q/run kicad-cli sch erc --severity-all --format report -o /tmp/erc.txt <name>.kicad_sch
/opt/q/run python3.13 gen/gen_pcb.py      # asserts socket geometry, exports DSN
# routing is frozen: reuse the committed <name>.ses; only rerun freerouting
# if placement changed:
#   xvfb-run -a java -jar /opt/q/freerouting-1.9.0.jar -de <name>.dsn -do <name>.ses -mp 100
/opt/q/run python3.13 gen/finish_pcb.py   # hand-finish + GND stitch + fill; prints DRC
/opt/q/run kicad-cli pcb drc --severity-error --format report -o /tmp/drc.txt <name>.kicad_pcb
/opt/q/run kicad-cli pcb render --side top -o renders/top.png <name>.kicad_pcb
```

Pass = ERC 0/0, DRC "0 violations / 0 unconnected", renders look like the
committed ones, and gen_pcb's asserts (socket spacing 22.86/25.40 mm,
courtyard overlaps 0, no ZONE VIOLATION lines) stay quiet. finish_pcb's
mid-run "final unconnected: 1" is normal (a GND island the island pass
then ties); only the post-island line must be 0/0.

Gotchas: rerunning finish_pcb on an already-finished board double-imports
the .ses — always rerun gen_pcb first. kicad-cli needs the *.kiface files
symlinked into /opt/q/usr/lib/x86_64-linux-gnu/.

## Firmware

`pio run -e vest-v2 -e vest-v2-cal` — but NOT against the repo tree
directly; copy firmware/ + platformio.ini to a scratch dir first. The
PlatformIO registry and codeload.github.com are blocked in this
environment: use the pioarduino platform zip, hand-install tool-scons from
the PyPI SCons wheel (needs a .piopm manifest), git-clone FastLED/MFRC522/
Adafruit-PN532/Adafruit_BusIO into the scratch project's lib/ and drop
lib_deps, and `pip install rich_click` for esptool. Details in
pcb/hitscan-v2b/NOTES.md.

## Rev B additions (pcb/hitscan-v2b/)

- `gen/gen_fab.py` reads the finished board with pcbnew (no
  `kicad-cli pcb export pos` step): THT parts at pad centroid, WS2812B +180°.
  Diff `fab/bom.csv` / `fab/cpl.csv` against `fab/revA-as-ordered/` after
  every regeneration — only BZ1 and the rev B parts may differ.
- `gen/bz1_closeup.py` draws `renders/bz1-closeup.png` (PIL from the
  questing python3-pil package).
- The kiface files live in `/opt/q/usr/lib/kicad/`; symlink them into
  `/opt/q/usr/lib/x86_64-linux-gnu/` and `ln -s /opt/q/usr/share/kicad
  /usr/share/kicad` for the api schema.
- The frozen `.ses` carries a placement section; `finish_pcb.py` re-applies
  design.py placement after importing it.
- JLC stock/basic-extended: jlcpcb.com/partdetail pages and the part-search
  POST API answered from this container on 2026-08-31 (see NOTES.md rev B).
