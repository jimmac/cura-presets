# Cura presets — Creality K1 + Hyper PLA

User-folder presets for UltiMaker Cura 5.14 (flatpak), configured for a
**Creality K1** (220 × 220 × 250 mm, direct drive, Klipper-based firmware)
printing **Creality Hyper PLA** at high speed.

## Contents

| Path | What it is |
|---|---|
| `materials/creality_hyper_pla.xml.fdm_material` | Hyper PLA material family (base) |
| `materials/creality_hyper_pla_175.xml.fdm_material` | Hyper PLA 1.75 mm variant — 220 °C / 50 °C, density 1.24 g/cm³ |
| `quality_changes/k1_hyper_pla_0.2.inst.cfg` | "K1 Hyper PLA 0.2" quality profile: 0.2 mm layers, 250 mm/s print/walls/infill, 150 mm/s outer wall, 100 mm/s top/bottom, 40 mm/s first layer, 250 mm/s travel, retraction 0.8 mm @ 40 mm/s, max flow 20 mm³/s |
| `machine_instances/Creality+K1.global.cfg` | "Creality K1" machine instance (based on the bundled `creality_k1max` definition) |
| `definition_changes/Creality+K1_settings.inst.cfg` | Machine overrides: bed 220 × 220 × 250, 500 mm/s XY feed limits |
| `extruders/creality_k1max_extruder_0+%232.extruder.cfg` | Extruder train wiring: Hyper PLA material + K1 Hyper PLA 0.2 quality as defaults |

## Install

Copy the files into the Cura user data folder, keeping the directory layout:

```
~/.var/app/com.ultimaker.cura/data/cura/5.14/   (flatpak)
```

Restart Cura. The machine "Creality K1" should appear as the active machine
with the Hyper PLA material and the "K1 Hyper PLA 0.2" quality preselected.

## Notes

- The stock Cura catalog only ships a `creality_k1max` definition (300 × 300 × 300,
  800 mm/s); the K1 corrections live in the machine's definition changes above.
- Speeds are kept out of the machine definition on purpose: the quality profile is
  the single source of truth for slicing parameters.
- The K1 firmware's `START_PRINT` / `END_PRINT` macros come from the K1 Max
  definition's start/end gcode and work on the base K1.
- `definition_changes` overrides `machine_start_gcode`: the bundled K1 Max
  definition's start block contains `M140 S0` and `M104 S0` right before
  `START_PRINT` (targets dropped to 0 and only brought back by the macro).
  The override pre-heats explicitly and never lowers a target during startup.
- **K1 cold-extrusion protection (error `key:2111`)**: CrealityOS aborts any
  print that extrudes below 170 °C. Keep the nozzle target constant ≥ 170 °C
  for the whole print. WARNING: this Cura 5.14 flatpak build emits dynamic
  mid-print `M104` temperature changes (a staircase dipping to ~87 °C around
  layers 128–157 and ~5–11 °C near the end of a benchy slice), which is fatal
  on the K1. Until the engine behaviour is understood, strip mid-print `M104`
  commands from K1-bound slices with `tools/k1san.py`, or slice K1 jobs with
  a clean Cura build / Creality Print.

## Machine selection trap (wrong bed/nozzle recipe)

Two K1 machines are present in Cura:

| Machine | Material | Resulting recipe |
|---|---|---|
| bundled `Creality K1 Max` | empty material slot | Cura default fallback **210 °C / 60 °C** |
| this repo's `Creality K1` instance | Hyper PLA via extruder train | **220 °C / 50 °C** (Creality Print values) |

Always slice with **Creality K1**. On 2026-12-06 a benchy sliced against
K1 Max (empty material slot) printed Hyper PLA at 210/60 and failed to stick
to the bed. The K1 Max definition also carries the hostile start gcode
described above, which the `Creality K1` machine overrides.

## K1 printer-side facts (observed 2026-12-06)

- Error keys: `2111` = cold-extrusion guard (<170 °C); `2564` = heating
  watchdog ("extruder not heating as expected"); `3000` = generic abort that
  follows another error. A heater stall latched at ~191 °C and was cleared by
  a power cycle (latched controller state, not a dead cartridge).
- **Thumbnails are dead on this firmware**: `/downloads/humbnail/<name>`
  serves a built-in 96×96 placeholder for every known file (404 for unknown
  names). Embedded thumbnails (Cura base64 style and Marlin hex style) and
  companion PNG uploads are all ignored — no slicer-side change can put a
  real thumbnail on the LCD.
- Transfer API: `POST /upload/<name>` (multipart field `file`) puts a file
  into `/usr/data/printer_data/gcodes/`; a WebSocket on port 9999 speaks
  `{method: get|set, params: {...}}` with heartbeat
  `{ModeCode: "heart_beat", msg: ...}`. Starting a print is
  `{method: "set", params: {opGcodeFile: "printprt:<path>/<name>"}}`; the
  file list comes back as one `;`-separated string in `retGcodeFileInfo`.
  See `tools/k1send.py` and `tools/k1upload.sh`.

## Tools

| Script | Purpose |
|---|---|
| `tools/k1san.py in.gcode out.gcode` | strip mid-print `M104` commands, verify no sub-170 °C extrusion before `END_PRINT` |
| `tools/k1send.py HOST list` | list the printer's gcode files over the websocket |
| `tools/k1send.py HOST print NAME [secs]` | start a print by file name and watch status |
| `tools/k1watch.py HOST [secs]` | passive watcher: log status changes until the print completes, errors, or stalls |
| `tools/k1upload.sh HOST FILE` | upload a gcode to the printer over HTTP |
