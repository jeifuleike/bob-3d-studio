# bob-3d-studio

Procedural 3D modeling & GPU path-traced rendering gallery built with [bob](https://github.com/Bndrwe/bob) (`.pipe` scripts) and CC0 PBR/HDRI assets from [Poly Haven](https://polyhaven.com/).

## Gallery

### 01 · Museum Vitrine — Ancient Patinated Bronze Octagonal Pavilion
> [`scenes/01-bronze-pavilion/`](scenes/01-bronze-pavilion/) · 3D Model: [`museum_vitrine_bronze_pavilion.glb`](scenes/01-bronze-pavilion/models/museum_vitrine_bronze_pavilion.glb)

| Gallery Hero (4mm glass vitrine) | Roof, Wadang & Plaque Macro | Lotus Sumeru Base & Boshan Censer |
| :---: | :---: | :---: |
| ![Hero](scenes/01-bronze-pavilion/renders/hero.png) | ![Macro](scenes/01-bronze-pavilion/renders/macro.png) | ![Base](scenes/01-bronze-pavilion/renders/base.png) |

### 02 · Polychrome & Jade Octagonal Pavilion Waterscape
> [`scenes/02-jade-pavilion/`](scenes/02-jade-pavilion/) · 3D Model: [`jade_pavilion_color.glb`](scenes/02-jade-pavilion/models/jade_pavilion_color.glb)

| Polychrome Waterscape Hero | Bridge, Lotus & Koi Close-Up | Carved Jade Variant (`style=1`) |
| :---: | :---: | :---: |
| ![Hero](scenes/02-jade-pavilion/renders/hero.png) | ![Bridge](scenes/02-jade-pavilion/renders/bridge.png) | ![Jade](scenes/02-jade-pavilion/renders/jade_variant.png) |

### 03 · Winter Whale Chibi — Collector Figure Showcase (Hybrid AI Mesh + Bob-Pipe Studio)
> [`scenes/03-whale-chibi/`](scenes/03-whale-chibi/)

| 360° Turntable | Studio Hero | Face & Hair Macro | Glass Cloche Display |
| :---: | :---: | :---: | :---: |
| ![Turntable](scenes/03-whale-chibi/renders/turntable.gif) | ![Hero](scenes/03-whale-chibi/renders/hero.png) | ![Closeup](scenes/03-whale-chibi/renders/closeup.png) | ![Dome](scenes/03-whale-chibi/renders/dome.png) |

## Repository Layout

```text
bob-3d-studio/
├── assets/textures/          # CC0 2K HDRI & PBR maps (gitignored; fetched via script)
├── scripts/
│   ├── fetch-textures.ps1    # Download Poly Haven CC0 HDRI & PBR textures
│   └── render.ps1            # Check geometry, render preview/HD/GIF, or export GLB
└── scenes/
    ├── 01-bronze-pavilion/   # Museum vitrine patinated bronze pavilion (scene.pipe, renders/, models/)
    ├── 02-jade-pavilion/     # Polychrome & carved jade waterscape pavilion (scene.pipe, renders/, models/)
    └── 03-whale-chibi/       # Hybrid AI-sculpted collector figure + Bob-Pipe snow-wave stand & glass dome
```

## Quick Start

1. Install [bob](https://github.com/Bndrwe/bob) and add `bob.exe` to `PATH` (or set `$env:BOB_BIN`).
2. Download the CC0 2K textures & studio HDRI (needed for `01-bronze-pavilion`):
   ```powershell
   .\scripts\fetch-textures.ps1
   ```
3. Run geometry check, render, or export `.glb`:
   ```powershell
   # Watertight & geometry check
   .\scripts\render.ps1 -Scene 01-bronze-pavilion -Mode check
   .\scripts\render.ps1 -Scene 02-jade-pavilion -Mode check

   # Preview / HD render
   .\scripts\render.ps1 -Scene 01-bronze-pavilion -Mode preview -Cam 0
   .\scripts\render.ps1 -Scene 01-bronze-pavilion -Mode hd -Cam 1

   # Export 3D model (.glb) or 360 turntable (.gif)
   .\scripts\render.ps1 -Scene 01-bronze-pavilion -Mode glb
   .\scripts\render.ps1 -Scene 01-bronze-pavilion -Mode gif -Cam 3
   ```
