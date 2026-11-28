"""Generate seamless high-resolution PBR texture maps & architectural display graphics for Blender + WebGL."""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/Users/siyabonga/Documents/thhouse/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def _tileable_fbm(size, octaves=(4, 8, 16, 32), weights=(0.45, 0.28, 0.17, 0.10), seed=42):
    """Fast periodic (100% seamlessly tileable) multi-octave value noise via FFT/trig grid."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    y = np.linspace(0, 1, size, endpoint=False)
    x = np.linspace(0, 1, size, endpoint=False)
    for freq, w in zip(octaves, weights):
        g = rng.random((freq, freq), dtype=np.float32)
        # Bilinear smooth periodic upsampling
        fx = (x * freq) % freq
        fy = (y * freq) % freq
        x0 = np.floor(fx).astype(np.int32)
        y0 = np.floor(fy).astype(np.int32)
        x1 = (x0 + 1) % freq
        y1 = (y0 + 1) % freq
        tx = fx - x0
        ty = fy - y0
        # Smoothstep
        sx = tx * tx * (3.0 - 2.0 * tx)
        sy = ty * ty * (3.0 - 2.0 * ty)
        c00 = g[np.ix_(y0, x0)]
        c10 = g[np.ix_(y0, x1)]
        c01 = g[np.ix_(y1, x0)]
        c11 = g[np.ix_(y1, x1)]
        top = c00 * (1.0 - sx[None, :]) + c10 * sx[None, :]
        bot = c01 * (1.0 - sx[None, :]) + c11 * sx[None, :]
        acc += w * (top * (1.0 - sy[:, None]) + bot * sy[:, None])
    acc = (acc - acc.min()) / max(1e-6, (acc.max() - acc.min()))
    return acc


def _height_to_normal(height, strength=2.2):
    """Convert periodic 2D heightfield [0..1] to tangent-space RGB normal map."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy
    nz = np.ones_like(height)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([
        (nx / norm) * 0.5 + 0.5,
        (ny / norm) * 0.5 + 0.5,
        (nz / norm) * 0.5 + 0.5,
    ], axis=-1)
    return (np.clip(rgb, 0.0, 1.0) * 255).astype(np.uint8)


def _save_rgb(arr, name):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(os.path.join(TEX_DIR, name), optimize=True)


def _save_gray(arr, name):
    Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), mode="L").save(os.path.join(TEX_DIR, name), optimize=True)


def gen_limestone_ashlar(size=512):
    """Warm French limestone ashlar running-bond masonry (represents 4m x 4m tile)."""
    rows, cols = 8, 4  # 0.5m row height, 1.0m block width
    rng = np.random.default_rng(11)
    macro = _tileable_fbm(size, (4, 8, 16, 32), (0.45, 0.30, 0.15, 0.10), seed=11)
    fine = _tileable_fbm(size, (16, 32, 64, 128), (0.35, 0.30, 0.20, 0.15), seed=12)

    yy, xx = np.mgrid[0:size, 0:size]
    row_f = (yy / size) * rows
    row_i = np.floor(row_f).astype(np.int32)
    row_frac = row_f - row_i

    col_f = ((xx / size) * cols + 0.5 * (row_i % 2)) % cols
    col_i = np.floor(col_f).astype(np.int32)
    col_frac = col_f - col_i

    # Per-block random warm limestone variation
    block_tone = rng.uniform(0.91, 1.05, size=(rows, cols))
    bt = block_tone[row_i, col_i]

    # Crisp recessed mortar joint mask
    mh = 0.022
    mv = 0.011
    in_h = np.minimum(row_frac, 1.0 - row_frac)
    in_v = np.minimum(col_frac, 1.0 - col_frac)
    m_h = np.clip(in_h / mh, 0.0, 1.0)
    m_v = np.clip(in_v / mv, 0.0, 1.0)
    stone_mask = np.minimum(m_h, m_v)

    base_col = np.array([224.0, 213.0, 194.0], dtype=np.float32)
    mortar_col = np.array([152.0, 142.0, 126.0], dtype=np.float32)

    mod = bt * (0.91 + 0.14 * macro) * (0.96 + 0.06 * fine)
    stone_rgb = base_col[None, None, :] * mod[:, :, None]
    rgb = mortar_col[None, None, :] * (1.0 - stone_mask[:, :, None]) + stone_rgb * stone_mask[:, :, None]

    height = stone_mask * 0.78 + fine * 0.14 + macro * 0.08
    rough = 0.62 + 0.18 * (1.0 - macro) + 0.15 * (1.0 - stone_mask)

    _save_rgb(rgb, "limestone_ashlar_albedo.png")
    _save_rgb(_height_to_normal(height, strength=3.2), "limestone_ashlar_normal.png")
    _save_gray(np.clip(rough, 0.35, 0.95), "limestone_ashlar_rough.png")


def gen_limestone_trim(size=512):
    macro = _tileable_fbm(size, (4, 8, 16, 32), (0.45, 0.30, 0.15, 0.10), seed=21)
    fine = _tileable_fbm(size, (16, 32, 64), (0.45, 0.35, 0.20), seed=22)
    base = np.array([232.0, 223.0, 206.0], dtype=np.float32)
    rgb = base[None, None, :] * (0.92 + 0.11 * macro + 0.04 * fine)[:, :, None]
    _save_rgb(rgb, "limestone_trim_albedo.png")
    _save_rgb(_height_to_normal(fine * 0.5 + macro * 0.5, strength=1.2), "limestone_trim_normal.png")


def gen_cobblestone(size=512):
    """Tumbled granite porphyry cobblestones (represents 2.5m x 2.5m tile)."""
    rows, cols = 14, 8
    rng = np.random.default_rng(31)
    macro = _tileable_fbm(size, (4, 8, 16), (0.5, 0.3, 0.2), seed=31)
    fine = _tileable_fbm(size, (16, 32, 64), (0.4, 0.35, 0.25), seed=32)

    yy, xx = np.mgrid[0:size, 0:size]
    row_f = (yy / size) * rows
    row_i = np.floor(row_f).astype(np.int32)
    row_frac = row_f - row_i

    col_f = ((xx / size) * cols + 0.5 * (row_i % 2)) % cols
    col_i = np.floor(col_f).astype(np.int32)
    col_frac = col_f - col_i

    bt = rng.uniform(0.76, 1.12, size=(rows, cols))[row_i, col_i]
    warmth = rng.uniform(-10.0, 12.0, size=(rows, cols))[row_i, col_i]

    in_h = np.minimum(row_frac, 1.0 - row_frac)
    in_v = np.minimum(col_frac, 1.0 - col_frac)
    stone_mask = np.clip(np.minimum(in_h / 0.10, in_v / 0.07), 0.0, 1.0)
    # Domed cobble top
    dome = np.sqrt(np.clip(stone_mask, 0.0, 1.0))

    base = np.array([154.0, 144.0, 130.0], dtype=np.float32)
    mortar = np.array([76.0, 71.0, 65.0], dtype=np.float32)
    stone_rgb = base[None, None, :] * (bt * (0.86 + 0.20 * macro))[:, :, None]
    stone_rgb[:, :, 0] += warmth * 0.7
    stone_rgb[:, :, 2] -= warmth * 0.5

    rgb = mortar[None, None, :] * (1.0 - stone_mask[:, :, None]) + stone_rgb * stone_mask[:, :, None]
    height = dome * 0.80 + fine * 0.20
    rough = 0.34 + 0.34 * (1.0 - macro) + 0.25 * (1.0 - stone_mask)

    _save_rgb(rgb, "cobblestone_albedo.png")
    _save_rgb(_height_to_normal(height, strength=4.2), "cobblestone_normal.png")
    _save_gray(np.clip(rough, 0.22, 0.92), "cobblestone_rough.png")


def gen_terrace_paver(size=512):
    rows, cols = 4, 4
    rng = np.random.default_rng(41)
    macro = _tileable_fbm(size, (4, 8, 16), (0.5, 0.3, 0.2), seed=41)
    yy, xx = np.mgrid[0:size, 0:size]
    row_f = (yy / size) * rows
    row_i = np.floor(row_f).astype(np.int32)
    col_f = ((xx / size) * cols + 0.5 * (row_i % 2)) % cols
    col_i = np.floor(col_f).astype(np.int32)
    bt = rng.uniform(0.93, 1.04, size=(rows, cols))[row_i, col_i]

    in_h = np.minimum(row_f - row_i, 1.0 - (row_f - row_i))
    in_v = np.minimum(col_f - col_i, 1.0 - (col_f - col_i))
    mask = np.clip(np.minimum(in_h / 0.015, in_v / 0.015), 0.0, 1.0)

    base = np.array([218.0, 210.0, 194.0], dtype=np.float32)
    mortar = np.array([150.0, 142.0, 130.0], dtype=np.float32)
    rgb = mortar[None, None, :] * (1.0 - mask[:, :, None]) + base[None, None, :] * (bt * (0.94 + 0.10 * macro))[:, :, None] * mask[:, :, None]
    _save_rgb(rgb, "terrace_paver_albedo.png")
    _save_rgb(_height_to_normal(mask * 0.85 + macro * 0.15, strength=2.4), "terrace_paver_normal.png")


def gen_zinc_roof(size=512):
    """Dark standing-seam architectural zinc roof (represents 3m x 3m tile)."""
    noise = _tileable_fbm(size, (4, 8, 16), (0.5, 0.3, 0.2), seed=51)
    xx = np.linspace(0, 6.0, size, endpoint=False)
    frac = xx % 1.0
    # Crisp raised standing-seam rib every 0.5m
    seam = np.exp(-((np.minimum(frac, 1.0 - frac)) / 0.025) ** 2)
    seam_2d = np.broadcast_to(seam[None, :], (size, size))

    base = np.array([48.0, 52.0, 58.0], dtype=np.float32)
    rgb = base[None, None, :] * (0.85 + 0.28 * noise)[:, :, None] + seam_2d[:, :, None] * 14.0
    height = seam_2d * 0.90 + noise * 0.10
    _save_rgb(rgb, "zinc_roof_albedo.png")
    _save_rgb(_height_to_normal(height, strength=4.5), "zinc_roof_normal.png")


def gen_marble_and_wood(size=512):
    # 1. Cream Calacatta Marble
    n1 = _tileable_fbm(size, (4, 8, 16, 32), (0.45, 0.28, 0.17, 0.10), seed=61)
    yy, xx = np.mgrid[0:size, 0:size] / size
    vein = np.abs(np.sin((xx * 3.0 + yy * 2.0 + n1 * 2.2) * math.pi))
    vein_sharp = np.power(vein, 0.28)
    cream = np.array([236.0, 230.0, 220.0], dtype=np.float32)
    gold_grey = np.array([175.0, 165.0, 150.0], dtype=np.float32)
    rgb = gold_grey[None, None, :] * (1.0 - vein_sharp[:, :, None]) + cream[None, None, :] * vein_sharp[:, :, None]
    _save_rgb(rgb, "marble_cream_albedo.png")

    # 2. Veined Nero Marquina Black Marble
    n2 = _tileable_fbm(size, (4, 8, 16, 32), (0.45, 0.30, 0.15, 0.10), seed=62)
    vein_n = np.abs(np.sin((xx * 2.0 - yy * 3.0 + n2 * 2.8) * math.pi))
    white_line = np.clip(1.0 - vein_n / 0.05, 0.0, 1.0)
    nero = np.array([22.0, 22.0, 25.0], dtype=np.float32)
    calcite = np.array([205.0, 200.0, 192.0], dtype=np.float32)
    rgb_n = nero[None, None, :] * (1.0 - white_line[:, :, None]) + calcite[None, None, :] * white_line[:, :, None]
    _save_rgb(rgb_n, "marble_nero_albedo.png")

    # 3. Architectural Quarter-Sawn Dark Walnut Wood (fine straight grain, zero wavy marbling!)
    nw_fine = _tileable_fbm(size, (8, 16, 32, 64), (0.35, 0.30, 0.22, 0.13), seed=71)
    nw_long = _tileable_fbm(size, (4, 8, 16), (0.50, 0.30, 0.20), seed=73)
    # Fine parallel architectural grain fibers along X, tightly packed along Y
    fiber = 0.5 + 0.5 * np.sin((yy * 64.0 + nw_long * 1.35 + nw_fine * 0.45) * math.pi)
    fine_pores = np.power(nw_fine, 1.4)
    # Subtle plank joints every 1/6 tile
    plank_f = (yy * 6.0) % 1.0
    plank_seam = np.clip(np.minimum(plank_f, 1.0 - plank_f) / 0.015, 0.0, 1.0)
    pi_w = np.floor(yy * 6.0).astype(np.int32)
    rng_w = np.random.default_rng(74)
    ptone_w = rng_w.uniform(0.86, 1.10, size=6)[pi_w]

    dark_w = np.array([38.0, 22.0, 13.0], dtype=np.float32)
    mid_w = np.array([76.0, 46.0, 27.0], dtype=np.float32)
    blend_w = np.clip(fiber * 0.55 + fine_pores * 0.45, 0.0, 1.0)
    rgb_w = (dark_w[None, None, :] * (1.0 - blend_w[:, :, None]) + mid_w[None, None, :] * blend_w[:, :, None])
    rgb_w = rgb_w * ptone_w[:, :, None] * (0.35 + 0.65 * plank_seam[:, :, None])
    _save_rgb(rgb_w, "walnut_albedo.png")
    _save_rgb(_height_to_normal(plank_seam * 0.55 + fiber * 0.25 + fine_pores * 0.20, strength=1.4), "walnut_normal.png")

    # 4. Oiled Teak Deck Planks
    planks = 12
    pf = (yy * planks) % 1.0
    pmask = np.clip(np.minimum(pf, 1.0 - pf) / 0.04, 0.0, 1.0)
    pi = np.floor(yy * planks).astype(np.int32)
    rng = np.random.default_rng(75)
    ptone = rng.uniform(0.84, 1.12, size=planks)[pi]
    nt = _tileable_fbm(size, (4, 8, 16), (0.5, 0.3, 0.2), seed=76)
    teak_c = np.array([138.0, 88.0, 50.0], dtype=np.float32)
    gap_c = np.array([28.0, 18.0, 12.0], dtype=np.float32)
    rgb_t = gap_c[None, None, :] * (1.0 - pmask[:, :, None]) + teak_c[None, None, :] * (ptone * (0.88 + 0.22 * nt))[:, :, None] * pmask[:, :, None]
    _save_rgb(rgb_t, "teak_deck_albedo.png")
    _save_rgb(_height_to_normal(pmask * 0.85 + nt * 0.15, strength=3.0), "teak_deck_normal.png")


def gen_pool_and_lawn(size=512):
    # Deep turquoise mosaic pool tile
    tiles = 16
    yy, xx = np.mgrid[0:size, 0:size] / size
    rng = np.random.default_rng(81)
    ti = np.floor(yy * tiles).astype(np.int32)
    tj = np.floor(xx * tiles).astype(np.int32)
    var = rng.uniform(0.85, 1.16, size=(tiles, tiles))[ti, tj]
    m_y = np.minimum((yy * tiles) % 1.0, 1.0 - ((yy * tiles) % 1.0))
    m_x = np.minimum((xx * tiles) % 1.0, 1.0 - ((xx * tiles) % 1.0))
    mask = np.clip(np.minimum(m_x, m_y) / 0.045, 0.0, 1.0)
    tile_c = np.array([22.0, 114.0, 146.0], dtype=np.float32)
    grout_c = np.array([72.0, 162.0, 186.0], dtype=np.float32)
    rgb_p = grout_c[None, None, :] * (1.0 - mask[:, :, None]) + tile_c[None, None, :] * var[:, :, None] * mask[:, :, None]
    _save_rgb(rgb_p, "pool_tile_albedo.png")

    # Rich Estate Lawn
    ng1 = _tileable_fbm(size, (4, 8, 16, 32), (0.4, 0.3, 0.2, 0.1), seed=91)
    ng2 = _tileable_fbm(size, (32, 64, 128), (0.4, 0.35, 0.25), seed=92)
    dark_g = np.array([48.0, 88.0, 32.0], dtype=np.float32)
    light_g = np.array([92.0, 134.0, 52.0], dtype=np.float32)
    f = np.clip(ng1 * 0.7 + ng2 * 0.3, 0.0, 1.0)
    rgb_g = dark_g[None, None, :] * (1.0 - f[:, :, None]) + light_g[None, None, :] * f[:, :, None]
    _save_rgb(rgb_g, "lawn_albedo.png")
    _save_rgb(_height_to_normal(ng2, strength=2.2), "lawn_normal.png")


def gen_architectural_screens():
    """Generate crisp architectural displays for The Investor Room & The Innovation Suite."""
    def _load_font(sz):
        for p in (
            "/System/Library/Fonts/Supplemental/Georgia.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    # 1. Investor Room Briefing Wall (1024x512)
    img = Image.new("RGB", (1024, 512), (14, 16, 20))
    draw = ImageDraw.Draw(img)
    gold = (214, 174, 102)
    cream = (238, 234, 226)
    muted = (140, 146, 158)
    draw.rectangle([28, 28, 996, 484], outline=(64, 56, 42), width=2)
    draw.line([(60, 118), (964, 118)], fill=(70, 60, 44), width=2)

    draw.text((64, 50), "THE HOUSE  |  INVESTOR ROOM BRIEFING", fill=gold, font=_load_font(28))
    draw.text((64, 86), "ONE HOUSE. ONE SOCIETY. UNLIMITED POSSIBILITIES.  —  PRE-SEED MEMORANDUM (2026)", fill=muted, font=_load_font(15))

    cards = [
        ("PRE-SEED ASK", "$600,000", "Post-Money SAFE\nFounding Anchor Passes"),
        ("YEAR 1 TARGET", "$1.45M ARR", "120 Paid Principals\n~78% Gross Margin"),
        ("YEAR 3 MULTI-HOUSE", "$7.80M+ ARR", "600 Members / 4 Houses\n~84% Gross Margin"),
    ]
    for idx, (label, val, sub) in enumerate(cards):
        x0 = 64 + idx * 308
        draw.rectangle([x0, 148, x0 + 280, 326], fill=(22, 25, 31), outline=(72, 62, 46), width=1)
        draw.text((x0 + 22, 168), label, fill=gold, font=_load_font(15))
        draw.text((x0 + 22, 202), val, fill=cream, font=_load_font(34))
        draw.text((x0 + 22, 256), sub, fill=muted, font=_load_font(16))

    # Cohort bar
    draw.text((64, 356), "CURATED COHORT DENSITY (50–75 PRINCIPALS PER QUARTERLY GATHERING)", fill=gold, font=_load_font(15))
    bars = [
        (0.35, (196, 156, 86), "35% Founders"),
        (0.30, (112, 148, 178), "30% Capital Allocators"),
        (0.25, (92, 152, 118), "25% Emerging Builders"),
        (0.10, (152, 118, 168), "10% Wildcards"),
    ]
    bx = 64
    bw_tot = 896
    for frac, col, txt in bars:
        w = int(bw_tot * frac)
        draw.rectangle([bx, 392, bx + w - 4, 434], fill=col)
        draw.text((bx + 10, 444), txt, fill=cream, font=_load_font(14))
        bx += w
    img.save(os.path.join(TEX_DIR, "investor_display.png"), optimize=True)

    # 2. Innovation & Collaboration Suite Dark Obsidian Glass Screen (1024x512 — razor-sharp, zero bloom washout!)
    img2 = Image.new("RGB", (1024, 512), (13, 16, 22))
    d2 = ImageDraw.Draw(img2)
    ink = (242, 238, 230)
    acc = (214, 174, 102)
    sub_txt = (146, 154, 168)
    d2.rectangle([24, 24, 1000, 488], outline=(68, 58, 42), width=2)
    # Subtle dark architectural blueprint grid
    for gx in range(64, 980, 48):
        d2.line([(gx, 108), (gx, 464)], fill=(22, 27, 36), width=1)
    for gy in range(108, 464, 48):
        d2.line([(64, gy), (960, gy)], fill=(22, 27, 36), width=1)
    d2.line([(58, 110), (966, 110)], fill=(76, 65, 48), width=2)

    d2.text((58, 44), "THE HOUSE  —  INNOVATION & DEAL-FLOW MASTERPLAN", fill=ink, font=_load_font(26))
    d2.text((58, 80), "BIOMETRIC SPATIAL COMPUTING  •  CLOUD PIXEL STREAMING  •  CRYPTOGRAPHIC TRUST", fill=acc, font=_load_font(14))

    # Crisp luminous architectural U-plan diagram on obsidian slate
    d2.rectangle([90, 150, 470, 235], fill=(20, 25, 34), outline=ink, width=3)
    d2.rectangle([90, 235, 175, 420], fill=(20, 25, 34), outline=ink, width=3)
    d2.rectangle([385, 235, 470, 420], fill=(20, 25, 34), outline=ink, width=3)
    d2.rectangle([235, 265, 325, 395], fill=(24, 78, 96), outline=acc, width=2)
    d2.text((220, 182), "MAIN HALL", fill=ink, font=_load_font(18))
    d2.text((205, 412), "REFLECTING POOL", fill=acc, font=_load_font(14))
    d2.text((98, 305), "WEST\nSUITE", fill=ink, font=_load_font(15))
    d2.text((396, 305), "EAST\nSUITE", fill=ink, font=_load_font(15))

    milestones = [
        ("M1–3  ALPHA ESTATE", "Single-estate spatial prototype, 20 Founding Principals"),
        ("M4–9  EXPANSION", "Investor Room, Biometric Visor Demos, 120 paid members"),
        ("M10–18 MULTI-HOUSE", "DeepTech / Frontier Science Houses + SPV Syndicates"),
    ]
    for i, (mh, md) in enumerate(milestones):
        my = 152 + i * 102
        d2.rectangle([525, my, 950, my + 82], fill=(19, 23, 31), outline=(88, 74, 52), width=2)
        d2.text((545, my + 14), mh, fill=acc, font=_load_font(18))
        d2.text((545, my + 44), md, fill=sub_txt, font=_load_font(15))
    img2.save(os.path.join(TEX_DIR, "innovation_board.png"), optimize=True)


def generate_all():
    gen_limestone_ashlar()
    gen_limestone_trim()
    gen_cobblestone()
    gen_terrace_paver()
    gen_zinc_roof()
    gen_marble_and_wood()
    gen_pool_and_lawn()
    gen_architectural_screens()
    print("Generated all seamless PBR textures in", TEX_DIR)


if __name__ == "__main__":
    generate_all()
