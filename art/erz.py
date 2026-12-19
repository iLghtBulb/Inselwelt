"""Kleine Höhlengrafiken für die Inselwelt. Der Generator benötigt Pillow."""

if __package__:
    from .dorf import ASSETS, BARK, CEDAR, CHESTNUT, INK, OAK, PINE, SUN, canvas, save
else:
    from dorf import ASSETS, BARK, CEDAR, CHESTNUT, INK, OAK, PINE, SUN, canvas, save


def chunk(draw, x, y, radius, colors):
    """Ein kantiges Bruchstück mit unterschiedlich hellen Facetten."""
    dark, side, front, top, gleam = colors
    r = radius
    a = (x - r, y - 2)
    b = (x - 2, y - r + 1)
    c = (x + r - 3, y - r + 1)
    d = (x + r, y - 2)
    e = (x + r - 1, y + r - 2)
    f = (x, y + r)
    g = (x - r, y + r - 3)
    h = (x + 1, y)
    j = (x - 2, y + r - 2)
    draw.polygon((a, b, c, d, e, f, g), dark)
    draw.polygon((h, d, e, j), side)
    draw.polygon((a, h, j, (g[0], g[1] - 2)), front)
    draw.polygon((a, b, c, d, h), top)
    draw.line((a, b, (x, b[1])), gleam)
    draw.line((h, (x + 3, y - 1)), front)
    draw.line((g, a, b, c, d), dark)


def deposits():
    coal = ("#100e20", "#252337", "#343951", "#49516a", "#97a8be")
    iron = ("#462335", "#873336", "#bd4531", "#e36a42", "#ffae6e")
    gold = ("#813732", "#c8611f", "#f99c1b", "#ffdc33", "#fffdaa")
    for name, colors in (("coal", coal), ("iron", iron), ("gold", gold)):
        image, draw = canvas()
        if name == "coal":
            lumps = ((14, 11, 8), (24, 17, 5), (8, 20, 6), (17, 22, 6))
        elif name == "iron":
            lumps = ((20, 12, 8), (11, 16, 8), (22, 21, 6))
        else:
            lumps = ((16, 14, 10), (7, 21, 4), (22, 21, 6))
        for x, y, r in lumps:
            chunk(draw, x, y, r, colors)
            if name == "iron":
                # Helle Metalladern im roten Erz.
                draw.polygon(((x - r + 1, y), (x - 3, y - 3), (x, y - 3),
                              (x + 4, y - 1), (x, y + 3), (x - 2, y + 1),
                              (x - r + 1, y + 3)), "#69748b")
                draw.line((x - r + 1, y, x - 3, y - 3, x, y - 3, x + 3, y - 1),
                          "#c2d6dc", 2)
                draw.line((x - 3, y - 3, x, y - 3), "#ffffee")
            elif name == "coal":
                draw.line((x - r + 2, y - 2, x - 2, y - r + 2), "#96a6bf")
                draw.point((x + 2, y - r + 2), "#6d7897")
        for x, y in ((4, 25), (26, 26), (11, 27)):
            draw.line((x, y, x + 2, y), colors[1], 2)
            draw.point((x, y), colors[3])
        if name == "gold":
            for x, y, length in ((5, 9, 1), (25, 6, 2), (14, 16, 1)):
                draw.line((x - length, y, x + length, y), SUN)
                draw.line((x, y - length, x, y + length), "#fffeed")
        save(image, name, (2, 20, 30, 29))


def torch(frame):
    image, draw = canvas()
    draw.rectangle((14, 13, 17, 28), CHESTNUT)
    draw.rectangle((14, 14, 15, 27), CEDAR)
    draw.line((14, 16, 14, 25), PINE)
    draw.rectangle((12, 12, 19, 17), BARK)
    for y in (14, 16):
        draw.line((12, y, 19, y - 1), OAK)
        draw.line((13, y, 15, y), SUN)
    draw.line((13, 18, 18, 18), "#7b7990")
    draw.line((14, 18, 15, 18), "#d8dce2")

    flame = (
        ((10, 10), (11, 6), (13, 8), (16, 2), (17, 7), (19, 5), (21, 10)),
        ((10, 10), (10, 8), (12, 9), (13, 5), (17, 1), (16, 6),
         (18, 8), (21, 6), (21, 10)),
    )
    draw.polygon((*flame[frame], (19, 13), (12, 13)), "#df3b18")
    draw.polygon(((11, 10), (13, 10), (15 + frame, 5), (18, 10),
                  (19, 8), (19, 12), (16, 14), (13, 13)), "#ff8617")
    draw.polygon(((13, 12), (14, 9), (15, 10), (16 + frame, 7),
                  (18, 12), (16, 14), (14, 14)), "#ffdc37")
    draw.line((15, 13, 16, 11, 16, 13), "#fffdd0")
    draw.line((9 + frame, 4 - frame, 9 + frame, 5 - frame), "#ffae26")
    draw.point((21 - frame, 3 - frame), SUN)
    save(image, f"torch{frame}", (10, 26, 21, 30), "#462331")


def ladder(shaft):
    image, draw = canvas()
    if shaft:
        # Die Sprossen verschwinden im Schatten hinter der vorderen Schachtkante.
        draw.polygon(((2, 19), (7, 11), (24, 11), (29, 19), (29, 25),
                      (26, 27), (5, 27), (2, 25)), BARK)
        draw.polygon(((3, 21), (8, 12), (23, 12), (28, 21),
                      (27, 24), (4, 24)), "#100f20")
        for x, far in ((3, 8), (28, 23)):
            draw.line((x, 22, far, 12), CEDAR, 3)
            draw.line((x, 21, far, 12), PINE)
        draw.rectangle((6, 10, 25, 13), BARK)
        draw.line((6, 10, 25, 10), PINE)
        draw.line((7, 11, 24, 11), CEDAR)
    start, end = (6, 23) if shaft else (2, 28)
    left, right = (10, 19) if shaft else (7, 21)
    for x in (left, right):
        draw.rectangle((x - 1, start, x + 3, end), INK)
        draw.rectangle((x, start, x + 2, end), CHESTNUT)
        draw.line((x, start, x, end), PINE)
        draw.line((x + 1, start, x + 1, end), OAK)
        draw.line((x, start, x + 2, start), SUN)
        if shaft:
            draw.rectangle((x, 17, x + 2, end), "#774235")
            draw.line((x, 17, x, end), CEDAR)
            draw.rectangle((x, 21, x + 2, end), "#462837")
    for y in range(start + 2, end - 1, 5):
        dim = shaft and y > 15
        draw.rectangle((left, y, right + 2, y + 2), BARK)
        draw.line((left, y, right + 2, y), CEDAR if dim else PINE)
        draw.line((left, y + 1, right + 2, y + 1), CHESTNUT if dim else OAK)
        for x in (left + 1, right + 1):
            draw.point((x, y + 1), INK)
    if shaft:
        draw.rectangle((3, 23, 28, 27), BARK)
        draw.rectangle((3, 23, 28, 25), CEDAR)
        draw.line((3, 23, 28, 23), PINE)
        draw.line((9, 25, 16, 25), CHESTNUT)
        draw.point((5, 24), INK)
        draw.point((26, 24), INK)
    save(image, "ladder" if shaft else "climb", (2 if shaft else 6, 24, 29 if shaft else 25, 30))


def wall():
    image, draw = canvas()
    draw.polygon(((2, 11), (6, 5), (17, 2), (29, 8), (29, 25),
                  (25, 28), (5, 28), (2, 25)), INK)
    for x, y, w, h, shade in ((2, 15, 11, 11, "#5a5777"), (13, 16, 12, 12, "#716989"),
                              (24, 13, 6, 13, "#524b69"), (4, 6, 13, 12, "#797392"),
                              (16, 3, 12, 11, "#6a637e"), (9, 3, 10, 8, "#9389a7")):
        right, base = x + w - 1, y + h - 1
        draw.polygon(((x, y + 3), (x + 3, y), (right - 2, y), (right, y + 3),
                      (right, base - 2), (right - 3, base), (x, base)), "#403e59")
        draw.polygon(((x, y + 3), (x + 3, y), (right - 2, y), (right - 2, base - 4),
                      (x + 2, base - 2), (x, base - 2)), shade)
        draw.polygon(((x, y + 3), (x + 3, y), (right - 2, y),
                      (right - 3, y + 3), (x + 1, y + 4)), "#a69bb2")
        draw.line((x, y + 3, x + 3, y, right - 2, y), "#c7bfd0")
    draw.line((16, 11, 13, 14, 14, 16, 11, 18), INK)
    draw.line((24, 19, 20, 22, 22, 25), "#39364f")
    for x, y in ((3, 26), (8, 25), (25, 26), (19, 27)):
        draw.rectangle((x, y, x + 3, y + 1), "#544e6e")
        draw.line((x, y, x + 2, y), "#9a90a8")
    save(image, "wall", (1, 22, 30, 30))


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    deposits()
    torch(0)
    torch(1)
    ladder(True)
    ladder(False)
    wall()
