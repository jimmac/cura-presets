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
