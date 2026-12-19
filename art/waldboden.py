"""Erzeugt den unbebauten Untergrund der Waldinsel für alle vier Jahreszeiten."""
from pathlib import Path
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from waldinsel import EDGE, DOCK, VOLCANO, CLIFF, VILLAGE, coast

SIZE = EDGE * 2
PALETTES = {
    "spring": ("376f4d", "44894d", "4d9853", "5fa754", "77b65a"),
    "summer": ("386844", "447c42", "518f43", "609d41", "7ab343"),
    "autumn": ("71603b", "8a703a", "997e41", "af9248", "c6a652"),
    "winter": ("70959b", "89adb2", "a6c8c9", "c0dcd8", "d9ede6"),
}


def noise(rng, size):
    n = SIZE // size
    data = rng.uniform(-1, 1, (n, n)).astype(np.float32)
    return np.asarray(Image.fromarray(data).resize((SIZE, SIZE), Image.Resampling.BICUBIC))


def shore_distance(land):
    """Abstand zum nächsten Ufer. Auch schmale Buchten bekommen einen Saum."""
    coast_pixels = np.zeros_like(land)
    for axis in (0, 1):
        coast_pixels |= land != np.roll(land, 1, axis)
        coast_pixels |= land != np.roll(land, -1, axis)
    d = np.where(coast_pixels, .5, SIZE).astype(np.float32)
    # Zwei Durchgänge mit geraden und diagonalen Nachbarn.
    for a in (d, d[::-1], d.T, d.T[::-1]):
        for i in range(1, SIZE):
            row, prev = a[i], a[i-1]
            np.minimum(row, prev+1, out=row)
            np.minimum(row[1:], prev[:-1]+1.414, out=row[1:])
            np.minimum(row[:-1], prev[1:]+1.414, out=row[:-1])
    return np.where(land, -d, d)


def paint(layer, mask, hexcode, texture):
    color = np.array(tuple(bytes.fromhex(hexcode)), dtype=np.int16)
    layer[mask] = (color + texture[mask, None]).clip(0, 255)


def shade(values, palette):
    """Von dunklen Spalten zu hellen Graten, mit sichtbaren Farbstufen."""
    colors = np.array([tuple(bytes.fromhex(c)) for c in palette], np.int16)
    return colors[np.clip(values.astype(int), 0, len(colors)-1)]


def cliff(layer, shore, x, y, mid, small, tiny, texture, winter):
    """Die Schichten der Steilküste fallen im Nordosten bis zur Brandung ab."""
    height = np.maximum(0, 1 - ((y-CLIFF[1])/175)**2)
    reach = np.sqrt(height) * (72 + 9*mid + 6*small + 3*tiny)
    mask = (x > 0) & (reach > 0)
    distance = -shore + small*2 + tiny
    paint(layer, mask & (shore < 6) & (shore >= 0), "e7fff8", texture)
    paint(layer, mask & (shore < 0) & (distance < reach+7),
          "d9edf0" if winter else "9fb984", texture)
    paint(layer, mask & (shore < 0) & (distance < reach+3), "e3c386", texture)
    face = mask & (shore < 0) & (distance <= reach)
    stripe = distance[face] / reach[face]
    u, v = np.nonzero(face)
    columns = (np.sin(u*.146 + v*.042) + .55*np.cos(u*.35 + v*.07)
               + small[face]*.85 + tiny[face]*.6)
    bands = (stripe*3 + mid[face]*.13) % 1
    value = 2 + columns*1.03 + stripe*2 + 1.75*(bands > .81) - .9*(bands < .1)
    value -= 1.2*(stripe < .08)
    rock = shade(value, ["302f40", "444054", "595363", "756571",
                         "8f7775", "b39684", "cfb99a", "e1c99e"])
    layer[face] = (rock + texture[face, None]).clip(0, 255)
    return face


def mountain(mid, small, tiny, dust):
    """Erzeugt ein Höhenfeld und projiziert es schräg von oben auf die Karte."""
    reach = 374
    summit_x, summit_y = VOLCANO
    ox, oy = EDGE+summit_x, EDGE+summit_y+286
    region = np.s_[oy-reach:oy+reach, ox-reach:ox+reach]
    mid, small, tiny, dust = (n[region] for n in (mid, small, tiny, dust))
    y, x = np.indices(mid.shape, dtype=np.float32) - reach
    # Breiter Krater und ausladende Schneeflanken. Am Fuß stehen nur
    # knapp 570 m zwischen Strand und Steilküste zur Verfügung.
    cross = x*(.52+.39*(x/286)**2)
    radius = np.hypot(cross, y/.71)
    angle = np.arctan2(y/.71, cross)
    flanks = (np.sin(5*angle+.4) + .78*np.cos(9*angle) + .61*np.sin(14*angle)
              + .44*np.sin(24*angle + .009*radius) + .25*np.cos(42*angle))
    r = (radius + np.clip((radius-43)/110, 0, 1)*(flanks*11 + mid*6)
         + np.sin(angle*5)*2 + small*2.6 + tiny*1.25)
    # Der Krater ist eine geschlossene Mulde. Kurze, fast ebene Abschnitte
    # zwischen den steilen Flanken bilden die Terrassen des Schichtvulkans.
    levels = (0, 24, 34, 49, 55, 60, 67, 87, 108, 121, 125, 149, 161, 175,
              180, 191, 201, 214, 219, 236, 245)
    elevation = (139, 140, 146, 165, 168, 168, 159, 134, 106, 105, 94, 74,
                 64, 63, 53, 42, 30, 29, 18, 5, 0)
    z = np.interp(r, levels, elevation)
    z += (2.5*small + 1.4*tiny + 3*mid) * np.clip(z/15, 0, 1)
    # Aus der Neigung ergibt sich die Ausrichtung jeder einzelnen Felsfläche.
    # Höhere Flanken, aber eine flache, gut sichtbare Kratermulde.
    z += 118*np.clip((z-2)/156,0,1)
    dy, dx = np.gradient(z)
    sun = (.68*dx + .43*dy + .61) / np.sqrt(1 + dx*dx + dy*dy)
    brightness = 3.75 + 3.6*sun + .38*tiny + .18*dust
    snowline = 119 + 14*flanks + 8*mid + 6*small + 2*tiny
    # In jeder Spalte jeweils die vorderste sichtbare Fläche übernehmen.
    front = np.minimum.accumulate((y-z)[::-1], axis=0)[::-1]
    row = np.column_stack([np.searchsorted(col, y[:, 0], side="right")-1 for col in front.T])
    col = np.arange(len(row))
    index = (row.clip(0, len(row)-1), col)
    return region, tuple(a[index] for a in (r, brightness, snowline, tiny, small, mid))


def volcano(layer, geometry, palette, winter):
    region, (r, light, snowline, grit, chips, ridges) = geometry
    active = r < 244 + chips*3
    slope = layer[region]
    # Abwechselnd verwitterter Basalt und braune Tuffbänder.
    basalt = ["373447", "494258", "595267", "706273", "86757b",
              "998585", "b19887", "caaf92", "e1c69c"]
    tuff = ["3c3446", "503e51", "684c58", "805c5c", "996f62",
            "ac866c", "c39a71", "d5b086", "edd19d"]
    snow = ["567da7", "658fb7", "82a8ca", "95bcd8", "b3d6e8",
            "c7e4f2", "d8edf4", "e9f8f6", "fffef2"]
    variation = chips*1.2 + grit*.65
    material = shade(light, basalt)
    band = ((r + 3*chips) % 31 > 18) | (r > 204)
    material[band] = shade(light[band], tuff)
    # Schmale, bewachsene Absätze zwischen den Felswänden.
    shelves = ((r > 159) & (r < 175)) | ((r > 199) & (r < 214)) | (r > 226)
    moss = shelves & (ridges + variation + (r-183)*.013 > .31)
    material[moss] = shade(light[moss]*.62, palette)
    frost = (r >= 45 + variation*2) & (r < snowline + (85 if winter else 0))
    if winter:
        frost |= shelves & (light > 4)
    material[frost] = shade(light[frost] + .9, snow)
    # Die innere Kraterwand liegt im Schatten des Schneerands.
    crater = r < 46 + variation*2
    material[crater] = shade(light[crater]*.7 + (r[crater]-32)*.11,
                             ["26263a", "36354a", "49445b", "5a536a", "76687a",
                              "928390", "b0acb2", "d1dce4"])
    edge = ((r > 121) & (r < 124)) | ((r > 175) & (r < 178)) | ((r > 215) & (r < 218))
    material[edge & ~frost] -= 18
    material += (grit*4 + chips*3).astype(np.int16)[:, :, None]
    slope[active] = material[active].clip(0, 255)
    return active


def scree(pic, geometry):
    """Lose, kantige Basaltblöcke an den unteren Flanken."""
    rng = random.Random(9493)
    region, (r, light, *_) = geometry
    brush = ImageDraw.Draw(pic)
    for _ in range(1250):
        i, j = rng.randrange(r.shape[1]), rng.randrange(r.shape[0])
        if not (140 < r[j,i] < 242 and light[j,i] < 7):
            continue
        x, y = i+region[1].start, j+region[0].start
        w = rng.choice([1, 1, 2, 2, 3, 4, 6])
        h = max(1, round(w*.8))
        brush.polygon([(x-w,y), (x-w+1,y-h), (x,y-h-1),
                       (x+w-1,y-h), (x+w+1,y), (x+1,y+1)], "#493e50")
        brush.polygon([(x-w,y), (x-w+1,y-h), (x,y-h-1),
                       (x+w-1,y-h), (x+1,y)], "#816f75")
        brush.line((x-w+1, y-h, x, y-h-1), "#c4ab93")


def details(layer, shore, forest):
    """Treibende Schaumkronen, Sandkörner und Blätter auf dem Waldboden."""
    rng = random.Random(9628)
    pic = Image.fromarray(layer)
    brush = ImageDraw.Draw(pic)
    for _ in range(41200):
        i, j = rng.randrange(3, SIZE-9), rng.randrange(3, SIZE-3)
        if forest[j, i] > 4:
            c = tuple(map(int, layer[j, i]))
            dark = tuple(max(0, k-18) for k in c)
            bright = tuple(min(255, k+21) for k in c)
            brush.line((i, j, i+3, j), dark)
            brush.line((i+1, j-1, i+2, j-2), bright)
            if rng.random() < .34:
                brush.point((i-1, j-2), bright)
                brush.line((i+4, j-2, i+5, j-3), bright)
        elif shore[j, i] < -4 and forest[j, i] < -2:
            brush.line((i, j, i+2, j), "#e8ba6e")
            brush.point((i+3, j+1), "#fff2bc")
        elif 3 < shore[j, i] < 95 and rng.random() < .38:
            color = "#c8f2d9" if shore[j, i] < 36 else "#7bdfdc"
            brush.line((i, j, i+rng.randrange(2, 8), j), color)
    return pic


def build():
    rng = np.random.default_rng(8145)
    axis = np.arange(-EDGE, EDGE, dtype=np.float32)
    x, y = axis[None, :], axis[:, None]
    shore = shore_distance(np.hypot(x, y) <= coast(np.arctan2(y, x), np))
    big, mid, small, tiny, dust = (noise(rng, s) for s in (91, 32, 13, 5, 2))
    texture = (big*3 + mid*3 + small*2 + tiny*2 + dust*2.7).astype(np.int16)
    shallows = shore + big*19 + mid*8 + small*4 + tiny*2
    waves = shore + mid*2.5 + small*1.6 + tiny*.75
    # Ein breiterer Strand markiert die Landestelle. Der restliche Wald reicht
    # fast bis ans Meer, auch an den Spitzen der Landzungen.
    landing = np.maximum(0, 1 - np.hypot(x-DOCK[0], y-DOCK[1]) / 75)
    forest = -shore - 12 - landing*24 + mid*3.1 + small*2 + tiny*1.5
    base = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
    for limit, color in [(SIZE, "136986"), (132, "157c92"), (94, "1b8fa1"),
                         (68, "1da7ad"), (44, "35c6bc"), (23, "64dcc6")]:
        paint(base, shallows < limit, color, texture)
    paint(base, (waves > 19) & (waves < 22) & (mid > -.14), "9fe8d3", texture)
    paint(base, waves < 8, "98eacf", texture)
    paint(base, waves < 4, "ddffda", texture)
    for limit, color in [(0, "d49c59"), (-2, "f3cd79"), (-6, "ffe09a")]:
        paint(base, shore < limit, color, texture)
    alpha = np.clip((154 - shallows) * 3.4, 0, 255)
    alpha *= np.clip((EDGE - 2 - np.hypot(x, y)) / 42, 0, 1)
    pattern = big*.52 + mid*.46 + small*.27 + tiny*.1
    village = (np.hypot((x-VILLAGE[0])/185, (y-VILLAGE[1])/132)
               + mid*.09 + small*.04)
    geometry = mountain(mid, small, tiny, dust)
    for season, palette in PALETTES.items():
        layer = base.copy()
        paint(layer, forest >= 0, palette[0], texture)
        for limit, color in zip((-2, -.28, .04, .42), palette[1:]):
            paint(layer, (forest > 3) & (pattern > limit), color, texture)
        paint(layer, village < 1, palette[3], texture)
        paint(layer, (village < .89) & (pattern > -.31), palette[4], texture)
        winter = season == "winter"
        cliff_pixels = cliff(layer, shore, x, y, mid, small, tiny, texture, winter)
        mountain_pixels = volcano(layer, geometry, palette, winter)
        grass = forest.copy()
        grass[cliff_pixels] = 0
        grass[geometry[0]][mountain_pixels] = 0
        pic = details(layer, shore, grass)
        scree(pic, geometry)
        pic.putalpha(Image.fromarray(alpha.astype(np.uint8)))
        pic = pic.quantize(colors=224, method=Image.Quantize.FASTOCTREE,
                           dither=Image.Dither.NONE)
        pic.save(ROOT / "assets" / f"forest_{season}.png")


if __name__ == "__main__":
    build()
