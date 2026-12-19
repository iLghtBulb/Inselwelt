"""Kleidung auf dem 32er-Raster der Entdecker, vor Spiegelung und Zoom."""
import pygame as pg


YARN = {
    "fox": ("#ffae84", "#ff735d", "#d34145", "#912f44"),
    "sky": ("#b1faff", "#57cfee", "#2780ca", "#2b4576"),
    "sun": ("#fff1a1", "#ffc53d", "#ed822f", "#a74b2e"),
}
COLORS = {
    "#": "#211e3b", "s": "#384977", "m": "#6188b8", "b": "#97c9e6",
    "i": "#daf7ff", "w": "#fffef3", "f": "#ffe5bf", "t": "#bc8a77",
    "l": "#713842", "o": "#be6739", "g": "#ffc336", "y": "#fff68a",
}


def _stamp(surface, left, top, art, colors=COLORS):
    for y, row in enumerate(art.split(), top):
        for x, key in enumerate(row, left):
            if key != ".":
                surface.set_at((x, y), colors[key])


def outfit(figure, name, frame, armor, warm):
    image = figure.copy()
    # Der Körper hebt sich beim Schritt um ein Pixel, der Arm schwingt nach vorn.
    dy, arm = -frame, 9 + frame * 3
    if warm:
        wool = {**COLORS, **dict(zip("aAcD", YARN[name]))}
        # Die breite Krempe der Sommerhüte durch eine Strickmütze ersetzen.
        image.fill((0, 0, 0, 0), (0, 0, 32, 10 + dy))
        image.fill((0, 0, 0, 0), (0, 10 + dy, 9, 5))
        image.fill((0, 0, 0, 0), (24, 10 + dy, 8, 4))
        _stamp(image, 6, 0, """
            .....####.............
            ....#wwwf#............
            ....#wwff######.......
            ....#fft#aaaAAc##.....
            .....##aAAAcAAAcc#....
            ....#aAAcAAAccAAcD#...
            ...#aAAcAAAccAAcDc#...
            ...#AAcAAAccAAcDcD#...
            ..##AcAAAccAAcDcDD##..
            .#wwwwwwwwwwwwwwfff#..
            .#wffffwffffwffffft#..
            ..#ffttffttffttttt#...
            ...################...
        """, wool)
        _stamp(image, 10, 19 + dy, """
            ..##........##
            .#AAAAAcaAAAcD#
            .#AcccAcgAcccD#
            .#AcDcAcgAcDcD#
            .#ccDcAcgAcDcD#
            #wwwwfwwfwwfwf#
            .#ffttffttfftt#
            ..############
        """, wool)
        _stamp(image, arm - 1, 19 + dy, """
            ..####.
            .#aAAc#
            #aAAcD#
            #AcccD#
            #wwfff#
            .#ftt#.
            ..###..
        """, wool)
    if armor:
        _stamp(image, 10, 18 + dy, """
            ..##........##.
            .#bbm#.....#ib#
            .#wiibs###sbiw#
            .#ibmmwiibbbim#
            .#bmmsibibbbms#
            .#mmssmbibbms#.
            .#olllggyllol#.
            ..#sssgggsss#..
            ...#########...
        """)
        _stamp(image, arm - 2, 18 + dy, """
            ...####..
            ..#wiib#.
            .#wiibbm#
            #wibbmms#
            #mmsmmgs#
            .#s###s#.
            ..#ibs#..
            ...###...
        """)
    if warm:
        _stamp(image, 12, 18 + dy, """
            .##..........
            #wf##......#.
            #wwwf######f#
            .#tffwwffwft#
            ...##ttftt#..
        """)
    return image


def equipment_icon(name):
    image = pg.Surface((22, 22), pg.SRCALPHA)
    if name == "shears":
        _stamp(image, 0, 0, """
            ...##............##...
            ...#w#..........#i#...
            ...#wi#........#ib#...
            ....#wi#......#ib#....
            ....#wib#....#ibm#....
            .....#wib#..#ibm#.....
            ......#wib##ibm#......
            .......#wibibm#.......
            ........#wibm#........
            .........#gg#.........
            .........#yo#.........
            ........#ibib#........
            ..######ib##ib######..
            .#gggooo#....#ooogggo#
            #gyg####......####gygo#
            #gg#...#......#...#ggo#
            #go#...#......#...#goo#
            #oo#...#......#...#ool#
            .#oo###o#....#o###ool#
            ..#oooo#......#ooool#.
            ...####........####...
        """)
    else:
        _stamp(image, 0, 0, """
            ......##########......
            .....#ff#llll#ff#.....
            ....#wwwf#ll#fwww#....
            ...#owwwff##ffwwwo#...
            ..#googwwffffwwggoo#..
            ..#ggooowwwwwwgooggo#.
            .#ggolgoowwwwooglogg#.
            .#ggolgoogllgoogloog#.
            .#goolgooggygooglooo#.
            #ggol#gooolloooo#loog#
            #gool#goooggoooo#looo#
            #oool#gooolloooo#lool#
            #ool#goooollooooo#lol#
            #wwf#goooollooooo#fww#
            #wff#gooooggooooo#ffw#
            .###ogoooollooooool##.
            ....#oooooggooooo#....
            ....#oolllllllloo#....
            ....#wwwwwwwwwwwf#....
            ....#ffffwffwffft#....
            .....############.....
        """)
    return image
