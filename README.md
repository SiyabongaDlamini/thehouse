# thehouse

**THE HOUSE** — *One House. One Society. Unlimited Possibilities.*

Interactive photorealistic 3D architectural sanctuary & investor walkthrough built in Blender 4.5 and Three.js WebGL, ready for zero-config deployment on **Vercel**.

## Features
- **Complete Exterior & 5-Zone Interior Sanctuary**: Grand Estate Gates, Porte-Cochère, Double-Height Main Hall, Fireside Private Lounge, East Investor Room (with live Pre-Seed Memorandum briefing display), West Innovation & Collaboration Suite (with volumetric stage & deal-flow masterplan), and Sunken Courtyard Reflecting Pool.
- **Full Interactive Investor Controls**:
  - **Orbit / Drone Mode**: 360° orbit, zoom, and pan across every room and exterior.
  - **First-Person Walk Mode**: `WASD` / Arrow keys + drag to look, `Shift` fast walk, multi-level floor switcher (`-3.8m` / `0m` / `+4.6m`), and mobile touch pad.
  - **Guided Auto-Tour**: Smooth slow architectural flythrough across all zones.
  - **Environment Controls**: Golden Hour / Twilight / Daylight lighting moods, interactive opening bronze doors (`O`), real-time GLSL wave & ripple water with 3,800+ Newtonian ballistic fountain droplets (`F`), GPU-instanced botanical oak foliage & grass, and an Investor Brief drawer.

## Deploy on Vercel
Import this repository in [Vercel](https://vercel.com/new) — `vercel.json` automatically serves the `web/` directory with zero build step required.

## Local Preview
```bash
python3 -m http.server 8765 --directory web
```
Then open `http://localhost:8765`.
