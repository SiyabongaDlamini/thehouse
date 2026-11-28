# THE HOUSE — Interactive 3D Investor Sanctuary Website

A self-contained, zero-build-step interactive WebGL experience of **THE HOUSE** ready to upload directly to any static web host and share with investors.

## Contents
- `index.html` — Entry page with Founding Access Gate, Spatial Zone HUD, and Investor Memorandum drawer
- `styles.css` — Luxury dark-gold editorial styling (desktop & mobile responsive)
- `app.js` — Real-time Three.js WebGL engine with PBR Sky/PMREM reflections, GLSL wave & ripple water, 3,800+ Newtonian fountain droplets, GPU-instanced 3D botanical foliage & grass, animated bronze doors, and Orbit / First-Person Walk / Guided Tour controls
- `assets/the_house.glb` — Draco-compressed 3D architectural estate (`3.7 MB`) with embedded seamless WebP PBR textures and all 5 interior rooms
- `assets/scene_manifest.json` — Exact world coordinates for trees, hedges, lawns, water basins, and fountains

## 1-Click Deployment Options
Because this folder is 100% static HTML/CSS/JS + `.glb`, you can deploy it in seconds:
1. **Netlify Drop**: Drag and drop the `web/` folder onto https://app.netlify.com/drop
2. **Vercel**: Run `npx vercel web` from the project root
3. **Cloudflare Pages**: Upload the `web/` folder directly in the Cloudflare Pages dashboard
4. **Local Preview**: Run `python3 -m http.server 8765 --directory web` and open `http://localhost:8765`
