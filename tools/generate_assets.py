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
    "outline_soft": "#1f1a3a",
    # grass
    "grass": "#4a7c2a",
    "grass_dark": "#3a6120",
    "grass_light": "#6a9c3a",
    "grass_deep": "#2f5a1e",
    # forest floor
    "forest": "#2a5c1a",
    "forest_dark": "#1d4412",
    "forest_light": "#3d7a26",
    # water
    "water": "#1a4a7a",
    "water_deep": "#123a62",
    "water_light": "#2f6fae",
    "water_foam": "#8fc3e8",
    # sand / desert
    "sand": "#c2a85c",
    "sand_dark": "#a88a40",
    "sand_light": "#e0c880",
    # mountain
    "rock": "#6a6a6a",
    "rock_dark": "#4a4a4a",
    "rock_light": "#8a8a8a",
    "snow": "#e8ecf4",
    # city
    "cobble": "#5f5f70",
    "cobble_dark": "#47475a",
    "cobble_light": "#7a7a8f",
    # dirt path
    "dirt": "#7a5a34",
    "dirt_dark": "#5c4226",
    "dirt_light": "#94724a",
    # wood / buildings
    "wood": "#7a4a20",
    "wood_dark": "#5a3418",
    "wood_light": "#9a6234",
    "plaster": "#d8c9a3",
    "plaster_dark": "#b8a880",
    "roof": "#b9432f",
    "roof_dark": "#8c2f20",
    "roof_light": "#d8624a",
    "roof_blue": "#3b5a8c",
    "roof_blue_dark": "#29406a",
    "window": "#ffcc55",
    "window_dark": "#b98a20",
    "door": "#4a2c14",
    # leaves
    "leaf": "#2f7a24",
    "leaf_dark": "#1d5a18",
    "leaf_light": "#46a033",
    "leaf_pine": "#256b2c",
    "leaf_pine_dark": "#18491e",
    "leaf_pine_light": "#358a3e",
    # misc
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


def speckle(
    draw: ImageDraw.ImageDraw,
    rnd: random.Random,
    x0: int,
    y0: int,
    w: int,
    h: int,
    colors: list[str],
    density: float,
) -> None:
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            if rnd.random() < density:
                draw.point((x, y), fill=color(rnd.choice(colors)))


def noise_fill(size: int, base: str, variants: list[str], density: float, seed: int) -> Image.Image:
    img = new_canvas(size, size)
    draw = SafeDraw(img)
    rect(draw, 0, 0, size, size, base)
    rnd = random.Random(seed)
    speckle(draw, rnd, 0, 0, size, size, variants, density)
    return img


# --------------------------------------------------------------------------- #
# Terrain tiles                                                                #
# --------------------------------------------------------------------------- #
def tile_grass(seed: int) -> Image.Image:
    img = noise_fill(TILE, "grass", ["grass_dark", "grass_light"], 0.22, seed)
    draw = SafeDraw(img)
    rnd = random.Random(seed + 99)
    # little tufts
    for _ in range(6):
        x = rnd.randint(1, TILE - 3)
        y = rnd.randint(1, TILE - 4)
        draw.point((x, y), fill=color("grass_light"))
        draw.point((x, y - 1), fill=color("grass_light"))
        draw.point((x + 1, y), fill=color("grass_deep"))
    return img


def tile_grass_flowers(seed: int) -> Image.Image:
    img = tile_grass(seed)
    draw = SafeDraw(img)
    rnd = random.Random(seed + 7)
    petals = ["red", "amber", "white", "pink"]
    for _ in range(5):
        x = rnd.randint(2, TILE - 3)
        y = rnd.randint(2, TILE - 3)
        c = rnd.choice(petals)
        draw.point((x, y), fill=color(c))
        draw.point((x - 1, y), fill=color(c))
        draw.point((x + 1, y), fill=color(c))
        draw.point((x, y - 1), fill=color(c))
        draw.point((x, y + 1), fill=color(c))
        draw.point((x, y + 2), fill=color("grass_deep"))
    return img


def tile_forest_floor(seed: int) -> Image.Image:
    img = noise_fill(TILE, "forest", ["forest_dark", "forest_light"], 0.25, seed)
    draw = SafeDraw(img)
    rnd = random.Random(seed + 3)
    for _ in range(4):  # fallen leaves / twigs
        x = rnd.randint(1, TILE - 4)
        y = rnd.randint(1, TILE - 4)
        rect(draw, x, y, 2, 1, "wood")
    return img


def tile_sand(seed: int) -> Image.Image:
    img = noise_fill(TILE, "sand", ["sand_dark", "sand_light"], 0.16, seed)
    draw = SafeDraw(img)
    rnd = random.Random(seed + 11)
    for _ in range(3):  # dune ripples
        y = rnd.randint(3, TILE - 4)
        x = rnd.randint(1, TILE - 12)
        for i in range(rnd.randint(6, 11)):
            draw.point((x + i, y + (i % 3 == 0)), fill=color("sand_dark"))
    return img


def tile_rock(seed: int) -> Image.Image:
    img = noise_fill(TILE, "rock", ["rock_dark", "rock_light"], 0.2, seed)
    draw = SafeDraw(img)
    rnd = random.Random(seed + 5)
    for _ in range(4):  # cracks
        x, y = rnd.randint(2, TILE - 6), rnd.randint(2, TILE - 6)
        length = rnd.randint(4, 8)
        for i in range(length):
            draw.point((x + i, y + (i // 2) % 2), fill=color("rock_dark"))
    # snow cap on the top edge
    for x in range(TILE):
        if rnd.random() < 0.5:
            draw.point((x, rnd.randint(0, 2)), fill=color("snow"))
    return img


def tile_cobble(seed: int) -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 0, 0, TILE, TILE, "cobble_dark")
    rnd = random.Random(seed + 17)
    for row in range(4):
        for col in range(4):
            x = col * 8 + (4 if row % 2 else 0)
            y = row * 8
            x %= TILE
            tone = rnd.choice(["cobble", "cobble", "cobble_light"])
            rect(draw, x, y, 7, 7, tone)
            rect(draw, x, y, 7, 1, "cobble_light")
    return img


def tile_dirt(seed: int) -> Image.Image:
    img = noise_fill(TILE, "dirt", ["dirt_dark", "dirt_light"], 0.2, seed)
    draw = SafeDraw(img)
    rnd = random.Random(seed + 23)
    for _ in range(7):  # pebbles
        x, y = rnd.randint(1, TILE - 2), rnd.randint(1, TILE - 2)
        draw.point((x, y), fill=color("rock_light"))
    return img


def tile_water(frame: int) -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 0, 0, TILE, TILE, "water")
    rnd = random.Random(42 + frame)
    speckle(draw, rnd, 0, 0, TILE, TILE, ["water_deep", "water_light"], 0.12)
    # wave lines (shifted per frame)
    for row in range(4):
        y = row * 8 + (4 if frame else 0)
        y %= TILE
        offset = (row * 5 + frame * 4) % TILE
        for i in range(0, TILE, 8):
            x = (i + offset) % TILE
            for k in range(4):
                xx = (x + k) % TILE
                draw.point((xx, (y + (1 if k in (1, 2) else 0)) % TILE), fill=color("water_foam", 150))
    return img


# --------------------------------------------------------------------------- #
# Props                                                                        #
# --------------------------------------------------------------------------- #
def prop_oak() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    # trunk
    rect(draw, 14, 20, 5, 10, "wood")
    rect(draw, 14, 20, 2, 10, "wood_light")
    rect(draw, 18, 20, 1, 10, "wood_dark")
    rect(draw, 12, 27, 3, 3, "wood_dark")  # root
    rect(draw, 19, 28, 3, 2, "wood_dark")
    # canopy (layered ellipses)
    draw.ellipse([4, 4, 28, 24], fill=color("leaf"))
    draw.ellipse([6, 2, 26, 18], fill=color("leaf_light"))
    draw.ellipse([10, 6, 24, 20], fill=color("leaf"))
    draw.ellipse([3, 8, 14, 22], fill=color("leaf_dark"))
    # dithered shading + outline
    rnd = random.Random(1)
    for _ in range(60):
        x, y = rnd.randint(5, 27), rnd.randint(4, 23)
        if draw.im.getpixel((x, y))[:3] == hex_rgb(PAL["leaf"]):
            draw.point((x, y), fill=color(rnd.choice(["leaf_light", "leaf_dark"])))
    outline_ellipse(draw, 4, 4, 28, 24)
    return img


def prop_pine() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 14, 24, 5, 8, "wood")
    rect(draw, 14, 24, 2, 8, "wood_light")
    tiers = [(6, 24, 26, 12), (8, 18, 24, 8), (11, 12, 21, 6), (13, 7, 19, 5)]
    for i, (x0, y0, x1, y1) in enumerate(tiers):
        shade = "leaf_pine" if i % 2 == 0 else "leaf_pine_light"
        draw.polygon([( (x0 + x1) // 2, y0 - 6), (x1, y0), (x0, y0)], fill=color(shade))
    draw.polygon([(16, 2), (24, 14), (8, 14)], fill=color("leaf_pine"))
    draw.polygon([(16, 2), (16, 14), (8, 14)], fill=color("leaf_pine_dark"))
    outline_tri(draw, 16, 2, 24, 14, 8, 14)
    return img


def outline_ellipse(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int) -> None:
    outline = color("outline")
    for a in range(0, 360, 4):
        rad = math.radians(a)
        cx = (x0 + x1) / 2 + math.cos(rad) * (x1 - x0) / 2
        cy = (y0 + y1) / 2 + math.sin(rad) * (y1 - y0) / 2
        draw.point((int(round(cx)), int(round(cy))), fill=outline)


def outline_tri(draw: ImageDraw.ImageDraw, ax: int, ay: int, bx: int, by: int, cx: int, cy: int) -> None:
    for (x1, y1, x2, y2) in ((ax, ay, bx, by), (bx, by, cx, cy), (cx, cy, ax, ay)):
        steps = max(abs(x2 - x1), abs(y2 - y1), 1)
        for i in range(steps + 1):
            x = x1 + (x2 - x1) * i // steps
            y = y1 + (y2 - y1) * i // steps
            draw.point((x, y), fill=color("outline"))


def prop_rock() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    draw.polygon([(6, 26), (9, 14), (16, 10), (24, 16), (26, 26)], fill=color("rock"))
    draw.polygon([(9, 14), (16, 10), (17, 18), (11, 22)], fill=color("rock_light"))
    draw.polygon([(17, 18), (24, 16), (26, 26), (15, 26)], fill=color("rock_dark"))
    outline_tri(draw, 6, 26, 9, 14, 16, 10)
    outline_tri(draw, 16, 10, 24, 16, 26, 26)
    rect(draw, 6, 26, 20, 1, "outline")
    return img


def prop_bush() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    draw.ellipse([7, 14, 25, 28], fill=color("leaf_dark"))
    draw.ellipse([9, 13, 23, 24], fill=color("leaf"))
    draw.ellipse([11, 14, 19, 20], fill=color("leaf_light"))
    draw.point((13, 17), fill=color("red"))
    draw.point((19, 19), fill=color("red"))
    draw.point((16, 22), fill=color("red"))
    outline_ellipse(draw, 7, 14, 25, 28)
    return img


def prop_cactus() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 14, 8, 6, 20, "leaf_pine")
    rect(draw, 14, 8, 2, 20, "leaf_pine_light")
    rect(draw, 8, 14, 6, 4, "leaf_pine")
    rect(draw, 8, 10, 4, 6, "leaf_pine")
    rect(draw, 20, 18, 5, 4, "leaf_pine")
    rect(draw, 22, 14, 3, 6, "leaf_pine")
    outline_rect(draw, 14, 8, 6, 20)
    outline_rect(draw, 8, 10, 6, 8)
    outline_rect(draw, 20, 14, 5, 8)
    draw.point((17, 6), fill=color("pink"))
    return img


def prop_lamp() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 15, 12, 3, 16, "rock_dark")
    rect(draw, 12, 6, 9, 7, "window")
    rect(draw, 12, 6, 9, 2, "amber")
    outline_rect(draw, 12, 6, 9, 7)
    outline_rect(draw, 15, 12, 3, 16)
    rect(draw, 11, 27, 11, 3, "rock_dark")
    return img


def prop_well() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 6, 18, 20, 10, "cobble")
    outline_rect(draw, 6, 18, 20, 10)
    rect(draw, 6, 18, 20, 3, "cobble_light")
    rect(draw, 8, 8, 2, 12, "wood")
    rect(draw, 22, 8, 2, 12, "wood")
    draw.polygon([(6, 10), (16, 3), (26, 10)], fill=color("roof"))
    outline_tri(draw, 6, 10, 16, 3, 26, 10)
    rect(draw, 14, 12, 4, 6, "water_light")
    return img


def prop_flower_patch() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rnd = random.Random(9)
    for _ in range(7):
        x, y = rnd.randint(3, 28), rnd.randint(6, 28)
        rect(draw, x, y + 1, 1, 3, "grass_deep")
        c = rnd.choice(["red", "amber", "pink", "white", "purple"])
        draw.point((x, y), fill=color(c))
        draw.point((x - 1, y), fill=color(c))
        draw.point((x + 1, y), fill=color(c))
    return img


# --------------------------------------------------------------------------- #
# Buildings                                                                    #
# --------------------------------------------------------------------------- #
def building_house() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 5, 14, 22, 15, "plaster")
    rect(draw, 5, 14, 22, 2, "plaster_dark")
    # beams
    for x in (5, 15, 26):
        rect(draw, x, 14, 1, 15, "wood_dark")
    rect(draw, 5, 21, 22, 1, "wood_dark")
    # roof
    draw.polygon([(3, 15), (16, 4), (29, 15)], fill=color("roof"))
    draw.polygon([(3, 15), (16, 4), (16, 15)], fill=color("roof_light"))
    outline_tri(draw, 3, 15, 16, 4, 29, 15)
    rect(draw, 3, 14, 26, 1, "outline")
    # door + windows
    rect(draw, 14, 21, 6, 8, "door")
    rect(draw, 15, 22, 4, 7, "wood")
    draw.point((18, 25), fill=color("amber"))
    rect(draw, 8, 17, 5, 5, "window")
    outline_rect(draw, 8, 17, 5, 5)
    rect(draw, 22, 17, 5, 5, "window")
    outline_rect(draw, 22, 17, 5, 5)
    return img


def building_tavern() -> Image.Image:
    size = 48
    img = new_canvas(size, size)
    draw = SafeDraw(img)
    rect(draw, 4, 22, 40, 24, "wood")
    rect(draw, 4, 22, 40, 3, "wood_light")
    for x in (4, 20, 43):
        rect(draw, x, 22, 2, 24, "wood_dark")
    # roof
    draw.polygon([(2, 23), (24, 6), (46, 23)], fill=color("roof"))
    draw.polygon([(2, 23), (24, 6), (24, 23)], fill=color("roof_light"))
    outline_tri(draw, 2, 23, 24, 6, 46, 23)
    rect(draw, 2, 22, 44, 2, "outline")
    # sign board
    rect(draw, 34, 26, 12, 8, "plaster")
    outline_rect(draw, 34, 26, 12, 8)
    draw.ellipse([37, 28, 43, 34], fill=color("roof"))
    rect(draw, 39, 28, 2, 6, "roof_dark")
    # windows + door
    for x in (9, 27):
        rect(draw, x, 27, 7, 6, "window")
        outline_rect(draw, x, 27, 7, 6)
        rect(draw, x + 3, 27, 1, 6, "window_dark")
    rect(draw, 17, 34, 12, 12, "door")
    rect(draw, 19, 36, 8, 10, "wood_light")
    draw.point((25, 41), fill=color("amber"))
    return img


def building_workshop() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 4, 15, 24, 14, "cobble")
    rect(draw, 4, 15, 24, 2, "cobble_light")
    draw.polygon([(2, 16), (16, 6), (30, 16)], fill=color("roof_blue"))
    draw.polygon([(2, 16), (16, 6), (16, 16)], fill=color("roof_blue_dark"))
    outline_tri(draw, 2, 16, 16, 6, 30, 16)
    rect(draw, 2, 15, 28, 1, "outline")
    # chimney
    rect(draw, 22, 4, 5, 8, "cobble_dark")
    outline_rect(draw, 22, 4, 5, 8)
    # forge window (glowing)
    rect(draw, 7, 19, 7, 6, "window")
    outline_rect(draw, 7, 19, 7, 6)
    rect(draw, 7, 23, 7, 2, "roof")
    # big door
    rect(draw, 17, 20, 9, 9, "wood_dark")
    rect(draw, 18, 21, 7, 8, "wood")
    for i in range(3):
        rect(draw, 18, 22 + i * 2, 7, 1, "wood_dark")
    return img


def building_tower() -> Image.Image:
    img = new_canvas(TILE, 48)
    draw = SafeDraw(img)
    rect(draw, 8, 12, 16, 34, "cobble")
    rect(draw, 8, 12, 3, 34, "cobble_light")
    rect(draw, 21, 12, 3, 34, "cobble_dark")
    # battlements
    for i, x in enumerate(range(6, 26, 5)):
        if i % 2 == 0:
            rect(draw, x, 6, 4, 7, "cobble")
    rect(draw, 6, 11, 20, 3, "cobble_dark")
    outline_rect(draw, 6, 6, 20, 40)
    # banner
    rect(draw, 12, 16, 8, 10, "red")
    rect(draw, 12, 16, 8, 2, "roof_light")
    rect(draw, 15, 16, 1, 10, "roof_dark")
    # window + gate
    rect(draw, 14, 30, 5, 6, "window")
    outline_rect(draw, 14, 30, 5, 6)
    rect(draw, 12, 39, 8, 7, "door")
    draw.arc([12, 35, 20, 43], 180, 360, fill=color("outline"))
    return img


def building_farm() -> Image.Image:
    img = new_canvas(TILE, TILE)
    draw = SafeDraw(img)
    rect(draw, 0, 0, TILE, TILE, "dirt")
    # furrows with crops
    for row in range(4):
        y = 3 + row * 7
        rect(draw, 2, y, 28, 3, "dirt_dark")
        for x in range(4, 29, 5):
            rect(draw, x, y - 2, 2, 3, "leaf_light")
            draw.point((x, y - 3), fill=color("leaf"))
            draw.point((x + 1, y - 3), fill=color("leaf"))
    # fence
    for x in range(0, TILE, 6):
        rect(draw, x, 27, 2, 5, "wood")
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


def agent_frame(pal: dict[str, str], walking: bool) -> Image.Image:
    img = new_canvas(AGENT_W, AGENT_H)
    d = SafeDraw(img)
    skin = "#eec39a"
    skin_shadow = "#d3a173"
    mouth = "#c07a5a"

    # --- head ---
    rect(d, 4, 3, 8, 7, skin)              # face
    rect(d, 4, 9, 8, 1, skin_shadow)       # chin shade
    rect(d, 3, 2, 10, 2, pal["H"])         # hair cap
    rect(d, 3, 4, 1, 4, pal["H"])          # hair sides
    rect(d, 12, 4, 1, 4, pal["H"])
    rect(d, 4, 4, 2, 2, pal["H"])          # fringe
    rect(d, 10, 4, 2, 1, pal["H"])
    # eyes
    rect(d, 5, 6, 2, 2, "#141026")
    rect(d, 9, 6, 2, 2, "#141026")
    d.point((5, 6), fill=color("white"))
    d.point((9, 6), fill=color("white"))
    # mouth
    rect(d, 7, 9, 2, 1, mouth)

    # --- torso ---
    rect(d, 4, 11, 8, 6, pal["B"])
    rect(d, 4, 11, 8, 1, pal["A"])         # collar
    rect(d, 4, 16, 8, 1, pal["A"])         # belt
    rect(d, 4, 17, 8, 1, "outline_soft")   # hip shade

    # --- arms (swing on the walking frame) ---
    left_arm_y = 13 if walking else 12
    right_arm_y = 11 if walking else 12
    rect(d, 2, left_arm_y, 2, 4, pal["B"])
    rect(d, 2, left_arm_y + 4, 2, 1, skin)
    rect(d, 12, right_arm_y, 2, 4, pal["B"])
    rect(d, 12, right_arm_y + 4, 2, 1, skin)

    # --- legs + boots ---
    pants = pal["P"]
    boots = pal["F"]
    if walking:
        rect(d, 4, 17, 3, 3, pants)        # raised leg
        rect(d, 4, 20, 3, 2, boots)
        rect(d, 9, 18, 3, 4, pants)        # planted leg
        rect(d, 9, 22, 3, 2, boots)
    else:
        rect(d, 4, 18, 3, 4, pants)
        rect(d, 4, 22, 3, 2, boots)
        rect(d, 9, 18, 3, 4, pants)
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
    ],
    "monster": [
        ".OOOOOO.",
        "OEOOOOEO",
        "OEOOOOEO",
        "OOOOOOOO",
        "O.OO.OO.",
        "OO....OO",
    ],
    "gift": [
        ".OOOOOO.",
        "OOOOOOOO",
        "OOO..OOO",
        "OOOOOOOO",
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
    ],
    "spark": [
        "...O....",
        "..OOO...",
        ".OOOOOO.",
        "..OOOO..",
        "..OOOO..",
        ".OO..OO.",
    ],
}


def draw_icon(rows: list[str], tint: str) -> Image.Image:
    w = max(len(r) for r in rows)
    h = len(rows)
    img = new_canvas(w, h)
    draw = SafeDraw(img)
    stamp(draw, 0, 0, rows, {"O": tint, "H": "white"})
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
        ("rock_snow", tile_rock(13)),
        ("sand_ripple", tile_sand(14)),
        ("cobble_alt", tile_cobble(15)),
        ("forest_floor_alt", tile_forest_floor(16)),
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
    }
    columns = 4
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
        canvas = new_canvas(size, size)
        canvas.paste(icon, ((size - icon.size[0]) // 2, (size - icon.size[1]) // 2))
        sheet.paste(canvas, (index * size, 0))
        manifest[name] = index
    save(sheet, "icons.png")
    return {"frameWidth": size, "frameHeight": size, "icons": manifest}


def build_selection() -> None:
    ring = new_canvas(TILE, TILE)
    draw = ImageDraw.Draw(ring)
    for a in range(0, 360, 2):
        rad = math.radians(a)
        x = 16 + math.cos(rad) * 13
        y = 16 + math.sin(rad) * 11
        draw.point((int(round(x)), int(round(y))), fill=color("amber"))
        draw.point((int(round(x)), int(round(y)) + 1), fill=color("window", 160))
    save(ring, "ui/selection.png")

    bubble = new_canvas(120, 44)
    draw = ImageDraw.Draw(bubble)
    rect(draw, 2, 2, 116, 34, "black", 235)
    outline_rect(draw, 2, 2, 116, 34, "blue")
    # tail
    rect(draw, 24, 36, 10, 4, "black", 235)
    rect(draw, 24, 36, 4, 4, "blue")
    rect(draw, 30, 36, 4, 1, "blue")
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
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  -> {out_path.relative_to(ROOT)}")
    print("Done.")


if __name__ == "__main__":
    main()
