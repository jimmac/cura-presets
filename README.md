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

## Presets (2026-12-07)

| Quality change | Source | Use |
|---|---|---|
| `K1 PLA Standard` (+ extruder variant) | validated slice `~/CK1_3DBenchy.gcode` ( Cura GUI, standard quality, 20 % infill) | slow-but-clean reference recipe; printed a flawless 47 min benchy |
| `K1 Hyper PLA High Speed` | settings stolen from Creality Print's `Hyper PLA @Creality K1 0.4 nozzle` filament + `0.20mm Standard @Creality K1 0.4 nozzle` process profiles | high-speed Hyper PLA: walls 300 / outer 200 / infill 270 / top 200 / travel 500, accel 10000, max flow 23, retraction 0.8 @ 40, fan 100 % from layer 1 |

Notes:

- Creality's Hyper PLA profile also carries `filament_flow_ratio = 0.95`; Cura has no
  global flow-ratio key and the validated print ran at Cura's default 100 % flow with
  good quality, so the 0.95 was not ported. Revisit if surface quality regresses.
- The old `k1_hyper_pla_0.2` profile (first-speed port, 250 mm/s walls) is superseded by
  `K1 Hyper PLA High Speed` but kept for history.
- Validated operational facts: slice through the Cura GUI (the CLI `-s` channel scales
  all extrusion to 37.5 % on any override); the K1 aborts (key:2111) on any mid-print
  `M104` setpoint below 170 °C, evaluated at parse time.

## Thumbnails (solved 2026-12-07)

The K1 LCD/UI shows an embedded thumbnail only with Creality's own convention:

```
; png begin 96*96 <byte-length>
; <base64, 78 chars per line>
; png end
```

The firmware extracts it on upload into `/downloads/humbnail/<name>.png`; without
such a block it serves a built-in placeholder. Cura-style (`; thumbnail begin`) and
Marlin-style (`; thumbnail_begin`) blocks are ignored by the printer.
`tools/k1thumb.py` renders a 96×96 toolpath preview and embeds it;
`tools/k1upload.sh` runs that automatically before uploading.

## High-speed preset bumped to demo class (2026-12-07)

`K1 Hyper PLA High Speed` now uses 0.25 mm layers (0.2 mm first layer) and
20000 mm/s² acceleration, matching the factory demo benchy on the printer's
storage (192 layers @ 0.25, extrusion median 150 mm/s, ~10 min actual vs
Creality's own 16.7 min estimate). Reminder: Cura's time estimates for this
machine are pessimistic (the validated 47-min slice was estimated at 88 min) —
judge speed by the printer-side clock, not Cura's.
