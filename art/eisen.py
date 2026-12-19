"""Pixelgrafiken für Schmiede, Eisenausrüstung und Waldfrüchte mit Pillow."""

from random import Random

if __package__:
    from . import dorf, flora
else:
    import dorf
    import flora


INK, BARK = dorf.INK, dorf.BARK
OAK, PINE, SUN = dorf.OAK, dorf.PINE, dorf.SUN
SHADOW, BLUE, STEEL = "#263254", "#456394", "#6f99c8"
ICE, SILVER, SHINE = "#9cd6f1", "#d0f7ff", "#fffef5"
LEATHER, WRAP = "#902940", "#ed5431"


def slate_roof(draw):
    """Ein flaches Schieferdach mit Kupferkanten über dem offenen Arbeitsraum."""
    rng = Random(53)
    draw.polygon(((2, 27), (12, 9), (50, 9), (61, 27), (61, 30), (2, 30)), BARK)
    for row in reversed(range(5)):
        y = 9 + row * 4
        x, last = 12 - 2 * row, 51 + 2 * row
        while x < last:
            end = min(last, x + (4 if row % 2 and x == 12 - 2 * row else 7))
            draw.rectangle((x, y, end, y + 4), SHADOW)
            draw.rectangle((x, y, end - 1, y + 3), rng.choice(("#415576", "#536889", "#596e94")))
            draw.line((x, y + 1, end - 1, y + 1), "#8ca0ba")
            draw.point((x, y + 3), "#95becb")
            x = end + 1
    for side, x in ((-1, 12), (1, 51)):
        draw.line((x, 9, x + side * 10, 28), BARK, 4)
        draw.line((x, 9, x + side * 10, 28), dorf.CEDAR, 2)
    for x in range(11, 51, 6):
        draw.rectangle((x, 7, x + 5, 10), BARK)
        draw.rectangle((x, 7, x + 4, 9), dorf.CEDAR)
        draw.line((x, 7, x + 4, 7), PINE)
    draw.rectangle((2, 28, 61, 31), BARK)
    draw.line((3, 28, 60, 28), PINE)
    draw.line((3, 29, 60, 29), dorf.CEDAR)
    # Schornstein mit glühendem Schlund.
    draw.rectangle((12, 4, 25, 22), INK)
    dorf.stonework(draw, 13, 5, 12, 4)
    draw.rectangle((11, 2, 26, 6), "#514557")
    draw.rectangle((11, 2, 26, 4), "#d8c6b3")
    draw.rectangle((13, 3, 24, 4), BARK)
    draw.line((15, 4, 22, 4), WRAP)
    draw.line((17, 4, 20, 4), PINE)


def furnace(draw):
    dorf.stonework(draw, 10, 31, 21, 5)
    draw.rectangle((15, 33, 25, 48), BARK)
    draw.rectangle((13, 35, 27, 48), BARK)
    draw.rectangle((14, 37, 26, 46), "#9d2c24")
    draw.rectangle((16, 34, 24, 41), "#9d2c24")
    draw.polygon(((14, 44), (15, 38), (17, 41), (20, 34), (22, 40),
                  (25, 37), (25, 44), (23, 47), (16, 47)), "#ff5b15")
    draw.polygon(((15, 44), (17, 40), (18, 42), (20, 37), (22, 43),
                  (24, 40), (24, 47), (16, 47)), "#ffab16")
    draw.polygon(((17, 45), (19, 40), (21, 44), (22, 42), (23, 46), (17, 46)), "#fff172")
    draw.line((18, 45, 22, 45), SHINE)
    draw.rectangle((10, 47, 30, 50), "#743636")
    draw.line((10, 47, 30, 47), PINE)
    draw.line((15, 47, 26, 47), SUN)
    for x in range(14, 28, 3):
        draw.line((x, 48, x, 49), "#ff7d20")
    for x in (11, 28):
        draw.line((x, 37, x, 46), "#f59a4f")


def anvil(draw):
    # Breiter Holzsockel mit eisernem Reif und ein Amboss mit spitzem Horn.
    draw.rectangle((36, 48, 52, 56), INK)
    draw.rectangle((37, 49, 51, 55), dorf.CHESTNUT)
    for x in (37, 40, 45, 48):
        draw.line((x, 49, x, 55), OAK if x < 42 else dorf.CEDAR)
    draw.rectangle((36, 52, 52, 53), SHADOW)
    draw.line((37, 52, 51, 52), STEEL)
    draw.polygon(((29, 39), (55, 39), (55, 43), (50, 44), (49, 46),
                  (53, 48), (53, 50), (35, 50), (35, 48), (39, 46),
                  (38, 44), (34, 44)), INK)
    draw.polygon(((31, 40), (54, 40), (54, 42), (48, 44), (48, 46),
                  (51, 49), (37, 49), (41, 46), (40, 43), (35, 43)), BLUE)
    draw.line((31, 40, 54, 40), SILVER)
    draw.line((33, 41, 53, 41), STEEL)
    draw.line((34, 42, 40, 42), ICE)
    draw.line((40, 47, 42, 46, 42, 44), ICE)
    draw.line((39, 48, 48, 48), STEEL)
    draw.line((39, 39, 46, 39), WRAP)
    draw.line((40, 38, 44, 38), SUN)


def forge():
    image, draw = dorf.canvas(64, 60)
    draw.rectangle((6, 27, 57, 54), BARK)
    dorf.stonework(draw, 6, 51, 52, 1)
    for y in range(31, 50, 4):
        draw.rectangle((31, y, 54, y + 2), "#814033")
        draw.line((31, y, 53, y), "#ac5231")
    for x in (6, 53):
        draw.rectangle((x, 27, x + 4, 52), BARK)
        draw.rectangle((x, 27, x + 2, 51), dorf.CEDAR)
        draw.line((x, 31, x, 49), PINE)
    furnace(draw)
    slate_roof(draw)
    # Hämmer hängen hinter dem Amboss an einer Werkzeugleiste.
    for x, y in ((35, 33), (43, 32), (49, 34)):
        draw.line((x, y, x, y + 6), OAK, 2)
        draw.line((x - 2, y + 1, x + 2, y + 1), SHADOW, 2)
        draw.line((x - 2, y, x + 2, y), ICE)
    anvil(draw)
    for x, y in ((47, 37), (39, 36), (32, 38)):
        draw.point((x, y), SUN)
    dorf.save(image, "forge", (2, 47, 62, 58))


def handle(draw):
    """Hartholz mit Ledergriff, Messingknauf und Manschette."""
    draw.line((4, 27, 23, 8), BARK, 5)
    draw.line((4, 27, 23, 8), dorf.CEDAR, 3)
    draw.line((4, 26, 23, 7), PINE)
    draw.line((4, 27, 10, 21), LEATHER, 5)
    for i in (0, 3, 6, 12):
        draw.line((2 + i, 26 - i, 5 + i, 29 - i), BARK, 2)
        draw.line((2 + i, 25 - i, 6 + i, 29 - i), PINE if i in (0, 12) else WRAP)
        draw.point((3 + i, 26 - i), SUN if i in (0, 12) else "#ff9a50")


def iron_tools():
    for name in ("ironaxe", "ironpick", "ironhoe", "ironspear"):
        image, draw = dorf.canvas()
        handle(draw)
        if name == "ironaxe":
            draw.polygon(((11, 6), (15, 2), (23, 7), (29, 8), (29, 14),
                          (25, 20), (17, 23), (17, 16), (15, 10)), BLUE)
            draw.polygon(((11, 6), (15, 2), (21, 6), (16, 11)), ICE)
            draw.line((12, 6, 15, 3, 20, 6), SHINE)
            draw.polygon(((18, 12), (22, 8), (29, 9), (27, 13),
                          (23, 18), (18, 21)), STEEL)
            draw.polygon(((17, 21), (23, 17), (27, 12), (28, 8), (29, 8),
                          (29, 14), (25, 20), (17, 23)), SILVER)
            draw.line((17, 23, 24, 20, 28, 15, 29, 9), SHINE)
            draw.line((21, 12, 24, 11, 22, 15), ICE)
        elif name == "ironpick":
            draw.polygon(((4, 5), (11, 2), (17, 2), (23, 5), (28, 11),
                          (30, 18), (28, 26), (25, 17), (21, 12),
                          (14, 8), (8, 7)), BLUE)
            draw.polygon(((4, 5), (10, 3), (16, 2), (23, 6), (28, 12),
                          (29, 18), (28, 25), (26, 15), (22, 10), (13, 5)), STEEL)
            draw.line((4, 5, 10, 3, 16, 3, 23, 6, 28, 12, 29, 18, 28, 23), SILVER, 2)
            draw.line((5, 5, 11, 3, 15, 3), SHINE)
            draw.line((25, 8, 28, 12, 29, 18), SHINE)
        elif name == "ironhoe":
            draw.polygon(((14, 6), (18, 2), (29, 9), (29, 20),
                          (20, 26), (20, 19), (24, 12)), BLUE)
            draw.polygon(((14, 6), (18, 2), (29, 9), (25, 12)), ICE)
            draw.line((15, 6, 18, 3, 28, 9), SHINE)
            draw.polygon(((26, 13), (28, 11), (28, 19), (21, 24), (22, 19)), STEEL)
            draw.line((24, 20, 27, 14), ICE)
            draw.polygon(((20, 23), (29, 17), (29, 20), (20, 26)), SILVER)
            draw.line((20, 26, 29, 20), SHINE)
        else:
            draw.polygon(((16, 9), (29, 2), (23, 15), (17, 15)), BLUE)
            draw.polygon(((16, 9), (29, 2), (17, 14)), ICE)
            draw.line((16, 9, 29, 2), SHINE)
            draw.line((18, 13, 28, 3), SILVER)
            draw.line((23, 14, 28, 4), STEEL)
            draw.polygon(((15, 13), (10, 12), (4, 14), (7, 11),
                          (4, 10), (9, 8), (14, 9)), LEATHER)
            draw.line((5, 10, 9, 9, 13, 10, 15, 13), WRAP)
            draw.line((14, 12, 19, 17), SHADOW, 3)
            draw.line((14, 12, 19, 17), SUN)
        if name != "ironspear":
            draw.line((16, 11, 22, 5), SHADOW, 5)
            draw.line((16, 11, 22, 5), STEEL, 3)
            draw.line((15, 10, 21, 4), ICE)
            draw.rectangle((18, 7, 20, 9), "#9b5133")
            draw.rectangle((18, 7, 19, 8), PINE)
            draw.point((18, 7), SUN)
        dorf.save(image, name)


def armor():
    image, draw = dorf.canvas()
    draw.polygon(((8, 3), (12, 3), (13, 6), (18, 6), (19, 3), (23, 3),
                  (26, 11), (23, 20), (24, 27), (16, 29), (7, 27),
                  (8, 20), (5, 11)), SHADOW)
    # Untere, übereinanderliegende Platten und Ledergurt.
    for y in (25, 22, 19):
        draw.polygon(((8, y - 2), (23, y - 2), (23, y + 1), (16, y + 3),
                      (8, y + 1)), BLUE)
        draw.line((8, y, 16, y + 2, 23, y), STEEL)
        draw.line((8, y, 14, y + 1), ICE)
    draw.rectangle((8, 22, 23, 24), BARK)
    draw.line((8, 23, 23, 23), dorf.CHESTNUT)
    draw.rectangle((13, 21, 18, 25), OAK)
    draw.line((13, 24, 13, 21, 18, 21), SUN)
    draw.rectangle((15, 23, 16, 23), BARK)
    # Getriebener Harnisch mit Mittelgrat und abgesetztem Kragen.
    draw.polygon(((9, 3), (12, 3), (13, 7), (18, 7), (19, 3), (22, 3),
                  (25, 13), (23, 17), (16, 21), (8, 17), (6, 13)), BLUE)
    draw.polygon(((9, 4), (12, 4), (15, 9), (19, 5), (21, 5), (23, 13),
                  (16, 19), (9, 16), (7, 12)), STEEL)
    draw.polygon(((8, 13), (11, 6), (15, 10), (15, 19), (10, 16)), ICE)
    draw.polygon(((9, 13), (11, 9), (15, 10), (11, 15)), SILVER)
    draw.line((16, 10, 16, 19), SILVER)
    draw.line((17, 10, 17, 18), BLUE)
    draw.line((10, 4, 12, 8, 16, 10, 20, 8, 21, 4), SHADOW, 2)
    draw.line((11, 4, 13, 7, 16, 8, 19, 7, 20, 4), SILVER)
    for mirror in (False, True):
        def shoulder(points, color):
            draw.polygon([(31 - x if mirror else x, y) for x, y in points], color)
        shoulder(((2, 10), (5, 5), (9, 4), (10, 9), (7, 16), (2, 14)), SHADOW)
        shoulder(((2, 10), (5, 6), (8, 5), (9, 9), (6, 14), (2, 13)), BLUE)
        shoulder(((2, 10), (5, 5), (9, 4), (9, 8), (6, 11)), ICE if not mirror else STEEL)
        shoulder(((3, 9), (5, 5), (8, 5), (5, 8)), SHINE if not mirror else SILVER)
        draw.point((26 if mirror else 5, 12), SUN)
    dorf.save(image, "armor")


def berries():
    image, draw = dorf.canvas()
    rng = Random(197)
    clusters = ((16, 21, 10, 7, 0), (23, 18, 7, 7, 0), (10, 19, 7, 7, 0),
                (21, 14, 6, 6, 1), (10, 15, 6, 6, 1), (16, 11, 6, 5, 2))
    for x, y, rx, ry, shade in clusters:
        flora.leaves(draw, (x, y), (rx, ry), flora.CANOPY["spring"][0], shade, rng)
    for x, y in ((12, 9), (18, 10), (23, 13), (8, 15), (13, 16),
                 (19, 18), (6, 20), (24, 20), (15, 22)):
        draw.ellipse((x - 2, y - 1, x + 2, y + 3), "#752445")
        draw.ellipse((x - 2, y - 2, x + 1, y + 1), "#ec2b4a")
        draw.line((x - 1, y - 2, x, y - 2), "#ff7762")
        draw.point((x - 1, y - 1), "#fff5ae")
    dorf.save(image, "berries", (3, 22, 30, 30), flora.LEAF)


def seed():
    image, draw = dorf.canvas()
    draw.polygon(((18, 10), (21, 5), (24, 3), (26, 4), (22, 7), (21, 12)), BARK)
    draw.line((19, 10, 21, 6, 24, 4), OAK)
    draw.polygon(((21, 7), (16, 9), (12, 8), (8, 3), (15, 2), (18, 3)), "#206141")
    draw.polygon(((20, 7), (15, 7), (10, 3), (15, 3), (18, 4)), "#77be43")
    draw.line((10, 3, 15, 4, 18, 6), "#cff066")
    # Eine Eichel, leicht zur Seite geneigt.
    draw.polygon(((5, 17), (12, 10), (23, 18), (19, 25), (14, 28),
                  (5, 29), (5, 25), (4, 22)), dorf.CHESTNUT)
    draw.polygon(((5, 17), (11, 12), (21, 18), (17, 24), (12, 27),
                  (7, 27), (5, 24)), dorf.CEDAR)
    draw.polygon(((5, 18), (11, 12), (17, 17), (13, 24), (8, 26), (5, 23)), OAK)
    draw.line((6, 20, 9, 16, 11, 15), PINE, 2)
    draw.line((7, 19, 10, 16), SUN)
    draw.polygon(((8, 12), (13, 8), (18, 7), (23, 10), (26, 14), (26, 19),
                  (23, 23), (20, 23), (17, 17), (12, 14), (8, 14)), BARK)
    draw.polygon(((9, 12), (14, 8), (19, 8), (23, 11), (25, 16),
                  (23, 21), (19, 16), (15, 13)), "#975137")
    draw.line((10, 12, 14, 9, 19, 9, 22, 11), "#e8a65a")
    for x, y in ((14, 11), (18, 11), (17, 13), (21, 13), (20, 15), (23, 16), (22, 18)):
        draw.line((x, y, x + 1, y), "#c9844a")
        draw.point((x, y + 1), "#733835")
    dorf.save(image, "seed", (3, 24, 22, 30))


def sapling():
    image, draw = dorf.canvas()
    draw.polygon(((8, 28), (13, 25), (14, 19), (8, 15), (9, 13), (15, 17),
                  (16, 9), (18, 8), (18, 19), (23, 16), (24, 18), (18, 22),
                  (18, 25), (23, 28), (17, 27), (15, 29), (13, 27)), BARK)
    draw.line((10, 27, 15, 25, 16, 13), OAK, 2)
    draw.line((16, 24, 17, 21, 23, 17), dorf.CEDAR)
    draw.line((10, 15, 15, 18), PINE)
    rng = Random(56)
    for x, y, rx, ry, shade in ((23, 15, 5, 4, 1), (9, 12, 6, 5, 1), (17, 8, 6, 5, 2)):
        flora.leaves(draw, (x, y), (rx, ry), flora.CANOPY["spring"][0], shade, rng)
    flora.grass(draw, 11, 27)
    dorf.save(image, "sapling", (5, 24, 26, 30), flora.LEAF)


if __name__ == "__main__":
    dorf.ASSETS.mkdir(exist_ok=True)
    forge()
    iron_tools()
    armor()
    berries()
    seed()
    sapling()
