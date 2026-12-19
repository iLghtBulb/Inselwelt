"""Rebuild the island scenery sprites with Pillow, independently of the game."""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


ASSETS = Path(__file__).resolve().parents[1] / "assets"
WOOD = "#462f32"
STONE = "#343447"
LEAF = "#193e34"
SHADOW = (23, 54, 41, 90)

# Each ramp progresses from the shaded underside to sunlit leaf tips.
CANOPY = {
    "spring": [
        ("#154b3c", "#216447", "#2a844d", "#49a34c", "#78c14e", "#a9da55", "#dbec84"),
        ("#24523b", "#376d3a", "#508c41", "#6bac43", "#92c94c", "#c5e155", "#f0ee84"),
        ("#173f40", "#205348", "#247050", "#348b54", "#51a55a", "#85c958", "#b8e271"),
    ],
    "summer": [
        ("#13463b", "#1a5d40", "#237b43", "#359043", "#57b346", "#85ce4c", "#cce367"),
        ("#194736", "#296143", "#348346", "#54a33d", "#77bc42", "#a4d64e", "#daeb7b"),
        ("#123d40", "#174c45", "#19654a", "#268353", "#3fa254", "#6bbb56", "#a3d865"),
    ],
    "autumn": [
        ("#642f32", "#883934", "#af4933", "#d56436", "#ef8838", "#ffac4b", "#ffdc76"),
        ("#684333", "#8d5427", "#ad7327", "#d6972e", "#efb739", "#ffdb59", "#fff195"),
        ("#243e39", "#2c5543", "#406946", "#608346", "#7d9d4c", "#aeba50", "#e0d869"),
    ],
    "winter": [
        ("#263e53", "#375874", "#527892", "#80abc5", "#b3d5e0", "#e2f5f3", "#fffefa"),
        ("#304552", "#43677a", "#619199", "#8db4c5", "#bdddde", "#e3f6f0", "#fffef8"),
        ("#173944", "#224e56", "#2e6567", "#60969e", "#a7cdd6", "#d9eff0", "#fffef9"),
    ],
}


def sprite(width, height):
    picture = Image.new("RGBA", (width, height))
    return picture, ImageDraw.Draw(picture)


def save(name, picture, border, shadows):
    """Keep shadows translucent and give the silhouette a sharp one-pixel rim."""
    layer, draw = sprite(*picture.size)
    for bounds in shadows:
        draw.ellipse(bounds, SHADOW)
    rim = Image.new("RGBA", picture.size, border)
    rim.putalpha(picture.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    layer.alpha_composite(rim)
    layer.alpha_composite(picture)
    layer.save(ASSETS / f"{name}.png", optimize=True)


def trunk(draw):
    draw.polygon([7, 26, 13, 30, 18, 30, 18, 22, 23, 24, 23, 31, 32, 24, 31, 30,
                  24, 35, 24, 40, 29, 43, 24, 43, 23, 45, 17, 44, 11, 45, 16, 40,
                  16, 35, 11, 33], WOOD)
    draw.polygon([10, 29, 18, 32, 20, 32, 21, 28, 22, 38, 26, 42, 22, 42, 20, 44,
                  18, 42, 14, 43, 18, 39, 18, 34], "#985a36")
    draw.line([14, 43, 18, 39, 18, 35], "#e7a24a")
    draw.line([20, 37, 20, 41, 19, 43], "#733d31")
    draw.line([22, 39, 23, 42], "#bf7539")


def leaves(draw, center, size, colors, level, rng):
    """Overlap irregular leaf clusters, with small groups of lit pixels on the left."""
    cx, cy = center
    rx, ry = size
    # Scale the same scalloped contour to create the outer lobes and inner tufts.
    contour = [(-10, 0), (-9, -5), (-5, -6), (-4, -9), (1, -10),
               (5, -8), (6, -6), (9, -5), (10, 0), (8, 2), (9, 5),
               (5, 8), (2, 8), (0, 10), (-5, 9), (-6, 6), (-9, 5)]
    shape = [(round(x * rx / 10) + rng.randint(-1, 0),
              round(y * ry / 10) + rng.randint(-1, 0)) for x, y in contour]
    for scale, dx, dy, shade in [(1, 0, 0, level), (.93, 0, -1, level + 1),
                                 (.77, -1, -2, level + 2), (.56, -2, -3, level + 3)]:
        points = [(cx + dx + round(scale * x), cy + dy + round(scale * y))
                  for x, y in shape]
        draw.polygon(points, colors[shade])
    for _ in range(rx * ry // 7):
        x = rng.randint(-rx + 1, rx - 1)
        y = rng.randint(-ry, ry - 2)
        if (x / rx) ** 2 + (y / ry) ** 2 > .85:
            continue
        shade = 3 if x + y < 0 else 1
        ink = colors[level + shade + rng.choice([-1, 0, 1])]
        draw.line([cx + x, cy + y, cx + x + 1, cy + y], ink)
        draw.point((cx + x + 2, cy + y - 1), ink)
    for dx, dy in [(-rx // 2, -ry // 2), (0, -ry + 2), (-rx + 2, -1)]:
        draw.line([cx + dx, cy + dy, cx + dx + 1, cy + dy - 1], colors[level + 4])


def deciduous(draw, kind, palette):
    rng = random.Random(574 + kind)
    if kind == 0:
        clusters = [
            (22, 25, 12, 11, 0), (11, 24, 8, 9, 0), (30, 22, 7, 8, 0),
            (28, 15, 8, 7, 1), (12, 15, 8, 8, 1), (19, 21, 9, 8, 1),
            (9, 22, 6, 5, 1), (24, 12, 7, 7, 1), (17, 10, 8, 7, 2),
        ]
    else:
        clusters = [
            (20, 26, 11, 10, 0), (29, 26, 8, 7, 0), (12, 26, 9, 7, 1),
            (28, 19, 7, 7, 0), (24, 13, 7, 8, 1), (20, 23, 8, 7, 1),
            (12, 19, 7, 6, 1), (17, 13, 7, 7, 1), (20, 9, 6, 6, 2),
        ]
    for x, y, rx, ry, level in clusters:
        leaves(draw, (x, y), (rx, ry), palette, level, rng)


def fir(draw, palette):
    levels = [(19, 38, 17), (14, 31, 14), (8, 24, 11), (2, 17, 8)]
    for top, bottom, radius in levels:
        def branch(points, shade):
            draw.polygon([(20 + round(x * radius / 16),
                           top + round(y * (bottom - top) / 18)) for x, y in points],
                         palette[shade])
        branch([(0, 0), (-16, 14), (-11, 14), (-12, 17), (-5, 15),
                (-2, 18), (3, 16), (8, 17), (8, 15), (14, 15),
                (13, 13), (16, 13)], 0)
        branch([(0, 0), (-10, 7), (-8, 8), (-15, 13), (-8, 12), (-9, 15),
                (-3, 13), (-2, 16), (4, 12), (7, 15), (6, 12), (12, 13),
                (9, 9), (14, 12), (7, 4)], 2)
        branch([(0, 0), (-9, 6), (-7, 6), (-15, 12), (-8, 10),
                (-9, 13), (-3, 9), (-2, 14), (2, 9), (3, 11),
                (7, 10), (6, 8), (12, 10)], 3)
        branch([(0, 0), (-8, 5), (-6, 6), (-13, 10), (-5, 7), (-7, 10),
                (-3, 8), (-2, 11), (1, 7), (6, 8)], 4)
        branch([(0, 0), (-4, 4), (-3, 4), (-10, 8), (-3, 6), (-1, 7), (1, 4)], 5)
        draw.line([19, top + 1, 17, top + 4], palette[6])
        draw.point((21, bottom - 6), palette[4])


def trees():
    for season, palettes in CANOPY.items():
        for kind, palette in enumerate(palettes):
            picture, draw = sprite(40, 48)
            trunk(draw)
            if kind == 2:
                fir(draw, palette)
            else:
                deciduous(draw, kind, palette)
            suffix = "" if season == "spring" else f"_{season}"
            save(f"tree{kind}{suffix}", picture, palette[0], [(5, 38, 37, 47)])


def boulder(draw, x, y, width, height, mirror=False):
    """An angular stone with a brightly lit shelf and a cool lower face."""
    colors = [STONE, "#505162", "#67697b", "#848798", "#aeb0b6", "#d7d4ca"]
    def facet(points, index):
        polygon = [(x + round((20 - dx if mirror else dx) * width / 20),
                    y + round(dy * height / 15)) for dx, dy in points]
        draw.polygon(polygon, colors[index])
    facet([(0, 11), (2, 5), (7, 0), (14, 0), (19, 5), (20, 11),
           (17, 14), (5, 15)], 0)
    facet([(1, 11), (3, 5), (7, 1), (14, 1), (18, 5), (19, 11),
           (16, 13), (5, 14)], 1)
    facet([(2, 10), (3, 5), (7, 1), (14, 1), (18, 6), (14, 8),
           (10, 12), (5, 13)], 3 if not mirror else 2)
    facet([(4, 5), (7, 1), (14, 1), (17, 5), (10, 7)], 4)
    facet([(10, 7), (17, 5), (16, 8), (9, 13)], 2 if not mirror else 3)
    facet([(3, 5), (7, 1), (12, 1), (7, 2), (5, 5)], 5)


def grass(draw, x, y):
    draw.polygon([x-4, y-2, x-2, y-1, x-2, y-4, x, y-1, x+3, y-4,
                  x+2, y, x-2, y], "#397646")
    draw.line([x-1, y-3, x, y-1], "#aacf5f")
    draw.line([x+3, y-4, x+1, y-2], "#dee974")


def little_plants():
    picture, draw = sprite(32, 22)
    boulder(draw, 11, 2, 17, 15, True)
    boulder(draw, 2, 8, 15, 10)
    boulder(draw, 21, 14, 8, 4)
    grass(draw, 16, 19)
    save("rock", picture, STONE, [(1, 13, 31, 21)])

    picture, draw = sprite(22, 17)
    rng = random.Random(684)
    for cx, cy, radius, level in [(10, 10, 5, 0), (15, 10, 5, 0),
                                   (7, 10, 5, 1), (11, 7, 5, 2)]:
        leaves(draw, (cx, cy), (radius, 4), CANOPY["spring"][0], level, rng)
    for x, y in [(4, 10), (12, 6), (15, 11)]:
        draw.rectangle([x, y, x+1, y+1], "#ec6b49")
        draw.point((x, y), "#ffba5d")
    save("bush", picture, LEAF, [(2, 12, 21, 16)])

    picture, draw = sprite(22, 17)
    for x, top, bend in [(5, 6, -4), (7, 5, 2), (10, 3, 3), (12, 9, -3),
                         (14, 5, 3), (16, 8, 4), (6, 10, -5)]:
        draw.polygon([x, 14, x+bend, top, x+2, 14], "#4f8644")
        draw.line([x, 13, x+bend, top], "#cce06c")
    for x, y in [(5, 2), (15, 3), (10, 5)]:
        draw.line([x+1, 13, x, y+2], "#93ac45")
        draw.rectangle([x-1, y, x, y+3], "#85472e")
        draw.line([x-1, y, x-1, y+1], "#edaf42")
    save("reeds", picture, "#28564a", [(2, 12, 21, 16)])


def cave():
    picture, draw = sprite(96, 74)
    # A broken ridge behind the entrance, then larger rocks around the arch.
    draw.polygon([4, 59, 10, 31, 31, 15, 58, 12, 74, 19, 88, 46, 90, 62,
                  70, 65, 26, 65], STONE)
    for stone in [(4, 27, 24, 33), (59, 16, 24, 33), (13, 14, 34, 30),
                  (28, 4, 27, 31), (42, 9, 25, 30), (26, 14, 34, 21)]:
        boulder(draw, *stone)
    draw.polygon([19, 59, 21, 39, 36, 24, 58, 24, 76, 42, 76, 62,
                  50, 64, 19, 63], "#493f4d")
    draw.polygon([24, 60, 25, 39, 38, 27, 57, 26, 70, 42, 72, 60], "#282434")
    draw.polygon([27, 59, 30, 44, 37, 35, 44, 33, 54, 35, 62, 44, 66, 59], "#121627")
    draw.polygon([19, 59, 40, 56, 68, 57, 73, 65, 21, 65], "#5c4a4b")
    draw.polygon([18, 61, 43, 58, 62, 59, 74, 65, 63, 66, 23, 66], "#92745a")
    draw.polygon([17, 64, 40, 61, 48, 62, 56, 61, 73, 62, 69, 68,
                  55, 66, 39, 68, 24, 67], "#d6ac72")
    for stone in [(14, 29, 21, 30), (23, 23, 16, 16), (30, 16, 27, 14),
                  (51, 21, 19, 16), (62, 28, 24, 29), (74, 37, 16, 22),
                  (9, 42, 21, 22), (65, 45, 19, 19), (3, 54, 17, 11),
                  (18, 56, 14, 11), (77, 52, 16, 14), (59, 60, 14, 7)]:
        boulder(draw, *stone, mirror=stone[0] > 45)
    for x, y in [(33, 62), (46, 65), (40, 63), (56, 63), (52, 61)]:
        draw.line([x, y, x+2, y], "#976f52")
        draw.point((x, y-1), "#f0d496")

    # Ground cover spills over the upper shelves, leaving the opening clear.
    rng = random.Random(64)
    for x, y, width in [(37, 6, 12), (21, 16, 9), (33, 20, 14),
                        (62, 22, 8), (69, 31, 9), (12, 45, 9), (76, 48, 8)]:
        for dx in range(width):
            top = y + round(abs(dx - width/2) / 3) + rng.randint(-1, 0)
            bottom = top + rng.randint(2, 4)
            if dx == 3:
                bottom += 3
            draw.line([x+dx, top, x+dx, bottom], "#356345")
            draw.line([x+dx, top, x+dx, top + 1], "#81ad4d")
            if rng.random() < 0.6:
                draw.point((x+dx, top), "#c3d76b")
    for x, y in [(8, 60), (13, 66), (24, 68), (30, 66), (67, 68), (75, 65), (91, 61)]:
        grass(draw, x, y)
    save("cave", picture, "#323445", [(1, 52, 95, 73)])


def tent(draw, x, y, scale, hue):
    wall, fabric, sunny, seam = hue
    def coords(points):
        return [(x+round(dx*scale), y+round(dy*scale)) for dx, dy in points]

    # Front edge and a three-quarter view of the roof.
    draw.polygon(coords([(0, 29), (15, 0), (33, 3), (49, 32),
                         (30, 35), (3, 32)]), WOOD)
    draw.polygon(coords([(16, 1), (32, 4), (47, 31), (30, 33)]), wall)
    draw.polygon(coords([(16, 1), (32, 4), (45, 27), (29, 30)]), fabric)
    draw.polygon(coords([(16, 1), (31, 4), (39, 16), (30, 12),
                         (28, 14), (23, 8), (24, 12), (20, 9)]), sunny)
    draw.polygon(coords([(29, 27), (26, 18), (30, 24), (35, 21), (33, 29)]), sunny)
    draw.line(coords([(16, 2), (32, 4), (41, 20)]), seam)
    draw.line(coords([(22, 3), (35, 27)]), sunny)
    draw.line(coords([(31, 5), (43, 28)]), sunny)
    draw.line(coords([(30, 33), (46, 31)]), "#a26437")

    draw.polygon(coords([(1, 29), (15, 1), (29, 33), (15, 32)]), sunny)
    draw.polygon(coords([(2, 29), (15, 2), (7, 26), (10, 23), (7, 31)]), seam)
    draw.polygon(coords([(5, 30), (15, 5), (25, 32)]), wall)
    draw.polygon(coords([(8, 30), (15, 8), (24, 32)]), WOOD)
    draw.polygon(coords([(11, 30), (15, 12), (16, 25), (22, 31)]), "#282337")
    draw.polygon(coords([(15, 9), (13, 22), (9, 24), (10, 26), (4, 30)]), fabric)
    draw.polygon(coords([(15, 5), (24, 23), (27, 31), (19, 24)]), fabric)
    draw.line(coords([(15, 4), (24, 24), (28, 32)]), seam)
    draw.line(coords([(6, 23), (12, 24)]), "#8f4833")
    draw.line(coords([(20, 23), (25, 22)]), "#8f4833")
    draw.line(coords([(14, 0), (16, 0), (16, 2)]), WOOD)
    draw.line(coords([(2, 29), (3, 32), (3, 33)]), WOOD)
    draw.line(coords([(29, 31), (29, 35)]), WOOD)
    draw.line(coords([(46, 29), (46, 33)]), WOOD)


def log(draw, x, y):
    draw.polygon([x, y+2, x+9, y-2, x+13, y, x+13, y+4, x+3,
                  y+8, x, y+6], WOOD)
    draw.line([x+3, y+4, x+11, y+1], "#b2703b", 3)
    draw.line([x+3, y+3, x+10, y], "#d99b4d")
    draw.ellipse([x, y+2, x+5, y+7], "#f2c56b", WOOD)
    draw.line([x+2, y+4, x+3, y+5], "#ac6637")


def camp():
    picture, draw = sprite(76, 52)
    tent(draw, 35, 4, .77, ("#ac5b2b", "#dd8134", "#ffba56", "#ffdf85"))
    tent(draw, 3, 11, 1, ("#b06937", "#efa935", "#ffda64", "#fff1a7"))
    for x, y in [(52, 37), (59, 38), (55, 33)]:
        log(draw, x, y)
    grass(draw, 7, 45)
    grass(draw, 47, 45)
    grass(draw, 69, 33)
    save("camp", picture, WOOD, [(29, 22, 75, 36), (1, 35, 58, 51), (49, 40, 72, 49)])


def chest():
    picture, draw = sprite(32, 28)
    draw.polygon([2, 21, 2, 8, 6, 3, 26, 3, 29, 7, 29, 21,
                  25, 24, 4, 24], WOOD)
    draw.rectangle([3, 8, 24, 22], "#965334")
    draw.polygon([24, 9, 28, 6, 28, 20, 24, 23], "#73402d")
    draw.polygon([3, 8, 6, 4, 25, 4, 23, 8], "#e89537")
    draw.rectangle([3, 9, 23, 12], "#bd6d2e")
    draw.line([5, 5, 23, 5], "#ffd267")
    for y in (10, 16, 20):
        draw.line([3, y, 22, y], "#d98a33")
    for y in (8, 13, 18):
        draw.line([3, y, 23, y, 28, y-2], WOOD)
    for x in (4, 20):
        draw.polygon([x-1, 23, x-1, 8, x+2, 3, x+6, 3, x+3, 8, x+3, 23], WOOD)
        draw.polygon([x, 21, x, 8, x+2, 4, x+5, 4, x+2, 8, x+2, 21], "#dfa544")
        draw.line([x, 9, x, 21], "#ffdf7b")
        draw.line([x, 8, x+3, 4], "#fff6b8")
        for y in (11, 19):
            draw.point((x+1, y), WOOD)
    draw.line([3, 13, 23, 13, 29, 10], WOOD, 2)
    draw.rectangle([10, 10, 16, 17], "#f1b643", WOOD)
    draw.line([11, 11, 15, 11], "#fff691")
    draw.point((13, 13), WOOD)
    draw.line([13, 14, 13, 15], WOOD)
    save("chest", picture, WOOD, [(1, 19, 31, 27)])


def fires():
    for frame in (-1, 0, 1, 2):
        picture, draw = sprite(32, 32)
        draw.ellipse([3, 16, 28, 28], "#473937")
        stones = [(round(13 + 12 * math.cos(angle * math.pi / 6)),
                   round(20 + 7 * math.sin(angle * math.pi / 6))) for angle in range(12)]
        for x, y in sorted(stones, key=lambda spot: spot[1]):
            boulder(draw, x, y, 5, 3)
        for x, y, end_x, end_y in [(7, 18, 23, 25), (23, 18, 8, 25)]:
            draw.line([x, y, end_x, end_y], WOOD, 5)
            draw.line([x, y, end_x, end_y], "#a85c32", 3)
            draw.line([x, y-1, end_x, end_y-1], "#ea9c41")
            draw.ellipse((end_x-2, end_y-2, end_x+2, end_y+2), "#f8c46b", WOOD)
        if frame >= 0:
            tip_x, tip_y = [(15, 4), (19, 2), (14, 5)][frame]
            draw.polygon([8, 19, 9, 12-frame, 12, 14, 14, 9, tip_x, tip_y,
                          20, 11, 20, 15, 23, 10+2*frame, 24, 18, 22, 22, 16, 24,
                          11, 22], "#d8391d")
            draw.polygon([9, 17, 12, 18, 16, 11, tip_x, tip_y+2, 19, 13,
                          19, 17, 22, 15, 22, 20, 17, 23, 12, 22], "#fc771c")
            draw.polygon([11, 20, 15, 16, 17, 11+frame, 18, 18, 20, 16,
                          20, 20, 17, 23, 14, 22], "#ffd130")
            draw.polygon([14, 21, 16, 16+frame, 18, 20, 17, 22, 15, 22], "#fff5a2")
            for x, y in [(10+frame, 7-frame), (21-frame, 5+frame), (7, 13+frame)]:
                draw.line([x, y, x, y+1], "#ffd257")
        name = "fire_off" if frame < 0 else f"fire{frame}"
        save(name, picture, "#4e3535", [(1, 18, 31, 31)])


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    trees()
    little_plants()
    cave()
    camp()
    chest()
    fires()
