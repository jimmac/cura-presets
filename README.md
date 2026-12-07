# Cura presets — Creality K1 + Hyper PLA

User-folder presets for UltiMaker Cura 5.14 (flatpak), configured for a
**Creality K1** (220 × 220 × 250 mm, direct drive, Klipper-based firmware)
printing **Creality Hyper PLA** at high speed.

## Contents

| Path | What it is |
|---|---|
| `materials/creality_hyper_pla.xml.fdm_material` | Hyper PLA material family (base) |
| `materials/creality_hyper_pla_175.xml.fdm_material` | Hyper PLA 1.75 mm variant — 220 °C / 50 °C, density 1.24 g/cm³ |
| `quality_changes/k1_hyper_pla_0.2.inst.cfg` | "K1 Hyper PLA 0.2" quality profile: 0.2 mm layers, 250 mm/s print/walls/infill, 150 mm/s outer wall, 100 mm/s top/bottom, 40 mm/s first layer, 250 mm/s travel, retraction 0.8 mm @ 40 mm/s, max flow 20 mm³/s — kept as the base quality under the High Speed change |
| `quality_changes/k1_hyper_pla_highspeed.inst.cfg` | "K1 Hyper PLA High Speed" quality change — the current default quality (demo-class speeds and a 5 s minimum layer time, see below) |
| `machine_instances/Creality+K1.global.cfg` | "Creality K1" machine instance (based on the bundled `creality_k1max` definition), with the High Speed quality change as its default quality change |
| `definition_changes/Creality+K1_settings.inst.cfg` | Machine overrides: bed 220 × 220 × 250, 500 mm/s XY feed limits |
| `definition_changes/creality_k1max_extruder_0+%232_settings.inst.cfg` | Empty per-extruder definition-changes container. Cura rewrites the extruder train file on exit referencing this id (it never writes the file itself), so it must exist |
| `extruders/creality_k1max_extruder_0+%232.extruder.cfg` | Extruder train wiring: Hyper PLA material + K1 Hyper PLA High Speed quality change as defaults |
| `cura_plugins/K1OutputDevice/` | Optional Cura plugin: adds **Upload to K1** / **Print on K1** to the post-slice output-device dropdown |

### Tools

| Path | What it does |
|---|---|
| `tools/k1thumb.py` | Renders a 96×96 toolpath preview and prepends it as a Creality `; png begin` block |
| `tools/k1upload.sh` | Embeds the thumbnail, then uploads over the printer's HTTP API (`POST /upload/<name>`) |
| `tools/k1send.py` | Lists files on the printer or starts a print over the CrealityOS websocket (port 9999) |
| `tools/k1watch.py` | Follows print progress over the same websocket |
| `tools/k1san.py` | Strips dangerous mid-print `M104` lines (K1 aborts below 170 °C, key 2111) |

## Install

Copy the files into the Cura user data folder, keeping the directory layout:

```
~/.var/app/com.ultimaker.cura/data/cura/5.14/   (flatpak)
```

Restart Cura. The machine "Creality K1" should appear as the active machine
with the Hyper PLA material and the "K1 Hyper PLA High Speed" quality preselected.

To enable direct uploads from the post-slice button, copy the plugin as well and
create its tiny config:

```
cp -r cura_plugins/K1OutputDevice \
      ~/.var/app/com.ultimaker.cura/data/cura/5.14/plugins/
cat > ~/.var/app/com.ultimaker.cura/data/cura/5.14/k1_printer.json <<'EOF'
{"host": "192.168.3.149", "port": 80, "ws_port": 9999, "name": "Creality K1"}
EOF
```

Restart Cura again. The output dropdown will then offer **Upload to K1** and
**Print on K1** next to **Save to Disk**. The host can also be overridden with
`K1_HOST`, `K1_PORT`, `K1_WS_PORT`, or `K1_CONFIG`.

## Print workflow

1. Open the model in Cura, pick the **K1 Hyper PLA High Speed** quality, and slice.
   Do **not** slice from the command line with `-s` overrides — that channel scales
   extrusion to 37.5 % on this setup. The GUI writes correct absolute E values.
2. Save/upload the gcode:
   - With the plugin: choose **Upload to K1** (upload only, start from the LCD) or
     **Print on K1** (upload and start) in the output dropdown after slicing.
   - Without the plugin: save the gcode locally, then use `tools/k1upload.sh`,
     which embeds the Creality thumbnail before POSTing it to the printer.
     A plain HTTP upload does not need Cura's network plugin, OctoPrint, or a
     USB stick.

   ```
   tools/k1upload.sh 192.168.3.149 ~/Fast_Benchy.gcode
   ```
3. Start or follow the print:
   - From the LCD (so you can see the preview), or
   - From a shell:

   ```
   tools/k1send.py 192.168.3.149 list                 # list files
   tools/k1send.py 192.168.3.149 print <name> 60      # print, watch 60 s
   tools/k1watch.py 192.168.3.149 1800                # follow progress
   ```

   `k1send.py`/`k1watch.py` speak the CrealityOS websocket on port 9999. The
   Cura plugin uses the same two APIs (HTTP upload + websocket print start).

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
| `K1 Hyper PLA High Speed` | settings stolen from Creality Print's `Hyper PLA @Creality K1 0.4 nozzle` filament + `0.20mm Standard @Creality K1 0.4 nozzle` process profiles | high-speed Hyper PLA: walls 300 / outer 200 / infill 270 / top 200 / travel 500, accel 20000 (travel 10000), max flow 23, retraction 0.8 @ 40, fan 100 % from layer 1, min layer time 5 s |

Notes:

- Creality's Hyper PLA profile also carries `filament_flow_ratio = 0.95`; Cura has no
  global flow-ratio key and the validated print ran at Cura's default 100 % flow with
  good quality, so the 0.95 was not ported. Revisit if surface quality regresses.
- The old `k1_hyper_pla_0.2` profile (first-speed port, 250 mm/s walls) is superseded by
  `K1 Hyper PLA High Speed` but kept in the quality slot underneath it: High Speed is a
  `quality_changes` profile wired into the qualityChanges slot of both the machine instance
  and the extruder train (how Cura's GUI wires a selected custom quality), while
  `k1_hyper_pla_0.2` stays in the quality slot and still supplies `speed_print = 250`,
  which High Speed does not define.
- Quality-change profiles are only discovered when their `definition` matches the machine's
  `quality_definition` (`creality_base` for K1 machines) — not the machine definition itself
  (`creality_k1max`), so `k1_hyper_pla_highspeed.inst.cfg` must say `definition = creality_base`.
- Cura purges `quality_changes` containers whose *name* occurs only once (see
  `CuraContainerRegistry._cleanUpInvalidQualityChanges`) — a valid quality profile is a
  name group: a global member (`creality_base`, no `position`) plus a per-extruder member
  (`creality_k1max`, `position = 0`, empty values) under the same name, like the
  `k1_pla_standard*` pair. `k1_hyper_pla_highspeed_extruder0.inst.cfg` exists only for that.
- The High Speed container is wired into the qualityChanges slot of *both* stacks: per-extruder
  settings (speeds etc.) resolve on the extruder stack, so the values must be reachable there.
- Validated operational facts: slice through the Cura GUI (the CLI `-s` channel scales
  all extrusion to 37.5 % on any override); the K1 aborts (key:2111) on any mid-print
  `M104` setpoint below 170 °C, evaluated at parse time.

## Thumbnails (2026-12-07)

The K1 LCD/UI shows an embedded thumbnail only with Creality's own convention:

```
; png begin 96*96 <byte-length>
; <base64, 78 chars per line>
; png end
```

The firmware extracts it on upload into `/downloads/humbnail/<name>.gcode.png`,
which is what the file list and the print screen show. Without such a block the
printer serves its built-in placeholder (`defData/file_icon.png`, 96×96).
Cura-style (`; thumbnail begin`) and Marlin-style (`; thumbnail_begin`) blocks are
ignored by the printer.

- `tools/k1thumb.py` renders a 96×96 toolpath preview and embeds it;
  `tools/k1upload.sh` runs that automatically before uploading.
- The Cura output plugin (`cura_plugins/K1OutputDevice`) renders the build plate at
  96×96 with Cura's own `Snapshot` and prepends the Creality block on every
  upload, so files sent from Cura keep their preview.
- The machine instance also carries Cura's own `CreateThumbnail` post-processing
  script at 300×300 (`post_processing_scripts` in
  `machine_instances/Creality+K1.global.cfg`). That block is in the Marlin
  convention, so it is **not** used by the K1 — it only gives Cura's local file
  dialog a preview and adds the post-processing badge in the slice dialog.
- The **large preview** screen on the LCD still shows the generic
  `defData/file_preview.png` (300×300) for Cura-sliced files. Embedding a second
  `; png begin 300*300` block (Creality convention) next to the 96×96 one did not
  populate it, and the printer exposes no per-file large-preview URL under
  `/downloads/original/`. Treat this as an open item; the print itself and the
  small preview are unaffected.

## Speed: the 10 s minimum-layer-time trap (2026-12-07)

The first High Speed slice still estimated 36 min because Cura's default
`cool_min_layer_time = 10` forces a 10 s floor on every layer — 192 layers × 10 s
is already 32 min, no matter how fast the moves are. The profile now sets:

```
cool_min_layer_time = 5
cool_min_layer_time_overhang = 5
```

Re-sliced, the same benchy models at ~17.5 min of toolpath (Cura header 24 min,
printer estimate 2163 s) with 4.00 m of filament. That is the difference between
"High Speed selected" and actually printing at demo-class speed. If a future
profile feels inexplicably slow, check these two values before touching speeds.

## High-speed preset bumped to demo class (2026-12-07)

`K1 Hyper PLA High Speed` now uses 0.25 mm layers (0.2 mm first layer) and
20000 mm/s² acceleration, matching the factory demo benchy stored on the printer
(192 layers @ 0.25, extrusion median 150 mm/s, ~10 min actual vs Creality's own
16.7 min estimate). The 2026-12-07 re-slice of `3DBenchy.stl` with this profile
has the same 192 × 0.25 mm layer scheme and models at ~17.5 min / 4.00 m of
filament. Reminder: Cura's time estimates for this machine are pessimistic (the
validated 47-min slice was estimated at 88 min) — judge speed by the printer-side
clock, not Cura's.
