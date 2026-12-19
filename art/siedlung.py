"""Pixelgrafiken für Siedlungsbau, Barbaren und Landwirtschaft mit Pillow."""

import math
from random import Random

from PIL import Image, ImageFilter

if __package__:
    from . import dorf, eisen, figuren, flora
else:
    import dorf
    import eisen
    import figuren
    import flora


INK, BARK = dorf.INK, dorf.BARK
BROWN, REDWOOD = dorf.CHESTNUT, dorf.CEDAR
OAK, PINE, SUN = dorf.OAK, dorf.PINE, dorf.SUN
WINE, RUBY, CORAL = "#7a2c39", "#cc3832", "#fc6542"
SHALE, ROCK, GRANITE, DUST = "#48455f", "#77778e", "#aaa6b5", "#e7d8c4"
WHITE = "#fffef3"


def hut(name, draw_fn):
    image, draw = dorf.canvas(64, 60)
    draw_fn(draw)
    dorf.save(image, name, (4, 47, 60, 58))


def straw(draw, x, y, width, rows):
    """Reihen aus unterschiedlich langen, goldgelben Strohbündeln."""
    rng = Random(87)
    for row in reversed(range(rows)):
        top, left = y + row * 5, x - 3 * row
        right = x + width + 3 * row
        draw.polygon(((left, top), (right, top), (right + 3, top + 7),
                      (left - 3, top + 7)), "#ac6029")
        for i in range(left, right + 1):
            x_end = i + round(5 * (i - (left + right) / 2) / (right - left))
            y_end = top + rng.randint(5, 7)
            shade = rng.choice(("#c67a27", "#f0aa32", "#ee9526", "#d88b2f"))
            draw.line((i, top + 1, x_end, y_end), shade)
            if i % 4:
                draw.line((i, top + 1, (i + x_end) // 2, top + 4), rng.choice((PINE, PINE, SUN)))
        draw.line((left, top, right, top), "#98522d")
        for i in range(left + 3, right, 7):
            draw.line((i, top + 5, i + 1, top + 8), "#b96b24")
    draw.rectangle((x, y - 2, x + width, y + 1), BROWN)
    draw.line((x, y - 2, x + width, y - 2), SUN)
    for i in range(x + 2, x + width, 6):
        draw.line((i, y - 2, i + 1, y + 1), BARK)


def cottage(draw, opened):
    draw.rectangle((7, 29, 56, 53), BARK)
    dorf.stonework(draw, 8, 46, 48, 2)
    for y in range(30, 46, 4):
        draw.rectangle((8, y, 55, y + 2), OAK)
        draw.line((8, y, 55, y), PINE)
    for x in (8, 54):
        dorf.beam(draw, (x, 30), (x, 48))
    for x in (12, 41):
        dorf.window(draw, x)
    dorf.door(draw, opened)
    straw(draw, 17, 7, 29, 5)
    for x in (8, 54):
        dorf.sapling(draw, x, 51)


def ruin(draw):
    # Freier Blick durch den abgetragenen Dachstuhl bis auf die Dielen.
    draw.rectangle((8, 20, 55, 53), BARK)
    for y in range(21, 33, 4):
        draw.rectangle((9, y, 54, y + 2), BROWN)
        draw.line((9, y, 54, y), REDWOOD)
    draw.rectangle((11, 33, 52, 48), "#723937")
    for x in range(12, 52, 5):
        draw.rectangle((x, 33, x + 3, 47), "#9f5435")
        draw.line((x, 33, x, 47), REDWOOD)
    for x in (9, 54):
        dorf.beam(draw, (x, 17), (x, 50))
    dorf.beam(draw, (8, 20), (55, 20))
    for x in (14, 33, 45):
        draw.rectangle((x, 23, x + 5, 30), INK)
        draw.line((x + 2, 23, x + 2, 30), REDWOOD)
    dorf.beam(draw, (12, 35), (26, 42))
    dorf.beam(draw, (37, 39), (49, 33))
    dorf.stonework(draw, 8, 46, 48, 2)
    for x, right in ((7, 24), (39, 56)):
        for y in (39, 43):
            draw.rectangle((x, y, right, y + 3), BARK)
            draw.rectangle((x, y, right, y + 2), OAK)
            draw.line((x, y, right, y), PINE)
        for px in (x + 1, right - 1):
            dorf.beam(draw, (px, 35), (px, 49))
    draw.rectangle((25, 45, 38, 54), BARK)
    draw.rectangle((26, 46, 37, 53), "#8f6552")
    draw.line((26, 51, 37, 51), DUST)
    for x, y in ((5, 54), (12, 53), (43, 53), (54, 51)):
        flora.boulder(draw, x, y, 5, 3)
    dorf.sapling(draw, 52, 52)


def tent(draw):
    # Zeltleinen, Pflöcke und die beiden oben gekreuzten Firststangen.
    for x, side in ((5, 1), (58, -1)):
        draw.line((x, 49, 32, 12), SUN)
        draw.line((x, 45, x + side, 52), BROWN, 3)
        draw.line((x, 45, x + side, 49), OAK)
        dorf.beam(draw, (32 + 5 * side, 4), (32 - 4 * side, 19))
    draw.polygon(((7, 49), (30, 10), (35, 10), (56, 49), (52, 52),
                  (35, 55), (12, 53)), BROWN)
    draw.polygon(((8, 48), (30, 11), (34, 11), (45, 52), (14, 51)), "#e69443")
    draw.polygon(((8, 48), (30, 11), (32, 11), (19, 51)), "#ffd983")
    draw.polygon(((15, 48), (31, 14), (26, 51)), "#ffbf5b")
    draw.polygon(((35, 14), (55, 48), (46, 51)), REDWOOD)
    for x in (10, 47):
        draw.line((x, 44, x + 6, 44), RUBY, 3)
    draw.line((13, 40, 18, 33, 21, 38, 25, 31, 28, 35), RUBY, 2)
    draw.line((37, 34, 40, 30, 46, 37, 48, 34, 51, 40), WINE, 2)
    draw.polygon(((19, 53), (32, 24), (44, 53)), "#582835")
    draw.polygon(((23, 53), (33, 31), (42, 53)), INK)
    draw.line((18, 53, 32, 23, 45, 53), SUN, 2)
    draw.polygon(((32, 14), (36, 19), (32, 24), (28, 19)), RUBY)
    draw.line((32, 18, 32, 20), SUN)
    for y in (9, 11):
        draw.line((29, y, 35, y), WINE, 2)
        draw.point((30, y), CORAL)
    for x in (13, 49):
        flora.grass(draw, x, 54)


def tower(draw):
    dorf.beam(draw, (18, 54), (43, 25))
    dorf.beam(draw, (46, 54), (21, 25))
    for x in (17, 46):
        draw.rectangle((x - 3, 23, x + 3, 53), BARK)
        draw.rectangle((x - 2, 25, x + 1, 53), REDWOOD)
        draw.line((x - 2, 27, x - 2, 52), PINE)
        dorf.stonework(draw, x - 4, 51, 9, 1)
        for y in (30, 32, 47, 49):
            draw.line((x - 3, y, x + 3, y), BROWN)
    for x in (26, 37):
        dorf.beam(draw, (x, 55), (x, 24))
    for y in range(29, 55, 5):
        draw.rectangle((25, y, 38, y + 2), BARK)
        draw.line((25, y, 38, y), PINE)
        draw.line((26, y + 1, 37, y + 1), REDWOOD)
        draw.point((26, y + 1), INK)
        draw.point((37, y + 1), INK)
    draw.rectangle((10, 16, 53, 26), BROWN)
    for x in range(11, 53, 5):
        draw.rectangle((x, 17, x + 3, 23), OAK)
        draw.line((x, 17, x, 23), PINE)
    for x in (12, 51):
        dorf.beam(draw, (x, 9), (x, 25))
    dorf.beam(draw, (10, 10), (53, 10))
    for x in range(10, 54, 6):
        draw.rectangle((x, 16, x + 3, 25), BARK)
        draw.rectangle((x, 16, x + 2, 24), REDWOOD)
        draw.line((x, 16, x, 24), OAK)
    dorf.beam(draw, (8, 18), (55, 18))
    dorf.beam(draw, (8, 25), (55, 25))
    # Standarte und Fernrohr ragen über die offene Plattform hinaus.
    draw.line((12, 2, 12, 13), OAK, 2)
    draw.polygon(((13, 2), (25, 2), (31, 4), (25, 7), (13, 7)), RUBY)
    draw.line((14, 2, 24, 2), CORAL)
    draw.polygon(((19, 3), (21, 5), (19, 7), (17, 5)), SUN)
    draw.line((37, 15, 48, 9), INK, 5)
    draw.line((37, 14, 48, 8), OAK, 3)
    draw.line((46, 6, 49, 11), INK, 4)
    draw.line((47, 6, 50, 11), eisen.ICE, 2)
    dorf.sapling(draw, 11, 53)
    dorf.sapling(draw, 49, 54)


def stone_ring(draw, x, y, rx, ry, depth, palette, count=12):
    """Einzelne Keilsteine liegen um die sichtbare, elliptische Oberseite."""
    dark, side, top, lip = palette
    draw.ellipse((x - rx, y - ry + depth, x + rx, y + ry + depth), dark)
    draw.rectangle((x - rx, y, x + rx, y + depth), side)
    draw.ellipse((x - rx, y - ry + depth, x + rx, y + ry + depth - 1), side)
    draw.ellipse((x - rx, y - ry, x + rx, y + ry), dark)
    draw.ellipse((x - rx, y - ry, x + rx, y + ry - 2), top)
    draw.arc((x - rx + 1, y - ry, x + rx, y + ry - 2), 160, 290, lip)
    for i in range(count):
        a = i * math.tau / count
        u, v = round(rx * math.cos(a)), round(ry * math.sin(a))
        draw.line((x + .63 * u, y + .63 * v, x + u, y + v), side)
        if v > 0:
            draw.line((x + u, y + v, x + u, y + v + depth), dark)


def well(draw):
    for y in (41, 36, 31):
        stone_ring(draw, 32, y, 20, 9, 5, (SHALE, ROCK, GRANITE, DUST))
    draw.ellipse((18, 25, 46, 36), INK)
    draw.ellipse((20, 29, 44, 35), "#226187")
    draw.line((23, 32, 29, 32), "#75dfea")
    draw.line((27, 33, 30, 33), "#4199c7")
    for x in (15, 49):
        dorf.beam(draw, (x, 34), (x, 11))
    dorf.beam(draw, (13, 22), (54, 22))
    dorf.beam(draw, (54, 22), (54, 29))
    draw.line((54, 29, 58, 29), BROWN, 3)
    for x in range(27, 37, 2):
        draw.line((x, 20, x + 1, 24), BROWN, 2)
        draw.line((x, 20, x, 24), SUN)
    draw.line((33, 23, 33, 33), SUN)
    straw(draw, 17, 5, 29, 2)
    # Kleiner Eimer vor dem Brunnen.
    draw.arc((37, 38, 48, 50), 180, 359, INK, 2)
    draw.polygon(((36, 44), (50, 44), (48, 55), (38, 55)), BARK)
    for x in (38, 41, 44, 47):
        draw.rectangle((x, 45, x + 1, 53), OAK)
    for y in (46, 52):
        draw.line((37, y, 49, y), SHALE, 2)
        draw.line((38, y, 46, y), GRANITE)
    dorf.sapling(draw, 15, 50)


def mill(draw):
    for y in (50, 43):
        draw.rectangle((8, y, 55, y + 5), BARK)
        draw.rectangle((9, y, 54, y + 3), REDWOOD)
        draw.line((9, y, 54, y), PINE)
    stone_ring(draw, 32, 35, 22, 10, 7, (INK, SHALE, ROCK, GRANITE))
    stone_ring(draw, 32, 26, 22, 10, 7, (SHALE, ROCK, GRANITE, DUST))
    draw.arc((10, 23, 54, 43), 0, 180, INK, 2)
    draw.arc((10, 25, 54, 45), 10, 170, GRANITE)
    draw.ellipse((25, 22, 39, 29), INK)
    draw.ellipse((27, 24, 37, 28), BROWN)
    for x, y in ((29, 26), (31, 25), (34, 26), (33, 27), (32, 24)):
        draw.line((x, y, x + 1, y), PINE)
    dorf.beam(draw, (46, 24), (46, 12))
    dorf.beam(draw, (46, 12), (57, 14))
    draw.ellipse((42, 21, 50, 24), BROWN)
    draw.line((44, 21, 48, 21), OAK)
    rng = Random(42)
    for _ in range(38):
        x, y = rng.randrange(11, 33), rng.randrange(45, 54)
        draw.line((x, y, x + 1, y), rng.choice((PINE, SUN, WHITE)))
    draw.polygon(((34, 43), (42, 42), (46, 50), (31, 50)), DUST)
    draw.line((33, 48, 36, 44, 42, 44), WHITE)


def dome(draw, x, y, radius, height, palette):
    """Versetzte, nach außen gewölbte Steinlagen für Iglu und Backofen."""
    mortar, shadow, side, front, light = palette
    for row in reversed(range(height // 5)):
        top = y + row * 5
        rx = round(radius * math.sqrt(1 - ((height - row * 5 - 4) / height) ** 2))
        draw.rectangle((x - rx, top + 2, x + rx, top + 5), mortar)
        draw.ellipse((x - rx, top, x + rx, top + 10), mortar)
        draw.ellipse((x - rx, top - 4, x + rx, top + 8), shadow)
        draw.ellipse((x - rx, top - 4, x + rx - 4, top + 8), side)
        draw.ellipse((x - rx, top - 3, x + rx // 2, top + 7), front)
        draw.ellipse((x - rx + 2, top - 3, x - 1, top + 6), light)
        if row:
            for dx in range(-radius + (5 if row % 2 else 0), radius, 10):
                if abs(dx) < rx - 1:
                    bottom = top + 5 + round(4 * math.sqrt(1 - (dx / rx) ** 2))
                    draw.line((x + dx, bottom - 4, x + dx, bottom), mortar)
    draw.line((x - 5, y - 4, x + 5, y - 4), light)


def igloo(draw):
    snow = ("#6b8ebd", "#8baed9", "#b3dbfa", "#dcfaff", WHITE)
    dome(draw, 31, 16, 25, 30, snow)
    draw.polygon(((22, 39), (26, 34), (32, 32), (41, 34), (49, 41),
                  (50, 54), (39, 57), (26, 56), (21, 51)), snow[0])
    draw.ellipse((22, 33, 44, 48), snow[3])
    draw.rectangle((22, 41, 42, 50), snow[2])
    draw.ellipse((24, 35, 46, 50), snow[0])
    draw.ellipse((25, 36, 47, 51), snow[3])
    draw.ellipse((26, 38, 49, 53), snow[0])
    draw.ellipse((27, 39, 49, 54), snow[4])
    draw.rectangle((27, 47, 49, 55), snow[3])
    draw.line((28, 51, 48, 51), snow[1])
    draw.line((38, 39, 38, 45), snow[1])
    draw.ellipse((31, 42, 45, 54), "#3c547b")
    draw.rectangle((31, 48, 45, 55), "#3c547b")
    draw.ellipse((31, 44, 43, 53), "#1c2948")
    draw.rectangle((31, 49, 43, 54), "#1c2948")
    draw.line((31, 54, 45, 54), snow[0])
    for x, y in ((9, 48), (16, 51), (52, 48)):
        draw.ellipse((x - 4, y - 1, x + 4, y + 3), snow[1])
        draw.ellipse((x - 4, y - 2, x + 3, y + 1), snow[3])
        draw.line((x - 2, y - 2, x + 1, y - 2), WHITE)


def kiln(draw):
    bricks = ("#6b3034", "#974233", "#bc5232", "#db683e", "#f99353")
    dorf.stonework(draw, 10, 40, 43, 4)
    draw.rectangle((36, 9, 48, 29), BARK)
    for y in range(10, 29, 4):
        draw.rectangle((37, y, 47, y + 2), bricks[2])
        draw.line((37, y, 47, y), bricks[4])
        draw.point((42 + y % 8 // 2, y + 1), BARK)
    draw.rectangle((35, 6, 49, 10), BARK)
    draw.rectangle((35, 6, 49, 8), bricks[4])
    draw.line((37, 7, 47, 7), INK, 2)
    dome(draw, 31, 16, 22, 25, bricks)
    draw.ellipse((16, 23, 45, 48), BARK)
    draw.rectangle((16, 35, 45, 46), BARK)
    for i in range(9):
        a = i * math.pi / 8
        x, y = 31 + 13 * math.cos(a), 36 - 11 * math.sin(a)
        draw.rectangle((x - 2, y - 2, x + 2, y + 2), OAK)
        draw.line((x - 2, y - 2, x + 2, y - 2), PINE)
    draw.ellipse((20, 27, 41, 46), "#451c29")
    draw.rectangle((20, 36, 41, 46), "#451c29")
    draw.polygon(((20, 43), (22, 34), (25, 37), (28, 31), (31, 35),
                  (34, 29), (36, 37), (40, 34), (41, 44)), "#df4217")
    draw.polygon(((21, 43), (24, 37), (27, 41), (29, 35), (32, 40),
                  (35, 34), (36, 40), (39, 39), (40, 45)), "#ff911a")
    draw.polygon(((22, 44), (25, 40), (29, 42), (31, 38), (33, 41),
                  (36, 38), (39, 44)), "#ffeb55")
    draw.rectangle((9, 44, 53, 48), BARK)
    draw.line((9, 44, 53, 44), PINE)
    draw.line((12, 45, 51, 45), REDWOOD)
    for x in (23, 30):
        draw.ellipse((x, 39, x + 7, 44), BROWN)
        draw.ellipse((x, 39, x + 7, 42), OAK)
        draw.line((x + 1, 41, x + 4, 39), SUN)
    draw.line((48, 54, 56, 32), BARK, 4)
    draw.line((48, 54, 56, 32), PINE, 2)
    draw.rounded_rectangle((45, 47, 54, 56), radius=3, fill=BROWN)
    draw.rounded_rectangle((46, 47, 53, 54), radius=3, fill=OAK)
    draw.line((48, 52, 50, 48), PINE)


def barbarian(frame):
    """Schwere Stiefel, Fellkragen, roter Bart und eine erhobene Axt."""
    image = figuren.sprite(12)
    stamp = figuren.stamp
    for x, dy in ((7 - frame, frame), (15 + frame, 1 - frame)):
        stamp(image, x, 22 + dy, """
            .#####
            .#nmn#
            .#mmm#
            .#lll##
            .#mllk#
            .######
        """)
    stamp(image, 3, 13 + frame, """
        ....#####..######....
        ..##iiwwwiiwwwwii##..
        .#wwwwiswwwiswwwiwi#.
        #iissiisssisiissiis#.
        #nnn#llllmnmmmll#nn#
        #npo#mmnllmnmmll#nn#
        #nnn#mmmnlmmlmll#nn#
        #lll#llllllgglll#ll#
        #kkk#kkkkkgGgGkk#kk#
        .#nn#OOOrrrOOOll#nn#
        .#mn#rrrOrrrOrll#mn#
        ..###ddOOrOOrdll####
        .....############...
    """)
    stamp(image, 22 + frame, 9 + frame, """
        ...##...
        ...#G#..
        ...#G#..
        ..#gG#..
        ..#g#...
        ..#G#...
        .#gG#...
        .#g#....
        .#G#....
        #oo#....
        #nn#....
        #ll#....
        .##.....
    """)
    stamp(image, 21 + frame, 4 + frame, """
        ...##.##.
        ..#gG#iw#
        .##ttiiw#
        #siitssiw#
        #stttssiw#
        .##t#ksiw#
        ..###.#si#
        .......##
    """)
    stamp(image, 4, 2 + frame, """
        .##....######....##
        #iw#.##stttts##.#wi#
        #ig##swwwissts##gi#
        #ig#swwwisiittk#gi#
        .#i#swisstsiitk#i#
        ..##ttttggtkkkk##
        ...#GGgggggggGG#
        ...#dmmnoooooom#
        ..#Oormmd##omd##
        ..#rOomow#now#n#
        ..#Ornnnw#nnw#n#
        ..#drOrooopnonn#
        ...#OrOmmrrmmrO#
        ...#dOrr#ii#rOd#
        ....#dOrrrrroO#
        .....#dOrOorO#
        ......#ddOOd#
        ........####
    """)
    image.save(dorf.ASSETS / f"barbar{frame}.png", optimize=True)


def duck(frame):
    image, draw = dorf.canvas()
    for x in (10 + frame * 2, 18 - frame * 2):
        draw.rectangle((x, 22, x + 1, 27), "#ca6620")
        draw.line((x, 27, x + 4, 27), "#ffad26", 2)
    draw.polygon(((2, 13 + frame), (10, 17), (18, 14), (22, 13), (24, 19),
                  (21, 23), (17, 25), (9, 24), (5, 21)), "#b0b0bc")
    draw.ellipse((5, 14, 23, 23), "#eee7cb")
    draw.ellipse((6, 14, 19, 21), "#fcf8df")
    draw.polygon(((3, 14 + frame), (9, 16), (13, 14 + frame),
                  (17, 17), (14, 21 + frame), (8, 20)), "#8e644f")
    draw.line((6, 16, 12, 17, 15, 16), "#edbd77", 2)
    draw.line((9, 20, 14, 20, 17, 18), "#376c9c")
    draw.ellipse((16, 13, 24, 22), "#893f38")
    draw.line((17, 15, 22, 17, 24, 16), WHITE, 2)
    dy = frame
    draw.ellipse((14, 6 + dy, 25, 15 + dy), "#0e534a")
    draw.ellipse((15, 6 + dy, 24, 12 + dy), "#208867")
    draw.line((16, 9 + dy, 18, 7 + dy, 21, 7 + dy), "#6ace80")
    draw.rectangle((21, 9 + dy, 22, 11 + dy), INK)
    draw.point((21, 9 + dy), WHITE)
    draw.polygon(((24, 11 + dy), (29, 12 + dy), (28, 14 + dy),
                  (24, 14 + dy), (23, 13 + dy)), OAK)
    draw.line((24, 12 + dy, 28, 12 + dy), "#ffd43e")
    dorf.save(image, f"duck{frame}", (5, 24, 25, 30))


def flowers():
    image, draw = dorf.canvas()
    for x, y in ((7, 24), (19, 25), (24, 21), (11, 26), (20, 28)):
        flora.grass(draw, x, y)
    colors = ((WHITE, "#edcfd3"), ("#ff7498", "#be405c"), ("#ffe64c", "#e98627"),
              ("#d5a4ff", "#956bce"))
    for i, (x, y, h) in enumerate(((16, 8, 9), (24, 12, 8), (9, 12, 11),
                                    (16, 16, 10), (6, 19, 7), (23, 20, 7))):
        draw.line((x, y, x - 1, y + h), "#337c41", 2)
        draw.line((x, y + h - 2, x + 3, y + h - 5), "#a5d944", 2)
        bright, dim = colors[i % 4]
        for u, v in ((0, -2), (-2, 0), (2, 0), (0, 2)):
            draw.ellipse((x + u - 1, y + v - 1, x + u + 1, y + v + 2), dim)
            draw.line((x + u - 1, y + v, x + u, y + v - 1), bright, 2)
        draw.rectangle((x - 1, y, x + 1, y + 1), "#f8961f")
        draw.line((x - 1, y - 1, x, y - 1), SUN)
    dorf.save(image, "flowers", (4, 23, 28, 29), flora.LEAF)


def wheat():
    image, draw = dorf.canvas()
    for x, y, tilt in ((8, 8, -1), (18, 3, 0), (24, 9, 1), (12, 5, 0), (19, 12, 1)):
        draw.line((x - 3 * tilt, 27, x, y), OAK, 2)
        draw.line((x - 3 * tilt, 27, x - 2 * tilt, y + 8), PINE)
        for j in range(3):
            u, v = x - tilt * j, y + 3 * j
            for dx in (-1, 1):
                draw.line((u, v + 5, u + 2 * dx, v + 2), "#b2731d", 3)
                draw.line((u, v + 4, u + 2 * dx, v + 2), "#ffba32", 2)
                draw.line((u + dx, v + 3, u + 2 * dx, v + 2), SUN)
        draw.line((x, y + 2, x, y - 1), "#ffdc4c")
    for u, v, t in ((11, 28, -1), (16, 28, 1), (21, 28, 1), (17, 26, -1)):
        draw.polygon(((u, v), (u + 2 * t, v - 6), (u + 6 * t, v - 8),
                      (u + 4 * t, v - 3)), "#92ab46")
        draw.line((u, v, u + 5 * t, v - 7), "#ebcf48")
    dorf.save(image, "wheat", (5, 25, 27, 30), "#724026")


def brick(draw, x, y):
    draw.polygon(((x, y), (x + 11, y - 5), (x + 18, y - 2), (x + 18, y + 4),
                  (x + 7, y + 9), (x, y + 6)), "#812c33")
    draw.polygon(((x, y), (x + 7, y + 3), (x + 7, y + 8), (x, y + 5)), "#b8402c")
    draw.polygon(((x + 7, y + 3), (x + 18, y - 2), (x + 18, y + 3),
                  (x + 7, y + 8)), "#df5936")
    draw.polygon(((x, y), (x + 11, y - 5), (x + 18, y - 2), (x + 7, y + 3)), "#ff8e52")
    draw.line((x, y, x + 7, y + 3, x + 18, y - 2), "#ffc178")
    for dx, dy in ((6, 0), (10, -2), (13, -3)):
        draw.line((x + dx, y + dy, x + dx + 1, y + dy), "#ab4331")
    draw.point((x + 9, y + 6), CORAL)
    draw.point((x + 14, y + 3), WINE)


def materials():
    image, draw = dorf.canvas()
    for x, y in ((2, 16), (11, 19), (6, 11)):
        brick(draw, x, y)
    dorf.save(image, "brick", (3, 21, 30, 30), BARK)
    image, draw = dorf.canvas()
    # Länglicher Brotlaib mit drei hell aufgesprungenen Einschnitten.
    draw.polygon(((2, 18), (6, 12), (18, 6), (24, 6), (29, 11), (29, 17),
                  (26, 21), (13, 27), (7, 27), (3, 24)), "#88402c")
    draw.polygon(((2, 18), (6, 12), (18, 6), (24, 6), (28, 10), (28, 16),
                  (22, 21), (13, 25), (6, 25), (2, 22)), "#bd5d2e")
    draw.polygon(((2, 18), (6, 12), (18, 6), (24, 6), (28, 11),
                  (26, 15), (10, 23), (4, 22)), "#e99b38")
    draw.line((3, 18, 7, 12, 19, 6, 23, 6), PINE, 2)
    for x, y in ((7, 13), (13, 10), (19, 7)):
        draw.line((x, y, x + 4, y + 2, x + 6, y + 6), BROWN, 3)
        draw.line((x, y, x + 3, y + 3, x + 5, y + 6), SUN, 2)
        draw.point((x, y), WHITE)
    for x, y in ((5, 20), (8, 18), (17, 19), (21, 14), (26, 11)):
        draw.point((x, y), SUN)
    dorf.save(image, "bread", (2, 20, 28, 29), BARK)


def weapons(iron):
    prefix = "iron" if iron else ""
    dark, side, top = ((eisen.BLUE, eisen.STEEL, eisen.SILVER)
                       if iron else (dorf.STEEL, dorf.IRON, dorf.SILVER))
    for name in ("sword", "shovel"):
        image, draw = dorf.canvas()
        if iron:
            eisen.handle(draw)
        else:
            dorf.haft(draw, (4, 27), (22, 9))
        if name == "sword":
            width = 4 if iron else 3
            draw.polygon(((12 - width, 19 - width), (24, 3), (29, 2),
                          (28, 8), (12 + width, 19 + width)), dark)
            draw.polygon(((12 - width, 19 - width), (24, 3), (29, 2),
                          (12, 19)), top)
            draw.line((12, 19, 28, 3), side, 2)
            draw.line((12 - width, 19 - width, 24, 3, 29, 2), WHITE)
            if iron:
                draw.line((15, 16, 23, 8), eisen.ICE)
            draw.line((5, 13, 18, 26), INK, 5)
            draw.line((5, 13, 18, 26), BROWN, 3)
            draw.line((6, 13, 18, 25), SUN if iron else PINE, 2)
            draw.rectangle((10, 18, 13, 21), BARK)
            draw.rectangle((10, 18, 12, 20), RUBY if iron else OAK)
            draw.point((10, 18), WHITE)
            draw.rectangle((2, 26, 5, 29), OAK)
            draw.line((2, 26, 5, 26), SUN)
        else:
            draw.polygon(((12, 9), (20, 3), (28, 3), (29, 11), (23, 19),
                          (18, 17), (14, 14)), dark)
            draw.polygon(((12, 9), (21, 3), (28, 3), (27, 10), (22, 17),
                          (18, 14)), side)
            draw.polygon(((13, 9), (21, 3), (28, 3), (19, 12)), top)
            draw.line((14, 8, 21, 3, 28, 3, 28, 10), WHITE)
            draw.line((15, 16, 23, 8), dark, 3)
            draw.line((15, 15, 22, 8), top)
            draw.line((13, 17, 17, 13), BROWN, 3)
            draw.line((13, 16, 16, 13), PINE)
            draw.line((2, 24, 7, 29), BROWN, 3)
            draw.line((2, 23, 8, 29), SUN if iron else OAK)
        dorf.save(image, prefix + name)


def geyser():
    image, draw = dorf.canvas()
    draw.ellipse((2, 13, 29, 28), SHALE)
    for x, y, w in ((3, 14, 8), (10, 12, 7), (16, 10, 7), (21, 13, 7)):
        flora.boulder(draw, x, y, w, 6)
    draw.ellipse((3, 15, 28, 25), "#217b9c")
    draw.ellipse((4, 16, 27, 24), "#31c7c7")
    draw.ellipse((7, 17, 24, 23), "#78f7e2")
    draw.ellipse((11, 18, 20, 22), "#e8fffe")
    for x, y, width in ((2, 18, 5), (5, 23, 7), (11, 24, 7), (18, 24, 6), (24, 19, 5)):
        flora.boulder(draw, x, y, width, 5)
    # Ein leichter Dunst ohne dunkle Kontur. Der Wasserstrahl entsteht im Spiel.
    final, draw = dorf.canvas()
    draw.ellipse((2, 21, 30, 30), (13, 36, 44, 90))
    outline = Image.new("RGBA", image.size, INK)
    outline.putalpha(image.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    final.alpha_composite(outline)
    final.alpha_composite(image)
    steam, draw = dorf.canvas()
    for x, y in ((10, 16), (16, 14), (22, 17)):
        draw.line((x, y, x - 2, y - 4, x + 1, y - 8, x, y - 12), (213, 255, 249, 118), 3)
        draw.line((x, y, x - 2, y - 4, x + 1, y - 8), (243, 255, 253, 194))
    final.alpha_composite(steam)
    final.save(dorf.ASSETS / "geyser.png", optimize=True)


if __name__ == "__main__":
    dorf.ASSETS.mkdir(exist_ok=True)
    for name, builder in (("tower", tower), ("tent", tent), ("well", well), ("kiln", kiln),
                          ("mill", mill), ("igloo", igloo), ("ruin", ruin)):
        hut(name, builder)
    hut("thatch", lambda draw: cottage(draw, False))
    hut("thatch_open", lambda draw: cottage(draw, True))
    for frame in range(2):
        barbarian(frame)
        duck(frame)
    flowers()
    wheat()
    materials()
    weapons(False)
    weapons(True)
    geyser()
