"""Pixelgrafiken für Siedlung, Rohstoffe und Werkzeuge mit Pillow zeichnen."""

from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter


ASSETS = Path(__file__).resolve().parents[1] / "assets"
INK = "#27233b"
BARK = "#513138"
CHESTNUT = "#8c4730"
CEDAR = "#bd6736"
OAK = "#e39648"
PINE = "#ffc567"
SUN = "#ffe698"
STEEL = "#526684"
IRON = "#8aa7b7"
SILVER = "#bcdee1"
GLINT = "#f4fff4"


def canvas(width=32, height=32):
    image = Image.new("RGBA", (width, height))
    return image, ImageDraw.Draw(image)


def save(image, name, shadow=None, rim=INK):
    layer, draw = canvas(*image.size)
    if shadow:
        draw.ellipse(shadow, (13, 36, 44, 90))
    outline = Image.new("RGBA", image.size, rim)
    outline.putalpha(image.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    layer.alpha_composite(outline)
    layer.alpha_composite(image)
    layer.save(ASSETS / f"{name}.png", optimize=True)


def stonework(draw, x, y, width, rows):
    rng = Random(213)
    draw.rectangle((x, y, x + width - 1, y + rows * 4 - 1), "#47405a")
    for row in range(rows):
        top = y + row * 4
        left = x
        while left < x + width:
            right = min(left + rng.randint(4, 9), x + width - 1)
            draw.rectangle((left, top, right, top + 2), rng.choice(("#898193", "#a39a9d", "#79778b")))
            draw.line((left, top, right, top), "#cdb9ad")
            draw.point((right, top + 2), STEEL)
            left = right + 2


def sapling(draw, x, y):
    for dx, dy, size in ((0, 0, 3), (-3, 0, 2), (2, -2, 3)):
        for offset, color in ((0, "#1c4933"), (1, "#45924b"), (2, "#acd855")):
            radius = size - offset
            px, py = x + dx - offset // 2, y + dy - offset
            draw.ellipse((px - radius, py - radius, px + radius, py + radius), color)


def roof(draw):
    """Einzelne überlappende Reihen mit versetzten Ziegeln und einem First."""
    rng = Random(456)
    draw.polygon(((2, 30), (13, 8), (51, 8), (61, 30), (61, 34), (2, 34)), BARK)
    for row in range(5, -1, -1):
        x, y = 13 - 2 * row, 8 + row * 4
        right = 50 + 2 * row
        left = x
        while left < right:
            end = min(right, left + (3 if left == x and row % 2 else 6))
            draw.polygon(((left + 1, y), (end, y), (end, y + 3),
                          (end - 1, y + 4), (left, y + 4)), "#773444")
            tile = rng.choice(("#ce4434", "#e75635", "#cd4330", "#ea6036"))
            draw.rectangle((left, y, end - 1, y + 3), tile)
            draw.line((left + 1, y + 1, end - 1, y + 1), "#ff9752")
            draw.point((left, y + 2), "#ffac58")
            draw.point((end - 1, y + 3), "#99323a")
            left = end + 1
    for x in range(13, 51, 6):
        draw.rectangle((x, 7, min(51, x + 5), 10), "#913841")
        draw.rectangle((x, 7, min(51, x + 4), 9), "#ee6638")
        draw.line((x, 7, min(51, x + 4), 7), "#ffc25e")
    for side in (-1, 1):
        a = 13 if side < 0 else 51
        draw.line((a, 8, a + 10 * side, 31), BARK, 3)
        draw.line((a, 8, a + 10 * side, 31), OAK if side < 0 else CEDAR)
    draw.line((3, 33, 60, 33), CHESTNUT)
    draw.line((4, 32, 58, 32), OAK)
    # Gemauerter Schornstein mit dunkler Öffnung.
    draw.rectangle((41, 3, 52, 16), BARK)
    stonework(draw, 42, 4, 10, 3)
    draw.rectangle((40, 2, 53, 6), "#514557")
    draw.rectangle((41, 2, 52, 4), "#d8c6b3")
    draw.rectangle((43, 3, 50, 4), INK)
    draw.line((41, 5, 52, 5), "#95858c")


def window(draw, x):
    draw.rectangle((x, 36, x + 10, 47), BARK)
    draw.rectangle((x + 1, 37, x + 9, 45), "#763a35")
    for dx in (2, 6):
        for y in (38, 42):
            draw.rectangle((x + dx, y, x + dx + 2, y + 2), "#ffb448")
            draw.line((x + dx, y, x + dx + 2, y), "#ffeb95")
    draw.line((x - 1, 46, x + 11, 46), PINE)
    draw.line((x - 1, 47, x + 11, 47), BARK)


def door(draw, opened):
    draw.rectangle((23, 33, 40, 54), BARK)
    draw.rectangle((24, 34, 39, 54), CEDAR)
    draw.rectangle((26, 35, 37, 54), "#201c31")
    if opened:
        draw.rectangle((27, 49, 37, 53), "#4d2d3e")
        draw.line((27, 52, 37, 52), "#96603e")
        draw.polygon(((26, 35), (30, 37), (30, 51), (26, 54)), CHESTNUT)
        draw.line((26, 35, 26, 53), OAK)
        draw.point((29, 45), PINE)
    else:
        for x in (27, 30, 33, 36):
            draw.rectangle((x, 36, x + 1, 52), CHESTNUT)
            draw.line((x, 36, x, 51), CEDAR)
        for y in (38, 49):
            draw.rectangle((27, y, 35, y + 1), BARK)
            draw.line((27, y, 35, y), OAK)
        draw.rectangle((34, 43, 36, 45), INK)
        draw.rectangle((34, 43, 35, 44), "#ffb343")
        draw.point((34, 43), SUN)
    draw.line((25, 34, 38, 34), PINE)
    draw.rectangle((22, 53, 41, 56), BARK)
    draw.rectangle((23, 53, 40, 55), "#9a8781")
    draw.line((23, 53, 40, 53), "#e8d1b3")


def house(opened):
    image, draw = canvas(64, 60)
    draw.rectangle((7, 28, 56, 53), BARK)
    stonework(draw, 8, 46, 48, 2)
    for y in range(30, 46, 4):
        draw.rectangle((8, y, 55, y + 3), CHESTNUT)
        draw.rectangle((8, y, 55, y + 2), OAK)
        draw.line((8, y, 55, y), PINE)
    for x in (7, 53):
        draw.rectangle((x, 32, x + 3, 50), BARK)
        draw.rectangle((x, 33, x + 2, 48), CHESTNUT)
        draw.line((x, 33, x, 48), OAK)
    draw.rectangle((8, 32, 55, 35), "#7b4338")
    window(draw, 12)
    window(draw, 41)
    roof(draw)
    door(draw, opened)
    sapling(draw, 8, 51)
    sapling(draw, 54, 51)
    save(image, "house_open" if opened else "house", (3, 47, 62, 58))


def beam(draw, start, end):
    draw.line((start, end), BARK, 5)
    draw.line((start, end), CEDAR, 3)
    draw.line((start, end), PINE)


def construction():
    image, draw = canvas(64, 60)
    draw.rectangle((8, 28, 55, 51), BARK)
    for y in range(29, 51, 4):
        draw.rectangle((9, y, 54, y + 2), CEDAR)
        draw.line((9, y, 54, y), PINE)
    stonework(draw, 8, 46, 48, 2)
    for x in (9, 31, 54):
        beam(draw, (x, 12), (x, 32))
    beam(draw, (6, 12), (56, 12))
    beam(draw, (9, 29), (30, 13))
    for x in (9, 31, 54):
        beam(draw, (x, 46), (x, 26))
    beam(draw, (6, 25), (57, 25))
    beam(draw, (10, 26), (24, 46))
    for x in (37, 45):
        beam(draw, (x, 19), (x + 5, 54))
    for y in range(22, 54, 6):
        x = 37 + (y - 19) // 7
        draw.rectangle((x, y, x + 8, y + 2), BARK)
        draw.line((x, y, x + 7, y), PINE)
    for y in (53, 49, 45):
        draw.rectangle((5, y, 27, y + 3), BARK)
        draw.rectangle((6, y, 26, y + 2), CEDAR)
        draw.line((6, y, 26, y), PINE)
        draw.rectangle((6, y, 9, y + 2), OAK)
    save(image, "building", (3, 47, 62, 58))


def boat():
    image, draw = canvas()
    # Ruder, Kiel und Sitzbänke, von oben gesehen.
    for y in (3, 28):
        end = 12 if y == 3 else 19
        draw.line((6, y, 18, end), CHESTNUT, 3)
        draw.line((6, y, 18, end), PINE)
        draw.line((4, y, 8, y + (3 if y == 3 else -3)), CEDAR, 4)
    draw.polygon(((2, 10), (6, 8), (19, 8), (25, 10), (30, 15),
                  (30, 17), (23, 23), (17, 24), (6, 24), (2, 21)), BARK)
    draw.polygon(((3, 10), (7, 8), (19, 8), (25, 10), (30, 15),
                  (23, 21), (17, 22), (6, 22), (3, 20)), OAK)
    draw.polygon(((4, 11), (8, 10), (19, 10), (24, 12), (28, 15),
                  (22, 19), (17, 20), (7, 20), (4, 19)), BARK)
    for y, stop in ((12, 21), (14, 24), (16, 24), (18, 21)):
        draw.line((6, y, stop, y), CHESTNUT)
    for x in (8, 14, 20):
        draw.rectangle((x, 10, x + 2, 20), CEDAR)
        draw.line((x, 10, x, 20), PINE)
    draw.line((7, 8, 19, 8, 25, 10, 30, 15), SUN)
    draw.line((5, 21, 17, 21, 23, 20, 29, 16), PINE)
    draw.line((11, 10, 11, 20), BARK)
    save(image, "boat", (2, 15, 30, 26))


def stump():
    image, draw = canvas()
    draw.polygon(((6, 11), (25, 11), (25, 19), (29, 24), (24, 24),
                  (25, 27), (18, 25), (13, 28), (10, 25), (3, 26), (6, 21)), BARK)
    for x, bottom in ((6, 25), (10, 23), (14, 27), (18, 24), (22, 25)):
        draw.polygon(((x, 12), (x + 3, 12), (x + 2, bottom - 4),
                      (x + (3 if x > 14 else -1), bottom), (x, bottom - 3)), CHESTNUT)
        draw.line((x, 12, x, bottom - 4), CEDAR if x >= 18 else OAK)
    draw.ellipse((5, 6, 26, 17), BARK)
    draw.ellipse((6, 6, 25, 15), PINE)
    draw.ellipse((7, 7, 24, 14), OAK)
    draw.ellipse((9, 8, 21, 13), outline=CHESTNUT)
    draw.line((13, 10, 17, 10, 17, 11, 15, 11), CHESTNUT)
    draw.line((11, 6, 13, 9), SUN)
    draw.line((22, 12, 24, 15), BARK)
    save(image, "stump", (1, 20, 30, 29), BARK)


def wool():
    image, draw = canvas()
    for x, y, size in ((8, 19, 5), (15, 21, 6), (22, 19, 6), (10, 13, 6),
                       (22, 13, 5), (16, 10, 6), (16, 16, 5)):
        for layer, shade in enumerate(("#a2a3b8", "#dedccf", "#fff4d8", "#fffef5")):
            radius = size - layer
            draw.ellipse((x - radius - 1, y - radius - layer,
                          x + radius, y + radius - layer), shade)
    save(image, "wool", (4, 23, 28, 29))


def log(draw, x, y):
    draw.polygon(((x, y), (x + 13, y - 6), (x + 16, y - 5), (x + 17, y - 2),
                  (x + 16, y + 2), (x + 3, y + 8)), BARK)
    draw.line((x + 1, y, x + 13, y - 6, x + 15, y - 6), OAK)
    draw.line((x + 3, y + 1, x + 15, y - 5), CEDAR, 2)
    draw.line((x + 6, y + 3, x + 16, y - 2), CHESTNUT, 2)
    draw.ellipse((x - 2, y, x + 5, y + 8), BARK)
    draw.ellipse((x - 1, y + 1, x + 4, y + 7), PINE)
    draw.ellipse((x, y + 2, x + 3, y + 6), CEDAR)
    draw.line((x + 1, y + 3, x + 2, y + 4), SUN)


def resources():
    image, draw = canvas()
    for x, y in ((4, 16), (12, 19), (8, 11)):
        log(draw, x, y)
    save(image, "log", (4, 22, 29, 29), BARK)
    image, draw = canvas()
    for x, y in ((4, 20), (7, 16), (3, 12)):
        draw.polygon(((x, y), (x + 17, y - 6), (x + 22, y - 3), (x + 22, y),
                      (x + 5, y + 7), (x, y + 4)), BARK)
        draw.polygon(((x, y), (x + 17, y - 6), (x + 22, y - 3), (x + 5, y + 3)), OAK)
        draw.line((x, y, x + 17, y - 6), SUN)
        draw.line((x, y + 1, x + 5, y + 4, x + 22, y - 2), PINE)
        draw.line((x + 6, y + 5, x + 21, y), CHESTNUT)
        draw.line((x + 5, y, x + 15, y - 4), CEDAR)
    save(image, "plank", (4, 19, 29, 28), BARK)
    image, draw = canvas()
    draw.line((13, 24, 22, 26, 27, 25, 29, 22, 28, 19, 26, 18, 24, 20, 24, 23), SUN, 2)
    for y in (20, 4):
        draw.ellipse((4, y, 22, y + 6), CHESTNUT)
        draw.ellipse((4, y - 1, 22, y + 4), PINE)
        if y == 20:
            draw.rectangle((7, 6, 19, 22), "#b48268")
            draw.ellipse((7, 19, 19, 23), "#b48268")
            for h in range(9, 23, 3):
                draw.line((7, h, 11, h + 1, 19, h - 1), "#f6d2a0", 2)
                draw.line((7, h, 11, h + 1, 15, h), GLINT)
        else:
            draw.ellipse((10, 4, 16, 6), BARK)
    save(image, "thread")


def haft(draw, start, end):
    draw.line((start, end), BARK, 4)
    draw.line((start, end), CEDAR, 3)
    draw.line((start, end), PINE)
    x, y = start
    for i in (0, 2, 4):
        draw.line((x + i - 1, y - i - 1, x + i + 1, y - i + 1), CHESTNUT)


def tools():
    for name in ("axe", "pick", "hoe", "spear"):
        image, draw = canvas()
        haft(draw, (4, 27), (24, 7))
        if name == "axe":
            draw.polygon(((13, 6), (17, 2), (23, 8), (28, 10),
                          (26, 16), (22, 20), (17, 14), (18, 11)), STEEL)
            draw.polygon(((13, 6), (17, 2), (22, 8), (18, 11)), SILVER)
            draw.polygon(((19, 12), (23, 9), (28, 11), (25, 16), (22, 18)), IRON)
            draw.line((22, 19, 26, 15, 28, 10), GLINT, 2)
            draw.line((17, 10, 21, 6), STEEL, 2)
        elif name == "pick":
            draw.polygon(((8, 4), (15, 3), (20, 5), (26, 11), (28, 17),
                          (27, 23), (24, 16), (20, 12), (14, 8), (8, 6)), STEEL)
            draw.line((8, 4, 15, 3, 21, 6, 26, 11, 28, 17), GLINT, 2)
            draw.line((8, 5, 15, 5, 22, 9, 26, 14, 27, 19), IRON, 2)
            draw.line((18, 10, 22, 6), CHESTNUT, 3)
            draw.line((18, 10, 22, 6), OAK)
        elif name == "hoe":
            draw.polygon(((18, 5), (21, 3), (28, 10), (27, 19),
                          (24, 22), (21, 17), (23, 12)), STEEL)
            draw.polygon(((18, 5), (21, 3), (28, 10), (25, 12)), SILVER)
            draw.polygon(((24, 12), (28, 10), (27, 17), (23, 20)), IRON)
            draw.line((23, 20, 27, 17), GLINT, 2)
        else:
            draw.polygon(((19, 7), (29, 2), (25, 12), (19, 13)), STEEL)
            draw.polygon(((19, 7), (29, 2), (19, 12)), SILVER)
            draw.line((19, 7, 29, 2), GLINT)
            for i in (0, 2):
                draw.line((16 + i, 12 - i, 19 + i, 15 - i), "#e35532", 2)
        save(image, name)
    image, draw = canvas()
    draw.line((5, 4, 5, 27), "#eddeb5")
    arc = [(5, 3), (11, 5), (17, 10), (18, 15), (17, 21), (11, 26), (5, 28)]
    draw.line(arc, CHESTNUT, 4)
    draw.line(arc, PINE, 2)
    draw.rectangle((16, 12, 19, 19), BARK)
    draw.line((2, 15, 27, 15), OAK, 2)
    draw.polygon(((23, 12), (29, 15), (23, 19)), SILVER)
    draw.line((24, 13, 29, 15), GLINT)
    for x in (2, 4):
        draw.line((x, 13, x + 2, 15, x, 18), "#ff6243")
    save(image, "bow")
    image, draw = canvas()
    draw.line((22, 4, 26, 6, 26, 23), SILVER)
    draw.line((26, 23, 25, 25, 22, 25, 21, 22), GLINT)
    draw.line((5, 26, 11, 13, 16, 7, 22, 4), CHESTNUT, 3)
    draw.line((5, 25, 11, 12, 16, 6, 22, 4), PINE)
    draw.line((4, 27, 9, 18), CEDAR, 4)
    draw.ellipse((7, 18, 13, 24), STEEL)
    draw.ellipse((8, 18, 12, 22), SILVER)
    draw.ellipse((9, 19, 11, 21), INK)
    draw.ellipse((23, 12, 29, 19), GLINT)
    draw.pieslice((23, 12, 29, 19), 180, 360, "#f24e38")
    draw.point((25, 13), SUN)
    save(image, "rod")


def ore():
    image, draw = canvas()
    for x, y in ((15, 10), (23, 18), (8, 20), (16, 22)):
        draw.polygon(((x - 6, y + 4), (x - 5, y - 3), (x, y - 6),
                      (x + 5, y - 4), (x + 6, y + 2), (x + 1, y + 6)), "#3c435f")
        draw.polygon(((x - 6, y + 3), (x - 5, y - 3), (x, y - 6),
                      (x + 5, y - 4), (x + 1, y + 2)), STEEL)
        draw.polygon(((x - 5, y - 3), (x, y - 6), (x + 5, y - 4), (x, y - 2)), IRON)
        draw.line((x - 4, y + 1, x - 1, y - 1, x + 3, y + 1), "#de703c", 2)
        draw.line((x - 3, y, x - 1, y - 2, x + 1, y - 2), PINE)
        draw.point((x, y - 2), SUN)
    save(image, "ore", (2, 22, 30, 29))


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    house(False)
    house(True)
    construction()
    boat()
    stump()
    wool()
    resources()
    tools()
    ore()
