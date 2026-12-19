"""Erzeugt die kleinen Pixel-Figuren. Nur zum Zeichnen wird Pillow gebraucht."""

from pathlib import Path

from PIL import Image, ImageColor, ImageDraw


ASSETS = Path(__file__).resolve().parents[1] / "assets"
INK = "#20233c"
COLORS = {
    "#": INK,
    "w": "#fffdf1",
    "i": "#ece6cd",
    "s": "#b6b6bd",
    "t": "#808196",
    "k": "#45415a",
    "g": "#ffca45",
    "G": "#d78032",
    "o": "#ff884f",
    "O": "#b54344",
    "c": "#98f4ef",
    "b": "#5eb5d7",
    "B": "#387499",
    "K": "#30486d",
    "p": "#ffa192",
    "P": "#dc6566",
    "r": "#d24444",
    "d": "#773541",
    "l": "#713e3e",
    "m": "#ad5940",
    "n": "#de8551",
    "u": "#633947",
    "~": "#d9ffff",
    "-": (190, 248, 255, 164),
    "+": (166, 244, 255, 88),
}


def stamp(image, x, y, pattern, palette=COLORS):
    """Ein Zeichen ist ein Pixel. Punkte lassen den Untergrund sichtbar."""
    pixels = {key: ImageColor.getrgb(value) if isinstance(value, str) else value
              for key, value in palette.items()}
    for row, line in enumerate(pattern.strip().split()):
        for column, color in enumerate(line):
            if color != ".":
                image.putpixel((x + column, y + row), pixels[color])


def sprite(width, depth=4):
    image = Image.new("RGBA", (32, 32))
    shadow = ImageDraw.Draw(image)
    shadow.ellipse((16 - width, 29 - depth, 16 + width, 30), (26, 26, 55, 45))
    shadow.ellipse((18 - width, 30 - depth, 15 + width, 30), (26, 26, 55, 56))
    return image


def cow(frame):
    image = sprite(13)
    # Beine und Schweif liegen hinter dem Körper.
    for x in (10, 21):
        stamp(image, x - 2 * frame, 21, """
            ####
            #st#
            #st#
            #tt#
            #kk#
            ####
        """)
    for x in (5, 16):
        stamp(image, x + 2 * frame, 21, """
            #####
            #iis#
            #wis#
            #wis#
            #is##
            #kkk#
            #ktk#
            #####
        """)
    stamp(image, 0, 12 - frame, """
        ....####
        ..##ii##
        .#ii##
        .#s#
        .#s#
        .###
        #tk#
        #kk#
        .#k#
        ..#
    """)
    stamp(image, 3, 8, """
        ......############
        ...###wwwwwikkkkkk###
        ..#ktkkwwwwktkkkkiiii#
        .#tkkkkkwwwwkkkkiwwwww#
        .#kkkkkkwwwiwkkwwwwwwi#
        #ikkkkkwwwwwwwwwwwwiii#
        #wkkkkwwwwwwwwwwiiikks#
        #wwkkwwwwwwwwwiiikkkks#
        #wwwwwwwwwwwwiiiikkkkk#
        #iwwwwwwwwwwiiiiikkkk#
        #iiwwwwwkkkiiissskkk#
        .#iiiiikktkkissssst#
        .#siiiikkkkksssstt#
        ..#ssisskkkssstt##
        ...##ssssttt#####
        .....###PPpP#
        ........#####
    """)
    stamp(image, 18, 19, """
        ##r#####
        #Orrrd#
        .##gd##
        ..#gg#
        ..####
    """)
    stamp(image, 12, 4 + frame, """
        .....##........##
        ....#ig#......#g#
        ....#ig#.....#ig#
        ....#iig#####igG#
        .####wwwwwiiiss####
        #ktkiwwwwwikkkkkwik#
        #kkkwwwwwwkkktkkkik#
        .#P#wwwwwwikkkkk###
        ..##iiwwwwwikkkk#
        ...#i#wiwwwkk#wk#
        ...#i##iwwwwk##i#
        ...#i##iwwwwi##i#
        ...#sipiiiiiiipi#
        ....#s########ss#
        ....##ppppppppp##
        ....#ppwiipppppp#
        ....#pPdppppPdpp#
        ....#ppppppppppP#
        .....#PPppppPPP#
        ......#########
    """)
    return image


def sheep(frame):
    image = sprite(12)
    for x in (11, 21):
        stamp(image, x - frame, 21, """
            ####
            #kk#
            #kk#
            #kk#
            ####
        """)
    for x in (6, 16):
        stamp(image, x + frame, 22, """
            #####
            #tkk#
            #tkk#
            .#kk#
            .#kk#
            .#kk#
            .####
        """)
    stamp(image, 1, 7, """
        .........####..####
        ......###wwww##wwww##
        ....##wwwwwwwwwwwwwwi#
        ...#wwwwwiwwwwwwiwwii##
        ..#wwwwiiwwwwwwwwiiiww#
        ..#iwwwwwwwwwwwwwwwiwi#
        .###iwwwwwwiwwwwwwwwii#
        #ww#wwwwwwiiwwwwwwwwiii#
        #wi#wwiwwwiiwwwwwwwiiiis#
        #ii#wwiiwwwwwwwiiwiiiiis#
        .##iwwiiiiwwwwwwiiiisiss#
        ..#iiwwiwwwwwwwwiiissss#
        ...#iiiiwwwwwiiiiiiisis#
        ...#siisiiiiiiisiiisss#
        ....#sssiiiiisssiiss##
        .....##ssissss###ss#
        .......##sssss#..##
        .........#####
    """)
    stamp(image, 12, 6 + frame, """
        .......####.###
        .....##wwww#wi##
        ....#wwwwwwwwwwi#
        ...#wwiwwwwiwwwwi#
        ...#iwwwwwwwwwwii#
        .##siwwiwwwiiwiis##
        #tk#siiissistsskktk#
        #kkk#ssskkktkkktkkk#
        #kpk#kktkktttkk#ppk#
        .###ktkkkktttkkk###
        ....#kw#kkkktw#k#
        ....#k##kkkkk##k#
        ....#kkkktsttkkk#
        .....#kktsppstkk#
        ......#ktt##ttk#
        .......##kkkk##
        .........####
    """)
    return image


def fish(frame):
    image = Image.new("RGBA", (32, 32))
    stamp(image, 3, 10 + frame * 2, """
        ..##.......#
        ..#g##...##g#
        ...#og###ogg#
        ...#ooO#Ooog#
        ..#og##..####
        .#og#
        .###
    """)
    stamp(image, 9, 8, """
        .....####
        ....#oooO#
        ..###gggg###
        .#oggggggwwo##
        #Oogwwoogwwggg#
        #oowwooogwg#wg#
        #Oowwoooowg##gg#
        .#oowiooOowwoo#
        ..##OiooogooO#
        ....#Ogg#####
        .....###.
    """)
    stamp(image, 1, 19 - frame, """
        ...---..++...........----...
        .~~...--.........-~~.....--.
        .......++...--..............
    """)
    stamp(image, 26, 8 - 3 * frame, """
        ..-~
        ..-.
        ....
        .~..
    """)
    return image


def shark(frame):
    image = Image.new("RGBA", (32, 32))
    stamp(image, 0, 8 + frame * 3, """
        ##........
        #b##......
        .#bb##....
        .#bbbB#...
        ..#bbBB###
        ..#bBBBBBB#
        ...#BBBBKK#
        ...#BBKKK#
        ..#BBK###
        .#BBK#
        .#K##
        .##
    """)
    stamp(image, 6, 3, """
        .......##.................
        .......#b##...............
        .......#cbB#..............
        .......#cbBB#.............
        ......#cbbBBB#............
        ......#cbBBBBB#...........
        .....#bbBBBBBBB#####......
        ...##bBbccccccbbbbbb##....
        .##bbcbbbbbbbbbbbbbbbB##..
        #bbbbbBBBBbbBbbBbbbbbbBB#.
        #bbBBBBBBBbBbbBbbbbb##BB#.
        #BBBBBBBBBBbBBbBBbbB#w#BB#
        #BBBBBBBBBBBBBBBBBBB###BB#
        #KBBBBBBBBbBBBBBBBbbiiiis#
        #KKKBBiBBbbBBiiiii######s#
        .##KssiBbbBBiiwww#dw#w#d#
        ...##isbbbBiiwwwww#dww##
        .....#bbbBKssiiiiiww##
        ....#bbBK###########
        ....#BBK#.................
        ....#K##..................
        ....##
    """)
    stamp(image, 0, 23 + frame, """
        .-~~-....+...........+...---..
        .....--...........-~~~--...~~-.
        .......--.....--~~.....+......
        ..........---....+............
    """)
    stamp(image, 0, 7 - frame, """
        ..-....
        ......~
        ...-...
    """)
    return image


# Jacke und Mütze, Haare und Gesicht der drei Entdecker.
SCOUTS = {
    "fox": ("#ffd4af", "#ff735d", "#d34145", "#912f44", "#9d4833", "#5d3233",
            "#ffcea0", "#dd8b61", "#f06e60"),
    "sky": ("#c1fffb", "#57cfee", "#2780ca", "#2b4576", "#352e50", "#20203d",
            "#ea9e69", "#ba604c", "#e75b57"),
    "sun": ("#fff1a1", "#ffc53d", "#f18937", "#a74b2e", "#703934", "#3a2a3d",
            "#ac5e47", "#733543", "#ec7059"),
}

HATS = {
    "fox": (6, 1, """
        ........#####.......
        .......#wwwwi#......
        ......#wwwwiis#.....
        .....##iiissa###....
        ....#aAAAccccccb#...
        ...#aAAAcccccccbb#..
        ..#aAAAccccccccbb#..
        ..#AAAccccccccbbb#..
        .##ccccccccbbbbbD##.
        #aaAAAAAAAAAccccccb#
        #cAAAcAAAAAcccccbbb#
        #cccccccccbbbbbbDDD#
        .###bbbbbDD########.
        ....######..........
    """),
    "sky": (5, 1, """
        .........#####.........
        .......##ccccc##.......
        .....##aaAAAAAcc##.....
        ....#caAAAAAAAAccb#....
        ...#caAAAAAAAAAcccb#...
        ..#caAAAAAAAcccwwcc#...
        ..#cAAAAAAAcccwwwwb#...
        ..#cAAAcccccccwwwcb##..
        ..#ccccccbbbbbbbDDccc##
        ..#bbbbbbDDDD##########
        ...#bbDDb##............
        ....#####..............
    """),
    "sun": (3, 0, """
        .........########........
        ........#aaaaaAAc#.......
        .......#aAAAAAAAcc#......
        ......#aaAAAAAAAccb#.....
        ......#aAAccAAccccb#.....
        .....#aAAAAAAAAAcccb#....
        .....#rrroorrroorrrd#....
        ....#amrrrrrrrrrrrdcb#...
        ..##aaAcccccccAAAccccb##.
        .#aaAAAAAAAAAAAAAAAAAccb#
        #aAAAAAAAAAccccccccccbbb#
        #ccccccccbbbbbbbbbbDDDD#
        .#####bbDDDD###########
        ......######
    """),
}


def scout(name, frame):
    image = sprite(11, 3)
    palette = dict(COLORS, **dict(zip("aAcbDHhfp", SCOUTS[name])))
    # Die dunkleren Schuhe sind weiter hinten.
    stamp(image, 16 + 2 * frame, 22 - frame, """
        ######
        #BKKK#
        #BKKK#
        .#lll##
        .#lmmml#
        .#llluu#
        .#######
    """)
    stamp(image, 11 - 2 * frame, 22 - frame, """
        ######
        #bBBK#
        #BBBK#
        #nmmll#
        #lmnmml#
        #llmmll#
        ########
    """)
    dy = -frame
    stamp(image, 5, 15 + dy, """
        ...#######
        ..#ginnml#
        .#innnnnm#
        .#nmllmmm#
        #mmnnnmlm#
        #nmnngmlm#
        #nmmlmlml#
        #mnnnmmlu#
        .#mmllllu#
        ..#######
    """)
    stamp(image, 9, 16 + dy, """
        ....##########
        ...#wwwwwwwwwi#
        ..#iAAAAAAAAci#
        ..#mcAAAAAAAcb#
        ..#mcgAAAwAAcb#
        ..#mccAAAAAccb#
        ..#bccccccbccb#
        ..#bbbllllglll#
        ...#BKKBKKKKK#
        ....##########
    """, palette)
    stamp(image, 9 + frame * 3, 19 + dy, """
        ..###.
        .#aAc#
        #aAcc#
        #cccb#
        #bbi##
        #ihf#
        .###
    """, palette)
    stamp(image, 8, 8 + dy, """
        ......########...
        ...###DDDDDDDD##.
        ..#DDDDDDDDDHHD#.
        .#DDDDDDHHHhhHH#.
        #DDDDDDDHhhhhhh#.
        #DDDDDDHhhhhhhh#.
        #DDH##HHhhh##hh#.
        #DH#hfHhhhh#whh#.
        .#H#hhHhhhh##hhh#
        ..#Hffhhphhhhhhf#
        ...##ffhhhhhHHf#
        .....##fffffff#.
        .......#######..
    """, palette)
    x, y, hat = HATS[name]
    stamp(image, x, max(0, y + dy), hat, palette)
    return image


def main():
    ASSETS.mkdir(exist_ok=True)
    for frame in (0, 1):
        for draw in (cow, sheep, shark, fish):
            draw(frame).save(ASSETS / f"{draw.__name__}{frame}.png")
        for name in SCOUTS:
            scout(name, frame).save(ASSETS / f"{name}{frame}.png")


if __name__ == "__main__":
    main()
