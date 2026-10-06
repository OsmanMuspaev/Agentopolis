#!/usr/bin/env python3
"""Procedural pixel-art asset generator for Agentopolis.

Everything is drawn locally with Pillow - no API keys, no network.
Run:  uv run --with pillow python tools/generate_assets.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontend" / "public" / "assets"
TILE = 32

# --------------------------------------------------------------------------- #
# Palette (matches frontend design tokens)                                     #
# --------------------------------------------------------------------------- #
PAL = {
    "outline": "#141026",
    "outline_soft": "#241e44",
    # grass
    "grass": "#4f8530",
    "grass_dark": "#3d6a24",
    "grass_light": "#74a844",
    "grass_deep": "#2e551d",
    # forest floor
    "forest": "#2d6020",
    "forest_dark": "#1e4614",
    "forest_light": "#3f7d2a",
    # water
    "water": "#1d5486",
    "water_deep": "#123a62",
    "water_light": "#2f76b8",
    "water_shallow": "#3f92cf",
    "water_foam": "#a8d8f0",
    "water_glint": "#6fb4e0",
    # sand / desert
    "sand": "#cbb066",
    "sand_dark": "#ab8e46",
    "sand_light": "#e8d08e",
    # mountain
    "rock": "#6e6a72",
    "rock_dark": "#4d4a55",
    "rock_light": "#918d99",
    "stone_tan": "#7c7260",
    "stone_tan_dark": "#5c5446",
    "stone_tan_light": "#9a8f78",
    "snow": "#eef2f8",
    "snow_shadow": "#c2cce0",
    # city
    "cobble": "#65657a",
    "cobble_dark": "#49495c",
    "cobble_light": "#84849a",
    "grout": "#3a3a4a",
    # dirt path
    "dirt": "#7e5f38",
    "dirt_dark": "#60462a",
    "dirt_light": "#9a784e",
    # wood / buildings
    "wood": "#7a4a20",
    "wood_dark": "#5a3418",
    "wood_light": "#9a6234",
    "plaster": "#e0d2ac",
    "plaster_dark": "#bfb08a",
    "roof": "#c04a34",
    "roof_dark": "#8c2f20",
    "roof_light": "#dd6a4e",
    "roof_blue": "#3b5f96",
    "roof_blue_dark": "#29406a",
    "roof_blue_light": "#5a82bc",
    "window": "#ffcc55",
    "window_dark": "#c9961f",
    "door": "#4a2c14",
    # leaves
    "leaf": "#2f7a24",
    "leaf_dark": "#1d5a18",
    "leaf_light": "#46a033",
    "leaf_pine": "#256b2c",
    "leaf_pine_dark": "#18491e",
    "leaf_pine_light": "#358a3e",
    # misc
    "wheat": "#d8b04a",
    "wheat_dark": "#a8823a",
    "smoke": "#9aa3b5",
    "white": "#f4f4ff",
    "black": "#0f0f1a",
    "red": "#ff4444",
    "blue": "#4488ff",
    "green": "#44ff44",
    "amber": "#ffcc00",
    "purple": "#a855f7",
    "pink": "#ff77bb",
    "cyan": "#55e0ff",
}

BG = (0, 0, 0, 0)


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def color(value: str, alpha: int = 255) -> tuple[int, int, int, int]:
    r, g, b = hex_rgb(PAL.get(value, value))
    return (r, g, b, alpha)


def shade(value: str, factor: float) -> str:
    """Return a hex string darker (f<1) or lighter (f>1) than the given color."""
    r, g, b = hex_rgb(PAL.get(value, value))
    clamped = [max(0, min(255, int(c * factor))) for c in (r, g, b)]
    return "#%02x%02x%02x" % tuple(clamped)


def new_canvas(w: int, h: int) -> Image.Image:
    return Image.new("RGBA", (w, h), BG)


class SafeDraw(ImageDraw.ImageDraw):
    """ImageDraw that silently ignores out-of-bounds points."""

    def point(self, xy, fill=None):  # noqa: ANN001
        x, y = xy
        if 0 <= x < self.im.size[0] and 0 <= y < self.im.size[1]:
            super().point(xy, fill=fill)


def rect(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, fill: str, alpha: int = 255) -> None:
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=color(fill, alpha))


def outline_rect(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, fill: str = "outline") -> None:
    rect(draw, x, y, w, 1, fill)
    rect(draw, x, y + h - 1, w, 1, fill)
    rect(draw, x, y, 1, h, fill)
    rect(draw, x + w - 1, y, 1, h, fill)


def stamp(draw: ImageDraw.ImageDraw, ox: int, oy: int, rows: list[str], palette: dict[str, str]) -> None:
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == ".":
                continue
            fill = palette.get(ch)
            if fill is None:
                continue
            draw.point((ox + dx, oy + dy), fill=color(fill))


# --------------------------------------------------------------------------- #
# Noise helpers (deterministic value noise)                                    #
# --------------------------------------------------------------------------- #
def _hash01(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967296.0


def vnoise(x: float, y: float, cell: float, seed: int) -> float:
    gx, gy = x / cell, y / cell
    x0, y0 = math.floor(gx), math.floor(gy)
    fx, fy = gx - x0, gy - y0
    sx = fx * fx * (3 - 2 * fx)
    sy = fy * fy * (3 - 2 * fy)
    ix, iy = int(x0), int(y0)
    v00 = _hash01(ix, iy, seed)
    v10 = _hash01(ix + 1, iy, seed)
    v01 = _hash01(ix, iy + 1, seed)
    v11 = _hash01(ix + 1, iy + 1, seed)
    top = v00 + (v10 - v00) * sx
    bottom = v01 + (v11 - v01) * sx
    return top + (bottom - top) * sy


def fbm(x: float, y: float, cell: float, seed: int) -> float:
    value = 0.55 * vnoise(x, y, cell, seed)
    value += 0.30 * vnoise(x, y, cell * 0.5, seed + 1)
    value += 0.15 * vnoise(x, y, cell * 0.25, seed + 2)
    return value


def ramp_pick(t: float, tones: list[str]) -> str:
    if t < 0:
        t = 0.0
    if t >= 1:
        return tones[-1]
    return tones[int(t * len(tones))]


def shade_field(
    img: Image.Image,
    tones: list[str],
    seed: int,
    cell: float = 6.0,
    warp: float = 0.0,
) -> None:
    """Fill the whole image with an organic tone ramp driven by fbm noise."""
    draw = SafeDraw(img)
    w, h = img.size
    for y in range(h):
        for x in range(w):
            n = fbm(x + seed * 13, y + seed * 7, cell, seed)
            if warp:
                n = 0.5 + (n - 0.5) * warp
            draw.point((x, y), fill=color(ramp_pick(n, tones)))


def texture_pass(
    img: Image.Image,
    target: str,
    light: str,
    dark: str,
    seed: int,
    cell: float = 4.0,
) -> None:
    """Dither light/dark patches over every pixel of the given color."""
    px = img.load()
    w, h = img.size
    want = hex_rgb(PAL.get(target, target))
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3] == 0 or p[:3] != want:
                continue
            n = fbm(x + seed, y + seed * 3, cell, seed)
            if n > 0.64:
                px[x, y] = color(light)
            elif n < 0.36:
                px[x, y] = color(dark)


def outline_image(img: Image.Image, col: str = "outline") -> None:
    """Add a 1px external outline around every opaque shape."""
    px = img.load()
    w, h = img.size
    edge = []
    for y in range(h):
        for x in range(w):
            if px[x, y][3] != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] > 0:
                    edge.append((x, y))
                    break
    c = color(col)
    for x, y in edge:
        px[x, y] = c


# --------------------------------------------------------------------------- #
# Terrain tiles                                                                #
# --------------------------------------------------------------------------- #
def tile_grass(seed: int) -> Image.Image:
    img = new_canvas(TILE, TILE)
    shade_field(
        img,
        ["grass_deep", "grass_dark", "grass", "grass", "grass_light"],
        seed,
        cell=6.0,
    )
    draw = SafeDraw(img)
    rnd = random.Random(seed * 31 + 5)
    for _ in range(9):  # blades of grass
        x = rnd.randint(2, TILE - 3)
        y = rnd.randint(4, TILE - 2)
        draw.point((x, y), fill=color("grass_light"))
        draw.point((x, y - 1), fill=color("grass_light"))
        if rnd.random() < 0.5:
            draw.point((x + 1, y - 2), fill=color("grass_deep"))
        else:
            draw.point((x - 1, y - 2), fill=color("grass_deep"))
    for _ in range(3):  # damp dark patch
        x, y = rnd.randint(1, TILE - 4), rnd.randint(1, TILE - 4)
        for dx in range(3):
            for dy in range(2):
                if rnd.random() < 0.7:
                    draw.point((x + dx, y + dy), fill=color("grass_dark"))
    return img


def tile_grass_flowers(seed: int) -> Image.Image:
    img = tile_grass(seed)
    draw = SafeDraw(img)
    rnd = random.Random(seed * 17 + 3)
    petals = ["red", "amber", "white", "pink", "purple"]
    for _ in range(6):
        x = rnd.randint(3, TILE - 4)
        y = rnd.randint(4, TILE - 4)
        c = rnd.choice(petals)
        draw.point((x, y), fill=color(c))
        draw.point((x - 1, y), fill=color(c))
        draw.point((x + 1, y), fill=color(c))
        draw.point((x, y - 1), fill=color(c))
        draw.point((x, y + 1), fill=color(c))
        draw.point((x, y + 2), fill=color("grass_deep"))
        if rnd.random() < 0.5:
            draw.point((x, y), fill=color("window"))
    return img


def tile_forest_floor(seed: int) -> Image.Image:
    img = new_canvas(TILE, TILE)
    shade_field(
        img,
        ["forest_dark", "forest_dark", "forest", "forest", "forest_light"],
        seed,
        cell=5.0,
    )
    draw = SafeDraw(img)
    rnd = random.Random(seed * 13 + 3)
    for _ in range(6):  # fallen leaves
        x, y = rnd.randint(1, TILE - 3), rnd.randint(1, TILE - 3)
        draw.point((x, y), fill=color("dirt_light"))
        draw.point((x + 1, y), fill=color("dirt"))
        if rnd.random() < 0.5:
            draw.point((x + 1, y + 1), fill=color("dirt_dark"))
    for _ in range(2):  # twigs
        x, y = rnd.randint(2, TILE - 8), rnd.randint(2, TILE - 3)
        length = rnd.randint(4, 7)
        for i in range(length):
            draw.point((x + i, y + (i // 3) % 2), fill=color("wood_dark"))
    if rnd.random() < 0.6:  # tiny mushroom
        x, y = rnd.randint(4, TILE - 5), rnd.randint(6, TILE - 4)
        draw.point((x, y), fill=color("red"))
        draw.point((x - 1, y), fill=color("red"))
        draw.point((x + 1, y), fill=color("red"))
        draw.point((x, y + 1), fill=color("white"))
    return img


def tile_sand(seed: int) -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    for y in range(TILE):
        for x in range(TILE):
            base = fbm(x + seed * 7, y + seed * 3, 7.0, seed)
            ripple = 0.5 + 0.5 * math.sin((x * 0.55 + y * 0.24 + fbm(x, y, 9.0, seed) * 5.0) * 1.1)
            n = base * 0.55 + ripple * 0.45
            draw.point((x, y), fill=color(ramp_pick(n, ["sand_dark", "sand", "sand", "sand_light"])))
    rnd = random.Random(seed * 7 + 11)
    for _ in range(4):  # pebbles
        x, y = rnd.randint(2, TILE - 3), rnd.randint(2, TILE - 3)
        draw.point((x, y), fill=color("sand_dark"))
        draw.point((x, y - 1), fill=color("sand_light"))
    if rnd.random() < 0.5:  # shell
        x, y = rnd.randint(4, TILE - 5), rnd.randint(4, TILE - 5)
        draw.point((x, y), fill=color("white"))
        draw.point((x + 1, y), fill=color("pink"))
    return img


def _rock_body(seed: int, tones: list[str], mossy: bool) -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    for y in range(TILE):
        band = (y // 5) % 2
        for x in range(TILE):
            n = fbm(x + seed * 11, y, 6.0, seed)
            band_shade = 0.10 * ((y % 5) / 5.0) + (0.06 if band else 0.0)
            draw.point((x, y), fill=color(ramp_pick(n * 0.8 + band_shade, tones)))
    # strata highlights along band tops
    for y in range(0, TILE, 5):
        for x in range(TILE):
            if _hash01(x, y, seed) < 0.55:
                draw.point((x, y), fill=color(tones[-1]))
    # cracks (short, straight-ish)
    rnd = random.Random(seed * 5 + 1)
    for _ in range(2):
        x, y = rnd.randint(4, TILE - 5), rnd.randint(3, TILE - 9)
        for i in range(rnd.randint(4, 6)):
            draw.point((x + (i // 2) % 2, y + i), fill=color("outline_soft"))
    if mossy:
        for _ in range(14):
            x, y = rnd.randint(1, TILE - 3), rnd.randint(TILE - 8, TILE - 2)
            if fbm(x, y, 5.0, seed + 4) > 0.45:
                draw.point((x, y), fill=color("leaf_dark"))
                draw.point((x + 1, y), fill=color("leaf"))
    return img


def tile_rock(seed: int) -> Image.Image:
    return _rock_body(seed, ["rock_dark", "rock", "rock", "rock_light"], mossy=True)


def tile_rock_alt(seed: int) -> Image.Image:
    return _rock_body(
        seed, ["stone_tan_dark", "stone_tan", "stone_tan", "stone_tan_light"], mossy=False
    )


def tile_rock_snow(seed: int) -> Image.Image:
    img = _rock_body(seed, ["rock_dark", "rock", "rock", "rock_light"], mossy=True)
    draw = SafeDraw(img)

    def boundary_at(x: int) -> float:
        return 7.0 + fbm(x * 2.0, 0.0, 6.0, seed) * 7.0

    for x in range(TILE):
        boundary = boundary_at(x)
        for y in range(TILE):
            if y < boundary - 1:
                draw.point((x, y), fill=color("snow"))
            elif y < boundary + 1.5 and _hash01(x, y, seed + 6) < 0.5:
                draw.point((x, y), fill=color("snow_shadow"))
    # icicles hanging from the snow line
    rnd = random.Random(seed + 3)
    for _ in range(4):
        x = rnd.randint(2, TILE - 3)
        top = int(boundary_at(x)) + 1
        for i in range(rnd.randint(2, 4)):
            draw.point((x, top + i), fill=color("snow_shadow"))
    return img


def _cobble_grid(seed: int, stone_w: int, stone_h: int, tones: list[str], grout: str) -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 0, 0, TILE, TILE, grout)
    rnd = random.Random(seed)
    row = 0
    y = 0
    while y < TILE:
        offset = (row * (stone_w // 2)) % stone_w
        x = -offset
        while x < TILE:
            w = stone_w - rnd.choice((0, 1, 1))
            h = stone_h - rnd.choice((0, 1))
            tone = rnd.choice(tones)
            sx, sy = x + 1, y + 1
            ex, ey = min(x + w - 2, TILE - 1), min(y + h - 2, TILE - 1)
            if sx <= ex and sy <= ey:
                draw.rectangle([sx, sy, ex, ey], fill=color(tone))
                # bevel: light top, dark bottom
                draw.rectangle([sx, sy, ex, sy], fill=color(shade(tone, 1.18)))
                draw.rectangle([sx, ey, ex, ey], fill=color(shade(tone, 0.78)))
                if rnd.random() < 0.4:  # chip a corner for irregularity
                    draw.point((sx, sy), fill=color(grout))
            x += stone_w
        y += stone_h
        row += 1
    return img


def tile_cobble(seed: int) -> Image.Image:
    return _cobble_grid(
        seed, 8, 7, ["cobble", "cobble", "cobble_light", shade("cobble", 0.9)], "grout"
    )


def tile_cobble_alt(seed: int) -> Image.Image:
    return _cobble_grid(
        seed + 4, 7, 6, ["cobble", shade("cobble", 1.12), "cobble_dark"], "grout"
    )


def tile_cobble_plaza(seed: int) -> Image.Image:
    return _cobble_grid(
        seed + 9,
        11,
        8,
        ["cobble_light", "cobble", "cobble", shade("cobble", 1.15)],
        "grout",
    )


def tile_dirt(seed: int) -> Image.Image:
    img = new_canvas(TILE, TILE)
    shade_field(img, ["dirt_dark", "dirt", "dirt", "dirt_light"], seed, cell=5.0)
    draw = SafeDraw(img)
    rnd = random.Random(seed * 3 + 23)
    for _ in range(8):  # pebbles
        x, y = rnd.randint(1, TILE - 2), rnd.randint(1, TILE - 2)
        draw.point((x, y), fill=color("rock_light"))
        draw.point((x, y + 1), fill=color("dirt_dark"))
    for _ in range(4):  # dry grass tufts
        x, y = rnd.randint(1, TILE - 2), rnd.randint(2, TILE - 2)
        draw.point((x, y), fill=color("wheat_dark"))
        draw.point((x, y - 1), fill=color("wheat"))
    return img


def tile_water(frame: int) -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    ox = frame * 6
    for y in range(TILE):
        for x in range(TILE):
            n = vnoise((x + ox) * 0.5, y * 1.7, 6.0, 42)
            n += 0.35 * vnoise((x + ox) * 0.9, y * 2.2, 3.0, 43)
            n /= 1.35
            draw.point(
                (x, y),
                fill=color(ramp_pick(n, ["water_deep", "water_deep", "water", "water", "water_light"])),
            )
    # wave crests (shifted per frame)
    rnd = random.Random(42 + frame)
    for row in range(4):
        y0 = row * 8 + (frame * 3)
        offset = (row * 9 + frame * 7) % TILE
        for seg in range(2):
            sx = (offset + seg * 16) % TILE
            length = rnd.randint(4, 7)
            for k in range(length):
                xx = (sx + k) % TILE
                yy = (y0 + int(math.sin(k * 1.1) * 1.4)) % TILE
                draw.point((xx, yy), fill=color("water_foam"))
                if k in (0, length - 1):
                    draw.point((xx, (yy + 1) % TILE), fill=color("water_glint"))
    # sparse glints
    for _ in range(6):
        x, y = rnd.randint(0, TILE - 1), rnd.randint(0, TILE - 1)
        draw.point((x, y), fill=color("water_glint"))
    return img


def tile_water_shallow(seed: int) -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    for y in range(TILE):
        for x in range(TILE):
            n = fbm(x + seed, y * 1.6, 5.0, 77)
            draw.point((x, y), fill=color(ramp_pick(n, ["water", "water", "water_light", "water_shallow"])))
    rnd = random.Random(seed + 5)
    for _ in range(18):  # sandy bottom showing through / foam speckle
        x, y = rnd.randint(0, TILE - 1), rnd.randint(0, TILE - 1)
        draw.point((x, y), fill=color("water_foam" if rnd.random() < 0.5 else "sand_light"))
    return img


# --------------------------------------------------------------------------- #
# Props                                                                        #
# --------------------------------------------------------------------------- #
def prop_oak() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    # trunk + roots
    rect(draw, 14, 18, 5, 11, "wood")
    rect(draw, 14, 18, 2, 11, "wood_light")
    rect(draw, 18, 18, 1, 11, "wood_dark")
    rect(draw, 11, 27, 4, 3, "wood_dark")
    rect(draw, 19, 28, 4, 2, "wood_dark")
    # canopy blobs (light from the top-left)
    draw.ellipse([3, 9, 19, 26], fill=color("leaf_dark"))
    draw.ellipse([13, 7, 29, 25], fill=color("leaf_dark"))
    draw.ellipse([5, 5, 27, 23], fill=color("leaf"))
    draw.ellipse([8, 3, 24, 15], fill=color("leaf_light"))
    draw.ellipse([4, 10, 15, 21], fill=color("leaf"))
    draw.ellipse([17, 11, 28, 21], fill=color("leaf"))
    texture_pass(img, "leaf", "leaf_light", "leaf_dark", seed=2, cell=4.0)
    draw = SafeDraw(img)
    # a couple of acorns
    draw.point((10, 20), fill=color("wood_light"))
    draw.point((21, 17), fill=color("wood_light"))
    outline_image(img)
    return img


def prop_pine() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 14, 24, 5, 7, "wood")
    rect(draw, 14, 24, 2, 7, "wood_light")
    rect(draw, 18, 24, 1, 7, "wood_dark")
    tiers = [(14, 28, 13), (11, 23, 10), (8, 18, 7), (5, 13, 3)]
    for half, y_base, y_tip in tiers:
        draw.polygon(
            [(16, y_tip), (16 + half, y_base), (16 - half, y_base)],
            fill=color("leaf_pine"),
        )
        draw.polygon(
            [(16, y_tip), (16, y_base), (16 - half + 2, y_base)],
            fill=color("leaf_pine_light"),
        )
        draw.polygon(
            [(16, y_tip), (16 + half - 2, y_base), (16, y_base)],
            fill=color("leaf_pine_dark"),
        )
    # needle texture
    rnd = random.Random(5)
    for _ in range(26):
        x, y = rnd.randint(6, 26), rnd.randint(4, 27)
        p = img.getpixel((x, y))
        if p[3] and p[:3] == hex_rgb(PAL["leaf_pine"]):
            img.putpixel((x, y), color(rnd.choice(["leaf_pine_light", "leaf_pine_dark"])))
    outline_image(img)
    return img


def prop_rock() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    draw.polygon([(5, 27), (7, 17), (13, 10), (21, 11), (27, 18), (27, 27)], fill=color("rock"))
    draw.polygon([(13, 10), (21, 11), (17, 19), (10, 18)], fill=color("rock_light"))
    draw.polygon([(21, 11), (27, 18), (27, 27), (17, 19)], fill=color("rock_dark"))
    # crack + moss
    for i in range(6):
        draw.point((11 + i, 21 + i // 2), fill=color("outline_soft"))
    for x, y in ((7, 25), (8, 26), (9, 25), (10, 26)):
        draw.point((x, y), fill=color("leaf_dark"))
    outline_image(img)
    return img


def prop_bush() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    draw.ellipse([6, 14, 26, 29], fill=color("leaf_dark"))
    draw.ellipse([8, 12, 24, 26], fill=color("leaf"))
    draw.ellipse([10, 12, 20, 21], fill=color("leaf_light"))
    texture_pass(img, "leaf", "leaf_light", "leaf_dark", seed=8, cell=3.5)
    draw = SafeDraw(img)
    for x, y in ((13, 18), (19, 21), (16, 25), (21, 16)):
        draw.point((x, y), fill=color("red"))
        draw.point((x, y - 1), fill=color(shade("red", 1.2)))
    outline_image(img)
    return img


def prop_cactus() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    # body
    rect(draw, 13, 7, 7, 21, "leaf_pine")
    rect(draw, 13, 7, 2, 21, "leaf_pine_light")
    rect(draw, 19, 7, 1, 21, "leaf_pine_dark")
    # arms
    rect(draw, 6, 13, 7, 4, "leaf_pine")
    rect(draw, 6, 9, 4, 6, "leaf_pine")
    rect(draw, 6, 9, 1, 10, "leaf_pine_light")
    rect(draw, 20, 17, 6, 4, "leaf_pine")
    rect(draw, 23, 12, 3, 7, "leaf_pine")
    rect(draw, 23, 12, 1, 7, "leaf_pine_light")
    # ribs + spines
    for y in range(9, 27, 3):
        draw.point((17, y), fill=color("leaf_pine_dark"))
        draw.point((8, y), fill=color("white"))
        draw.point((24, y), fill=color("white"))
    # flower
    draw.point((16, 5), fill=color("pink"))
    draw.point((15, 4), fill=color("pink"))
    draw.point((17, 4), fill=color("white"))
    outline_image(img)
    return img


def prop_lamp() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    # base
    rect(draw, 12, 27, 9, 4, "rock_dark")
    rect(draw, 12, 27, 9, 1, "cobble_light")
    # post
    rect(draw, 15, 12, 3, 16, "rock_dark")
    rect(draw, 15, 12, 1, 16, "cobble")
    # lantern
    rect(draw, 11, 4, 11, 9, "outline")
    rect(draw, 12, 5, 9, 7, "window")
    rect(draw, 12, 5, 9, 2, "white")
    rect(draw, 12, 10, 9, 2, "window_dark")
    # cap
    draw.polygon([(10, 4), (17, 0), (24, 4)], fill=color("rock_dark"))
    draw.point((17, 1), fill=color("cobble_light"))
    outline_image(img)
    return img


def prop_well() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    # roof
    draw.polygon([(4, 11), (16, 2), (28, 11)], fill=color("roof"))
    draw.polygon([(4, 11), (16, 2), (16, 11)], fill=color("roof_light"))
    for y in (6, 9):
        draw.line([(8, y), (24, y)], fill=color("roof_dark"))
    # posts
    rect(draw, 6, 11, 3, 12, "wood")
    rect(draw, 6, 11, 1, 12, "wood_light")
    rect(draw, 23, 11, 3, 12, "wood")
    rect(draw, 25, 11, 1, 12, "wood_dark")
    # rope + bucket
    draw.line([(16, 11), (16, 17)], fill=color("wood_dark"))
    rect(draw, 13, 17, 7, 5, "wood")
    rect(draw, 13, 17, 7, 1, "wood_light")
    # stone ring
    rect(draw, 5, 20, 22, 9, "cobble")
    for y in range(21, 29, 3):
        draw.line([(6, y), (26, y)], fill=color("grout"))
    for i, x in enumerate(range(8, 25, 5)):
        draw.line([(x, 21), (x, 23)], fill=color("grout"))
        draw.line([(x + 2, 24), (x + 2, 27)], fill=color("grout"))
    rect(draw, 5, 20, 22, 1, "cobble_light")
    # water inside
    rect(draw, 9, 21, 14, 4, "water")
    draw.point((12, 22), fill=color("water_foam"))
    draw.point((18, 23), fill=color("water_glint"))
    outline_image(img)
    return img


def prop_flower_patch() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rnd = random.Random(9)
    # grass blades
    for _ in range(10):
        x, y = rnd.randint(2, TILE - 3), rnd.randint(8, TILE - 2)
        draw.point((x, y), fill=color("grass_light"))
        draw.point((x, y - 1), fill=color("grass"))
    for _ in range(8):
        x, y = rnd.randint(3, TILE - 4), rnd.randint(5, TILE - 4)
        rect(draw, x, y + 1, 1, 3, "grass_deep")
        c = rnd.choice(["red", "amber", "pink", "white", "purple"])
        draw.point((x, y), fill=color(c))
        draw.point((x - 1, y), fill=color(c))
        draw.point((x + 1, y), fill=color(c))
        draw.point((x, y - 1), fill=color(c))
        if rnd.random() < 0.6:
            draw.point((x, y), fill=color("window"))
    return img


def prop_bench() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    # backrest
    rect(draw, 5, 11, 22, 3, "wood")
    rect(draw, 5, 11, 22, 1, "wood_light")
    rect(draw, 5, 15, 22, 2, "wood")
    rect(draw, 5, 15, 22, 1, "wood_light")
    # supports
    rect(draw, 6, 13, 2, 9, "wood_dark")
    rect(draw, 24, 13, 2, 9, "wood_dark")
    # seat
    rect(draw, 4, 19, 24, 4, "wood")
    rect(draw, 4, 19, 24, 1, "wood_light")
    rect(draw, 4, 22, 24, 1, "wood_dark")
    # legs
    rect(draw, 6, 23, 3, 6, "wood_dark")
    rect(draw, 23, 23, 3, 6, "wood_dark")
    outline_image(img)
    return img


def prop_dry_bush() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rnd = random.Random(21)
    cx, cy = 16, 28
    for _ in range(9):  # twigs
        ang = -math.pi / 2 + (rnd.random() - 0.5) * 2.4
        length = rnd.randint(6, 12)
        x, y = cx, cy
        for i in range(length):
            x = int(cx + math.cos(ang) * i)
            y = int(cy + math.sin(ang) * i)
            draw.point((x, y), fill=color("wood_dark" if i % 3 else "wood"))
    for _ in range(5):  # dead leaves
        x, y = rnd.randint(8, 24), rnd.randint(14, 26)
        draw.point((x, y), fill=color("sand_dark"))
    draw.point((16, 15), fill=color("wheat"))
    outline_image(img)
    return img


# --------------------------------------------------------------------------- #
# Buildings                                                                    #
# --------------------------------------------------------------------------- #
def _roof(
    draw: ImageDraw.ImageDraw,
    cx: int,
    apex_y: int,
    base_y: int,
    half: int,
    base: str,
    dark: str,
    light: str,
) -> None:
    draw.polygon([(cx - half - 1, base_y), (cx, apex_y), (cx + half, base_y)], fill=color(base))
    draw.polygon([(cx - half - 1, base_y), (cx, apex_y), (cx, base_y)], fill=color(light))
    # shingle rows
    rows = max(3, (base_y - apex_y) // 3)
    for i in range(1, rows):
        y = apex_y + int((base_y - apex_y) * i / rows)
        w = int(half * (y - apex_y) / (base_y - apex_y))
        draw.line([(cx - w, y), (cx + w, y)], fill=color(dark))
        for x in range(cx - w + (i % 2) * 3, cx + w, 6):
            draw.point((x, y - 1), fill=color(shade(base, 1.2)))
    # ridge
    draw.point((cx, apex_y), fill=color(shade(light, 1.15)))


def building_house() -> Image.Image:
    size = 40
    img = new_canvas(size, size)
    draw = SafeDraw(img)
    # walls
    rect(draw, 5, 20, 30, 16, "plaster")
    rect(draw, 5, 20, 30, 2, "plaster_dark")
    # timber beams
    for x in (5, 15, 25, 34):
        rect(draw, x, 20, 1, 16, "wood_dark")
    rect(draw, 5, 27, 30, 1, "wood_dark")
    # foundation
    rect(draw, 5, 35, 30, 4, "cobble_dark")
    for x in range(6, 34, 5):
        draw.point((x, 36), fill=color("cobble"))
        draw.point((x + 2, 37), fill=color("cobble_light"))
    # roof
    _roof(draw, 20, 3, 21, 20, "roof", "roof_dark", "roof_light")
    # chimney
    rect(draw, 28, 5, 5, 10, "cobble")
    rect(draw, 28, 5, 2, 10, "cobble_light")
    rect(draw, 27, 4, 7, 2, "cobble_dark")
    # door
    rect(draw, 17, 27, 7, 11, "door")
    rect(draw, 18, 28, 5, 10, "wood")
    rect(draw, 18, 28, 2, 10, "wood_light")
    draw.point((22, 33), fill=color("amber"))
    rect(draw, 16, 37, 9, 2, "cobble")
    # windows with shutters
    for wx in (8, 27):
        rect(draw, wx - 2, 23, 3, 7, "roof")  # shutter
        rect(draw, wx + 6, 23, 3, 7, "roof")
        rect(draw, wx, 23, 7, 7, "window")
        outline_rect(draw, wx, 23, 7, 7, "wood_dark")
        draw.line([(wx + 3, 23), (wx + 3, 29)], fill=color("window_dark"))
        draw.line([(wx, 26), (wx + 6, 26)], fill=color("window_dark"))
    outline_image(img)
    return img


def building_tavern() -> Image.Image:
    size = 48
    img = new_canvas(size, size)
    draw = SafeDraw(img)
    # plank walls
    rect(draw, 4, 22, 40, 23, "wood")
    for x in range(4, 44, 4):
        draw.line([(x, 22), (x, 44)], fill=color("wood_dark"))
        draw.line([(x + 1, 22), (x + 1, 44)], fill=color("wood_light"))
    rect(draw, 4, 22, 40, 2, "wood_light")
    # corner posts
    for x in (4, 20, 42):
        rect(draw, x, 22, 2, 23, "wood_dark")
    # foundation
    rect(draw, 4, 42, 40, 3, "cobble_dark")
    # roof
    _roof(draw, 24, 5, 23, 22, "roof", "roof_dark", "roof_light")
    # hanging sign
    draw.line([(45, 24), (45, 28)], fill=color("wood_dark"))
    rect(draw, 34, 28, 13, 9, "plaster")
    outline_rect(draw, 34, 28, 13, 9, "wood_dark")
    draw.ellipse([37, 30, 44, 37], fill=color("roof"))
    draw.line([(39, 31), (39, 36)], fill=color("roof_dark"))
    rect(draw, 37, 30, 8, 1, "roof_light")
    # windows
    for wx in (8, 27):
        rect(draw, wx, 27, 8, 7, "window")
        outline_rect(draw, wx, 27, 8, 7, "wood_dark")
        draw.line([(wx + 4, 27), (wx + 4, 33)], fill=color("window_dark"))
        draw.line([(wx, 30), (wx + 7, 30)], fill=color("window_dark"))
    # double door
    rect(draw, 17, 33, 13, 12, "door")
    rect(draw, 19, 35, 4, 10, "wood_light")
    rect(draw, 25, 35, 4, 10, "wood")
    draw.point((24, 41), fill=color("amber"))
    draw.point((26, 41), fill=color("amber"))
    # lantern by the door
    rect(draw, 14, 31, 3, 4, "window")
    outline_rect(draw, 14, 31, 3, 4, "outline")
    outline_image(img)
    return img


def building_workshop() -> Image.Image:
    size = 40
    img = new_canvas(size, size)
    draw = SafeDraw(img)
    # stone walls
    rect(draw, 4, 18, 32, 20, "cobble")
    for y in range(20, 38, 4):
        draw.line([(5, y), (35, y)], fill=color("grout"))
        for x in range(6 + (y % 8), 35, 7):
            draw.line([(x, y - 3), (x, y - 1)], fill=color("grout"))
    rect(draw, 4, 18, 32, 2, "cobble_light")
    rect(draw, 4, 36, 32, 3, "grout")
    # roof
    _roof(draw, 20, 5, 19, 19, "roof_blue", "roof_blue_dark", "roof_blue_light")
    # chimney with smoke
    rect(draw, 26, 2, 5, 9, "cobble_dark")
    rect(draw, 25, 1, 7, 2, "grout")
    for i, (sx, sy, r) in enumerate(((27, -3, 2), (30, -7, 2), (28, -11, 1))):
        if sy >= 0:
            continue
        draw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=color("smoke", 200 - i * 40))
    # forge window (glowing)
    rect(draw, 7, 22, 8, 7, "window")
    outline_rect(draw, 7, 22, 8, 7, "outline")
    rect(draw, 7, 27, 8, 2, "roof")
    draw.point((9, 23), fill=color("white"))
    # big doors
    rect(draw, 20, 24, 12, 14, "wood_dark")
    rect(draw, 21, 25, 10, 13, "wood")
    for i in range(3):
        draw.line([(21, 27 + i * 4), (30, 27 + i * 4)], fill=color("wood_dark"))
    draw.point((24, 32), fill=color("amber"))
    outline_image(img)
    return img


def building_tower() -> Image.Image:
    img = new_canvas(TILE, 56)
    draw = SafeDraw(img)
    rnd = random.Random(7)
    # stone body: dark mortar with lighter blocks (reads against the plaza)
    rect(draw, 7, 14, 18, 40, "grout")
    row = 0
    y = 15
    while y < 53:
        x = 8 - (3 if row % 2 else 0)
        while x < 25:
            sx, ex = max(x, 8), min(x + 5, 24)
            if sx <= ex:
                tone = rnd.choice(["cobble", "cobble", "cobble_light"])
                rect(draw, sx, y, ex - sx + 1, 4, tone)
                rect(draw, sx, y, ex - sx + 1, 1, shade(tone, 1.18))
            x += 6
        y += 5
        row += 1
    rect(draw, 7, 14, 2, 40, shade("cobble", 1.22))
    rect(draw, 23, 14, 2, 40, "cobble_dark")
    # battlements
    for i, x in enumerate(range(5, 26, 5)):
        if i % 2 == 0:
            rect(draw, x, 7, 4, 8, "cobble")
            rect(draw, x, 7, 4, 1, "cobble_light")
    rect(draw, 5, 13, 21, 3, "cobble_dark")
    # flag
    rect(draw, 15, 0, 2, 8, "rock_dark")
    draw.polygon([(17, 1), (28, 3), (17, 7)], fill=color("red"))
    draw.line([(17, 2), (27, 3)], fill=color("roof_light"))
    # banner
    rect(draw, 11, 17, 10, 12, "red")
    rect(draw, 11, 17, 10, 2, "roof_light")
    rect(draw, 15, 17, 1, 12, "roof_dark")
    draw.polygon([(11, 29), (16, 26), (21, 29)], fill=color("red"))
    # window
    rect(draw, 13, 32, 7, 8, "door")
    rect(draw, 14, 33, 5, 7, "window")
    outline_rect(draw, 13, 32, 7, 8, "outline")
    draw.line([(16, 32), (16, 39)], fill=color("window_dark"))
    # arched gate
    rect(draw, 10, 44, 13, 10, "door")
    draw.arc([10, 40, 22, 50], 180, 360, fill=color("outline"))
    rect(draw, 11, 45, 11, 9, "wood")
    for x in (13, 17, 21):
        draw.line([(x, 45), (x, 53)], fill=color("wood_dark"))
    outline_image(img)
    return img


def building_farm() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    # soil
    for y in range(TILE):
        for x in range(TILE):
            n = fbm(x, y, 6.0, 31)
            draw.point((x, y), fill=color(ramp_pick(n, ["dirt_dark", "dirt", "dirt", "dirt_light"])))
    # furrows with crops
    for row in range(4):
        y = 3 + row * 7
        rect(draw, 1, y, 30, 3, "dirt_dark")
        for x in range(3, 30, 5):
            golden = (row + x) % 3 == 0
            crop = "wheat" if golden else "leaf_light"
            crop_dark = "wheat_dark" if golden else "leaf"
            rect(draw, x, y - 3, 2, 3, crop)
            draw.point((x, y - 4), fill=color(crop))
            draw.point((x + 1, y - 4), fill=color(crop_dark))
    # scarecrow
    rect(draw, 27, 8, 1, 9, "wood_dark")
    draw.line([(24, 11), (30, 11)], fill=color("wood_dark"))
    draw.ellipse([25, 5, 30, 9], fill=color("sand"))
    draw.point((26, 7), fill=color("outline"))
    draw.point((29, 7), fill=color("outline"))
    # fence
    for x in range(0, TILE, 6):
        rect(draw, x, 27, 2, 5, "wood")
        rect(draw, x, 27, 1, 5, "wood_light")
    rect(draw, 0, 28, TILE, 1, "wood_light")
    rect(draw, 0, 31, TILE, 1, "wood_dark")
    return img


# --------------------------------------------------------------------------- #
# Agents                                                                       #
# --------------------------------------------------------------------------- #
AGENT_PALETTES = [
    {"H": "#5a3418", "B": "red", "A": "roof_light", "P": "#3c5480", "F": "black"},
    {"H": "#2b2b3a", "B": "blue", "A": "cyan", "P": "#3c5480", "F": "black"},
    {"H": "#e0b040", "B": "green", "A": "leaf_light", "P": "#6b4a2a", "F": "black"},
    {"H": "#6b3f1a", "B": "amber", "A": "roof", "P": "#6b4a2a", "F": "black"},
    {"H": "#7a3fbf", "B": "purple", "A": "pink", "P": "#3c5480", "F": "black"},
    {"H": "#e8ecf4", "B": "cyan", "A": "blue", "P": "#3c5480", "F": "black"},
    {"H": "#b9432f", "B": "pink", "A": "red", "P": "#6b4a2a", "F": "black"},
    {"H": "#3a2a1a", "B": "white", "A": "amber", "P": "#4e4e62", "F": "black"},
]

AGENT_W = 16
AGENT_H = 24


def agent_frame(pal: dict[str, str], walking: bool) -> Image.Image:
    img = new_canvas(AGENT_W, AGENT_H)
    d = SafeDraw(img)
    skin = "#eec39a"
    skin_shadow = "#d3a173"
    mouth = "#c07a5a"

    # --- head ---
    rect(d, 4, 3, 8, 7, skin)
    rect(d, 4, 9, 8, 1, skin_shadow)
    rect(d, 3, 2, 10, 2, pal["H"])
    rect(d, 3, 4, 1, 4, pal["H"])
    rect(d, 12, 4, 1, 4, pal["H"])
    rect(d, 4, 4, 2, 2, pal["H"])
    rect(d, 10, 4, 2, 1, pal["H"])
    rect(d, 3, 2, 10, 1, shade(pal["H"], 1.3))  # hair sheen
    # eyes
    rect(d, 5, 6, 2, 2, "#141026")
    rect(d, 9, 6, 2, 2, "#141026")
    d.point((5, 6), fill=color("white"))
    d.point((9, 6), fill=color("white"))
    rect(d, 7, 9, 2, 1, mouth)

    # --- torso (shaded left-lit) ---
    rect(d, 4, 11, 8, 6, pal["B"])
    rect(d, 4, 11, 8, 1, pal["A"])
    rect(d, 4, 16, 8, 1, pal["A"])
    rect(d, 4, 17, 8, 1, "outline_soft")
    rect(d, 10, 12, 2, 5, shade(pal["B"], 0.72))
    rect(d, 4, 12, 1, 5, shade(pal["B"], 1.18))

    # --- arms (swing on the walking frame) ---
    left_arm_y = 13 if walking else 12
    right_arm_y = 11 if walking else 12
    rect(d, 2, left_arm_y, 2, 4, shade(pal["B"], 0.85))
    rect(d, 2, left_arm_y + 4, 2, 1, skin)
    rect(d, 12, right_arm_y, 2, 4, pal["B"])
    rect(d, 12, right_arm_y + 4, 2, 1, skin)

    # --- legs + boots ---
    pants = pal["P"]
    boots = pal["F"]
    if walking:
        rect(d, 4, 17, 3, 3, pants)
        rect(d, 4, 20, 3, 2, boots)
        rect(d, 9, 18, 3, 4, shade(pants, 0.8))
        rect(d, 9, 22, 3, 2, boots)
    else:
        rect(d, 4, 18, 3, 4, pants)
        rect(d, 4, 22, 3, 2, boots)
        rect(d, 9, 18, 3, 4, shade(pants, 0.8))
        rect(d, 9, 22, 3, 2, boots)

    outline_image(img)
    return img


# --------------------------------------------------------------------------- #
# UI icons                                                                     #
# --------------------------------------------------------------------------- #
ICON_MAPS: dict[str, list[str]] = {
    "heart": [
        ".OO..OO.",
        "OHHOOHHO",
        "OHHHHHHO",
        "OHHHHHHO",
        ".OHHHHO.",
        "..OHHO..",
        "...OO...",
    ],
    "bolt": [
        "....OO..",
        "...OOO..",
        "..OOOO..",
        ".OOOOO..",
        "..OOOOO.",
        "...OOOO.",
        "..OOOO..",
        ".OOO....",
    ],
    "star": [
        "...OO...",
        "...OO...",
        "..OOOO..",
        "OOOOOOOO",
        ".OOOOOO.",
        "..OOOO..",
        ".OO..OO.",
    ],
    "rain": [
        "..OOOO..",
        ".OOOOOO.",
        "OOOOOOOO",
        "..O..O..",
        ".O..O...",
        "O..O....",
        "O..O....",
    ],
    "monster": [
        ".OOOOOO.",
        "OEOOOOEO",
        "OEOOOOEO",
        "OOOOOOOO",
        "O.OO.OO.",
        "OO....OO",
        ".O....O.",
    ],
    "gift": [
        ".OOOOOO.",
        "OOOOOOOO",
        "OOO..OOO",
        "OOOOOOOO",
        ".O.OO.O.",
        ".O.OO.O.",
        ".O.OO.O.",
    ],
    "gem": [
        "..OOOO..",
        ".OHHHHO.",
        "OHHHHHHO",
        ".OHHHHO.",
        "..OHHO..",
        "...OO...",
        "...OO...",
    ],
    "spark": [
        "...O....",
        "..OOO...",
        ".OOOOOO.",
        "..OOOO..",
        "..OOOO..",
        ".OO..OO.",
        "..O..O..",
    ],
}


def draw_icon(rows: list[str], tint: str) -> Image.Image:
    w = max(len(r) for r in rows)
    h = len(rows)
    img = new_canvas(w, h)
    draw = SafeDraw(img)
    stamp(draw, 0, 0, rows, {"O": tint, "H": "white", "E": "outline"})
    return img


# --------------------------------------------------------------------------- #
# Emission                                                                     #
# --------------------------------------------------------------------------- #
def save(img: Image.Image, relative: str) -> None:
    path = OUT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    print(f"  -> {path.relative_to(ROOT)} ({img.size[0]}x{img.size[1]})")


def build_tileset() -> dict:
    tiles: list[tuple[str, Image.Image]] = [
        ("grass_a", tile_grass(1)),
        ("grass_b", tile_grass(2)),
        ("grass_flowers", tile_grass_flowers(3)),
        ("forest_floor", tile_forest_floor(4)),
        ("sand", tile_sand(5)),
        ("rock", tile_rock(6)),
        ("cobble", tile_cobble(7)),
        ("dirt", tile_dirt(8)),
        ("water_a", tile_water(0)),
        ("water_b", tile_water(1)),
        ("grass_c", tile_grass(11)),
        ("grass_d", tile_grass(12)),
        ("rock_snow", tile_rock_snow(13)),
        ("sand_ripple", tile_sand(14)),
        ("cobble_alt", tile_cobble_alt(15)),
        ("forest_floor_alt", tile_forest_floor(16)),
        ("water_shallow", tile_water_shallow(17)),
        ("rock_alt", tile_rock_alt(18)),
        ("cobble_plaza", tile_cobble_plaza(19)),
    ]
    columns = 8
    rows = (len(tiles) + columns - 1) // columns
    sheet = new_canvas(columns * TILE, rows * TILE)
    manifest = {"tileSize": TILE, "columns": columns, "tiles": {}}
    for index, (name, img) in enumerate(tiles):
        x = (index % columns) * TILE
        y = (index // columns) * TILE
        sheet.paste(img, (x, y))
        manifest["tiles"][name] = index
    save(sheet, "tiles.png")
    return manifest


def build_props() -> None:
    props = {
        "oak": prop_oak(),
        "pine": prop_pine(),
        "rock": prop_rock(),
        "bush": prop_bush(),
        "cactus": prop_cactus(),
        "lamp": prop_lamp(),
        "well": prop_well(),
        "flowers": prop_flower_patch(),
        "bench": prop_bench(),
        "dry_bush": prop_dry_bush(),
    }
    columns = 5
    keys = list(props)
    rows = (len(keys) + columns - 1) // columns
    sheet = new_canvas(columns * TILE, rows * TILE)
    for index, name in enumerate(keys):
        x = (index % columns) * TILE
        y = (index // columns) * TILE
        sheet.paste(props[name], (x, y))
    save(sheet, "props.png")


def build_buildings() -> dict:
    data = {
        "house": building_house(),
        "tavern": building_tavern(),
        "workshop": building_workshop(),
        "tower": building_tower(),
        "farm": building_farm(),
    }
    manifest = {"buildings": {}}
    for name, img in data.items():
        save(img, f"buildings/{name}.png")
        manifest["buildings"][name] = {"width": img.size[0], "height": img.size[1]}
    return manifest


def build_agents() -> dict:
    frame_w, frame_h = AGENT_W, AGENT_H
    columns = 2  # idle, walking
    sheet = new_canvas(columns * frame_w, len(AGENT_PALETTES) * frame_h)
    for index, palette in enumerate(AGENT_PALETTES):
        for frame, walking in enumerate((False, True)):
            img = agent_frame(palette, walking)
            sheet.paste(img, (frame * frame_w, index * frame_h))
    save(sheet, "agents.png")
    return {"frameWidth": frame_w, "frameHeight": frame_h, "count": len(AGENT_PALETTES)}


def build_icons() -> dict:
    icons = {
        "heart": ("heart", "red"),
        "energy": ("bolt", "amber"),
        "happy": ("star", "green"),
        "weather": ("rain", "blue"),
        "disaster": ("monster", "red"),
        "festival": ("gift", "amber"),
        "resource": ("gem", "cyan"),
        "custom": ("spark", "purple"),
    }
    keys = list(icons)
    size = 16
    sheet = new_canvas(len(keys) * size, size)
    manifest: dict[str, int] = {}
    for index, name in enumerate(keys):
        map_name, tint = icons[name]
        icon = draw_icon(ICON_MAPS[map_name], tint)
        icon = icon.resize((icon.size[0] * 2, icon.size[1] * 2), Image.NEAREST)
        canvas = new_canvas(size, size)
        canvas.paste(icon, ((size - icon.size[0]) // 2, (size - icon.size[1]) // 2))
        sheet.paste(canvas, (index * size, 0))
        manifest[name] = index
    save(sheet, "icons.png")
    return {"frameWidth": size, "frameHeight": size, "icons": manifest}


def build_selection() -> None:
    ring = new_canvas(TILE, TILE)
    draw = ImageDraw.Draw(ring)
    for a in range(0, 360, 6):  # dashed ring
        rad = math.radians(a)
        for r_off, col, thick in ((0, "amber", 2), (2, "window", 1)):
            x = 16 + math.cos(rad) * (13 - r_off)
            y = 16 + math.sin(rad) * (11 - r_off)
            for t in range(thick):
                draw.point((int(round(x)), int(round(y)) + t), fill=color(col))
    # corner ticks
    for cx, cy in ((3, 3), (28, 3), (3, 28), (28, 28)):
        draw.point((cx, cy), fill=color("white"))
    save(ring, "ui/selection.png")

    bubble = new_canvas(120, 44)
    draw = ImageDraw.Draw(bubble)
    rect(draw, 3, 2, 114, 32, "black", 240)
    outline_rect(draw, 3, 2, 114, 32, "blue")
    rect(draw, 5, 4, 110, 1, "cyan", 160)
    # tail
    draw.polygon([(24, 34), (34, 34), (26, 42)], fill=color("black", 240))
    draw.line([(24, 34), (26, 42)], fill=color("blue"))
    draw.line([(34, 34), (26, 42)], fill=color("blue"))
    save(bubble, "ui/bubble.png")


def main() -> None:
    print(f"Generating assets into {OUT}")
    manifest: dict = {"tileSize": TILE}
    manifest.update(build_tileset())
    build_props()
    manifest.update(build_buildings())
    manifest.update(build_agents())
    manifest.update(build_icons())
    build_selection()

    out_path = OUT / "manifest.json"
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"  -> {out_path.relative_to(ROOT)}")
    print("Done.")


if __name__ == "__main__":
    main()
