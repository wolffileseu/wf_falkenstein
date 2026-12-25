# wf_falkenstein

**Operation: Uplink — Datacenter Raid** · an objective map for Wolfenstein: Enemy Territory / ET: Legacy, made for the Wolffiles.eu community.

Allies raid a datacenter compound at night, fight their way through the building and transmit the stolen archive from the rooftop uplink. Axis defends.

- Map source is generated: `generators/` (Python) → `src/maps/wf_falkenstein.map`
- Models are built with Blender scripts in `blender/`
- Build, test and packaging scripts are in `tools/`
- Design documents are in `docs/`, the original sketches in `referenzen/`
- Third-party assets and their authors are listed in `CREDITS.md`

Status and open points: see `STATUS.md`.

## Build

1. Run `tools/setup.ps1` once. It installs the toolchain into `_tools/` (not part of the repository).
2. Run `tools/build.ps1` for a preview build or `tools/build.ps1 -Final` for a release build.
3. Run `tools/pack.ps1` to create the pk3 in `dist/`.

The original game assets (`pak0.pk3` etc.) are not included and are never committed.
