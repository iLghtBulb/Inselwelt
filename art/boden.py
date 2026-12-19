"""Erzeugt die vier Bodenkarten. Nur für die Grafikentwicklung: Pillow + NumPy."""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from insel import (FORDS, FORD_HALF_WIDTH, HILL, LAKES, MAP_EDGE, MEADOWS,
                   SOURCE, brook, coast, lake_level, river_width, sand_width)

SIZE = 2000
SCALE = SIZE / (2 * MAP_EDGE)
ASSETS = ROOT / "assets"
rng = np.random.default_rng(1282)


def noise(patch):
    side = 1100 // patch
    data = rng.random((side, side), dtype=np.float32) * 2 - 1
    return np.asarray(Image.fromarray(data).resize((SIZE, SIZE), Image.Resampling.BICUBIC))


def rgb(value):
    return np.array(tuple(bytes.fromhex(value)), dtype=np.int16)


def paint(layer, mask, color, variation=0):
    if isinstance(variation, np.ndarray):
        tint = variation[mask, None].astype(np.int16)
        layer[mask] = (rgb(color) + tint).clip(0, 255)
    else:
        layer[mask] = rgb(color) + variation


def xy(x, y):
    return round(x * SCALE + SIZE / 2), round(y * SCALE + SIZE / 2)


def draw_fords(draw):
    """Unregelmäßige Kiesel im seichten Wasser markieren die beiden Übergänge."""
    for _, fy in FORDS:
        for dx, dy, size in [(-14, 7, 4), (-11, -9, 2), (-4, 3, 5),
                             (5, -2, 4), (13, 1, 4), (9, 14, 2), (4, -14, 3)]:
            row = fy + dy
            u, v = xy(brook(row) + dx, row)
            w, h = round(size * SCALE), max(1, round(size * SCALE * .65))
            draw.line((u-w-2, v+h+1, u+w+2, v+h+1), "#eaffdc")
            draw.ellipse((u-w-1, v-h, u+w+1, v+h+1), "#4d928a")
            draw.ellipse((u-w, v-h, u+w, v+h), "#ac9b74")
            draw.ellipse((u-w, v-h, u+w-1, v+h-1), "#dfcb91")
            draw.line((u-w+1, v-h, u, v-h), "#fff5cc")


axis = (np.arange(SIZE, dtype=np.float32) - SIZE / 2) / SCALE
x, y = axis[None, :], axis[:, None]
distance = np.hypot(x, y)
angle = np.arctan2(y, x)
big, medium, small, tiny = [noise(i) for i in (76, 24, 8, 3)]
dust = noise(1)
texture = 3 * big + 4 * medium + small * 1.8 + tiny * 2 + dust * 2.4
shore = distance - coast(angle, np)
shallows = shore + big * 38 + medium * 15 + small * 5 + tiny * 2
edge = shore + sand_width(angle, np) + medium * 12 + small * 7 + tiny * 3
swirl = np.sin(angle * 44 + 2 * medium)
waterline = shore - 6 - 4 * swirl + 2 * tiny
base = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
paint(base, distance >= 0, "136986", texture)
for threshold, color in [(192,"157c92"), (134,"1b8fa1"), (92,"1da7ad"), (56,"35c6bc"), (30,"64dcc6")]:
    paint(base, shallows < threshold, color, texture)
paint(base, (waterline < 34) & (waterline > 30) & (medium > -.2), "9fe8d3")
paint(base, (waterline < 12), "98eacf", texture)
paint(base, (waterline < 7), "ddffda", texture)
paint(base, shore < 0, "d49c59", texture)
paint(base, shore < -5, "f3cd79", texture)
paint(base, shore < -10, "ffe09a", texture * 1.45)
del angle, swirl, waterline
grass = edge < -8
blotch = .62 * big + .45 * medium + .24 * small + .08 * tiny
meadow = np.minimum.reduce([((x-cx)/w)**2 + ((y-cy)/h)**2 for cx,cy,w,h in MEADOWS]) + .26 * small + .11 * medium
forest = ((x-470)/345)**2 + ((y+400)/382)**2 + .2 * medium
hill = np.hypot((x-HILL[0])/1.08, y-HILL[1]) + medium * 15 + small * 5 + big * 20
river = np.where(y < SOURCE[1], 999, np.abs(x - brook(y, np)) - river_width(y, np))
spring = np.hypot(x - SOURCE[0], y - SOURCE[1]) - 36
lakes = np.minimum.reduce([lake_level(x, y, lake, np) * 160 for lake in LAKES])
fresh = np.minimum(np.minimum(river, spring), lakes) + tiny * 1.3
ford_distance = np.minimum.reduce([np.abs(y - fy) for _, fy in FORDS]) - FORD_HALF_WIDTH
ford = (river < 0) & (ford_distance + tiny * 3 <= 0)
tufts = grass & (fresh > 9)
del lakes, spring
palettes = {
    "spring": ["619f54","74b451","86c65b","96cd60","b2d96a","a2d755","b4e56d","4b9854"],
    "summer": ["609544","7aa940","95be44","aaca50","c3d95a","abce48","cee65a","478944"],
    "autumn": ["887d40","aa9844","beab51","d5b659","e5c972","e3bc5e","f0cd6b","82763e"],
    "winter": ["88afaf","a8c9ca","bddbdb","d3eae3","ebf7e6","c9e5e5","f2fff8","7caaac"],
}


def build(season, palette):
    layer = base.copy()
    rng2 = random.Random(433)
    paint(layer, edge < 0, "6c8748", texture)
    paint(layer, edge < -3, palette[0], texture)
    for low, idx in [(-2,1), (-.33,2), (.09,3), (.53,4)]:
        paint(layer, grass & (blotch >= low), palette[idx], texture)
    paint(layer, (meadow < 1) & grass, palette[5], texture)
    paint(layer, (meadow < .86) & (blotch > -.24) & grass, palette[6], texture)
    paint(layer, (forest < 1.05) & grass, palette[7], texture)
    for height in (184, 131, 80):
        paint(layer, hill < height, "815c43", texture * 1.8)
        paint(layer, hill < height - 6, "b78355", texture + np.sin(x / 4) * 9)
        paint(layer, hill < height - 17, "e0b56d", texture)
        paint(layer, hill < height - 22, palette[0], texture)
        paint(layer, hill < height - 26, palette[3], texture)
        paint(layer, hill < height - 33, palette[4], texture)
    inland = shore < 0
    for start, color in [(12, palette[0]), (7, "ae944f"), (3, "eed392"), (0, "8df1d5"), (-4,"40c9c3"), (-10,"1fabc0"), (-21,"178cac"), (-42,"1876a3"), (-67,"196995")]:
        level = fresh + (medium * 6 if start < -10 else 0)
        paint(layer, inland & (level <= start), color, texture)
    paint(layer, (river < 7) & (ford_distance < 1), "edd999", texture)
    paint(layer, ford, "85dec1", texture)
    paint(layer, ford & ((river > -5) | (tiny > .28)), "baefcb", texture)
    pic = Image.fromarray(layer)
    draw = ImageDraw.Draw(pic)
    for _ in range(47000):
        i, j = rng2.randrange(1,SIZE-5), rng2.randrange(1,SIZE-5)
        if tufts[j,i]:
            color = tuple(int(k) for k in layer[j,i])
            bright = tuple(min(255,k+25) for k in color)
            shade = tuple(max(0,k-24) for k in color)
            draw.line((i,j,i+3,j), shade)
            draw.line((i+1,j-1,i+1,j-2), bright)
            if meadow[j,i] < .93 and rng2.random() < .18 and season != "winter":
                draw.rectangle((i,j-3,i+1,j-2), rng2.choice(["#fff6b0","#ffffff","#ff9652","#fee15a"]))
        elif shore[j,i] < -7 and edge[j,i] > 4:
            draw.line((i,j,i+2,j),"#eac179")
        elif (fresh[j,i] < -9 or (4 < shore[j,i] < 118)) and rng2.random() < .45:
            draw.line((i,j,i+rng2.randrange(3,10),j), "#78dddc" if fresh[j,i] < -20 else "#b1f1d6")
    draw_fords(draw)
    alpha = np.clip((211 - shallows) * 2.2, 0, 255)
    alpha *= np.clip((MAP_EDGE - distance) / 36, 0, 1)
    pic.putalpha(Image.fromarray(alpha.astype("uint8")))
    # A limited palette keeps the terrain small and the pixel shapes crisp.
    pic = pic.quantize(colors=224, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    pic.save(ASSETS / (season + ".png"))


if __name__ == "__main__":
    for name, colors in palettes.items():
        build(name, colors)
