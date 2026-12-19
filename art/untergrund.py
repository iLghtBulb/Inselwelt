"""Drei deckungsgleiche, unbeleuchtete Minentexturen. Benötigt Pillow und NumPy."""
from pathlib import Path
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hoehle import EDGE, FELDER, ENTRY

S = EDGE * 4
Y, X = np.indices((S, S), dtype=np.float32)


def rauschen(dx, dy, rng):
    """Weich interpoliertes, an allen vier Kanten periodisches Rauschen."""
    werte = rng.uniform(-1, 1, (dy, dx)).astype(np.float32)
    bild = Image.fromarray(np.pad(werte, 2, mode="wrap"))
    return np.asarray(bild.resize((S, S), Image.Resampling.BICUBIC,
                                  box=(2, 2, 2+dx, 2+dy)))


def bruchlinien(x, y, nx, ny, rng):
    """Der Abstand zur zweitnächsten Felsplatte zeichnet die Klüfte nach."""
    x = x * nx / S
    y = y * ny / S
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    zentren = rng.uniform(.14, .86, (ny, nx, 2)).astype(np.float32)
    farben = rng.integers(-2, 3, size=(ny, nx), dtype=np.int16)
    nah = np.full((S, S), np.inf)
    zweite = nah.copy()
    ton = np.zeros_like(nah, dtype=np.int16)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            u, v = ix + dx, iy + dy
            ind = (v % ny, u % nx)
            a = abs(x - u - zentren[ind][:, :, 0])
            b = abs(y - v - zentren[ind][:, :, 1])
            d = np.maximum(a, b) + np.minimum(a, b) * .46
            ton = np.where(d < nah, farben[ind], ton)
            zweite = np.minimum(zweite, np.maximum(nah, d))
            nah = np.minimum(nah, d)
    return (zweite - nah) * S / (2 * nx), ton


def abstand(maske, grenze):
    """Abstand vom Rand einer Maske, bis zur angegebenen Pixelzahl."""
    ab = np.zeros(maske.shape, np.uint8)
    for i in range(grenze):
        ab += ~maske
        erweitert = maske | np.roll(maske, 1, 0) | np.roll(maske, -1, 0)
        quelle = maske if i % 3 == 2 else erweitert
        maske = erweitert | np.roll(quelle, 1, 1) | np.roll(quelle, -1, 1)
    return ab


def farbe(hexcode):
    return np.array(tuple(bytes.fromhex(hexcode)), np.float32)


def faerben(rgb, maske, ton, textur):
    rgb[maske] = farbe(ton) + textur[maske, None]


def png(rgb):
    return Image.fromarray(rgb.clip(0, 255).astype(np.uint8))


def texturen(rng, weich, grau, fein, grit):
    """Fels- und Bodenschicht laufen über den gesamten Kartenausschnitt durch."""
    a = X + 6*weich + 2.4*grau + 1.1*fein
    b = Y + 4*grau + 1.8*fein + .8*grit
    riss, platte = bruchlinien(a, b, 20, 32, rng)
    korn = np.round(weich * 2 + grau * 1.2 + fein * .7) * 2 + grit * 1.4
    fels = farbe("292b34") + (korn + platte * 2)[:, :, None]
    faerben(fels, riss < 2.4, "20212b", korn)
    faerben(fels, riss < .94, "171923", korn * .5)
    faerben(fels, (riss >= 2.4) & (riss < 4.1) &
            (np.roll(riss, 2, 0) < riss) & (fein > -.36), "353640", korn)
    faerben(fels, (riss > 8) & (grau + fein * .6 > .37), "30313a", korn)

    staub = np.round(weich*1.6 + grau*.9 + fein*.38) * 5 + fein * 2.8 + grit * 2.2
    erde = farbe("948983") + staub[:, :, None]
    # Vereinzelte feine Sprünge, verwitterte Flächen und lose Steinchen.
    spruenge = (riss < .82) & (grau + weich * .2 > .5)
    faerben(erde, np.roll(spruenge, 1, 0), "aca098", staub)
    faerben(erde, spruenge, "736866", staub)
    faerben(erde, (fein + .46*grit > 1.01), "847b78", staub)
    kies = rng.random((S, S)) > .993
    faerben(erde, np.roll(kies, 1, 0) | np.roll(kies, 1, 1), "675e5f", staub)
    faerben(erde, kies, "b8aca0", staub)
    return fels, erde, staub


def facetten(draw, x, y, w, h, palette, rng):
    """Mehrere Bruchflächen pro Felsblock, feine Kante an der Oberseite."""
    a,b,c,d,e = palette
    links = x - w//2
    rechts = x + w//2
    knie = x + rng.randint(-w//4, w//5)
    o = rng.randint(1, max(1,h//3))
    draw.polygon([(links,y-1), (links+2,y-h+o), (knie,y-h), (rechts-2,y-h+1),
                  (rechts,y-2),(rechts-1,y),(x,y+1),(links+2,y)], a)
    draw.polygon([(links+1,y-2), (links+2,y-h+o), (knie,y-h), (rechts-2,y-h+2),
                  (rechts-1,y-2), (x,y),(links+3,y-1)], b)
    draw.polygon([(links+1,y-2),(links+2,y-h+o),(knie,y-h),
                  (knie+1,y-h//2),(knie-3,y-1)], c)
    draw.polygon([(links+2,y-h+o),(knie,y-h),(rechts-2,y-h+1),
                  (knie+2,y-h//2),(links+4,y-h//2)], d)
    draw.line((links+2,y-h+o,knie,y-h),e)


def treppe(draw, x, y):
    """Verwitterte Holzstufen mit beschlagenen Pfosten am Höhlenausgang."""
    draw.polygon([(x-13,y+3),(x+13,y+3),(x+24,y+42),(x-24,y+42)], "#302732")
    for i in range(9):
        v = y + 4 + 4*i
        w = 12+i
        draw.rectangle((x-w,v,x+w,v+3),"#453140")
        draw.rectangle((x-w,v,x+w-1,v+2),"#a56945")
        draw.line((x-w,v,x+w,v),"#e2af77")
        draw.line((x-w+3+i,v+2,x+1+i,v+2),"#794435")
        for s in (-1, 1):
            draw.point((x+s*(w-4), v+1), "#4c3a40")
    for s in (-1,1):
        draw.line((x+12*s,y+4,x+20*s,y+39),"#31243a",5)
        draw.line((x+12*s,y+4,x+20*s,y+39),"#d5a26c",2)
        for i in (0,4,8):
            u, v = x+(12+i)*s, y+5+i*4
            draw.rectangle((u-3,v-10,u+3,v),"#302034")
            draw.rectangle((u-2,v-10,u+1,v-2),"#975737")
            draw.rectangle((u-2,v-10,u+2,v-8),"#e7bb83")
            draw.line((u-3,v-5,u+2,v-5),"#382936")
            draw.point((u-1,v-5),"#9e9a98")


def erstellen():
    rng = np.random.default_rng(4809)
    zufall = random.Random(4809)
    weich, grau, fein, grit, fels = (rauschen(dx, dy, rng) for dx, dy in
                                   [(23,23), (61,56), (175,151), (391,421), (84,23)])
    rgb, erde, staub = texturen(rng, weich, grau, fein, grit)
    dateien = ROOT / "assets"
    png(rgb).save(dateien / "solid.png", optimize=True)
    png(erde).save(dateien / "floor.png", optimize=True)

    felder = np.frombuffer(bytes(FELDER), np.uint8).reshape((EDGE*2, EDGE*2))
    karte = np.repeat(np.repeat(felder, 2, axis=0), 2, axis=1)
    boden, see = karte == 1, karte == 2
    raum = boden | see
    aussen = abstand(raum, 44)
    innen = abstand(~raum, 32)
    ufer = abstand(~see, 16)
    zum_see = abstand(see, 5)
    tiefe = np.zeros_like(aussen)
    for i in range(23,0,-1):
        tiefe[np.roll(raum,-i,axis=0) & ~raum] = i

    # Gestaffelte Schieferkanten und der sichtbare Steilhang an der Nordwand.
    struktur = 7*fels + fein*4 + grit*2
    kante = aussen + weich*5 + grau*4 + fein*1.6
    for bis,ton in [(24,"30303a"),(18,"3c3b46"),(11,"504c55"),(6,"756b6c")]:
        faerben(rgb, (kante < bis) & (aussen < 36), ton, struktur*.69)
    wand = tiefe > 0
    relief = tiefe + 2.8*fels + grau*1.6
    for hoch,ton in [(30,"5d5962"),(21,"80777a"),(19,"3e3a44"),(16,"504952"),
                     (11,"403b46"),(7,"312e3a"),(4,"211e2a")]:
        faerben(rgb, wand & (relief <= hoch), ton, struktur*1.55)

    rgb[raum] = erde[raum]
    for bis,ton in [(13,"837773"),(8,"6f6466"),(4,"504853")]:
        faerben(rgb, raum & (innen+grau*3+fein < bis), ton, staub*.75)
    faerben(rgb, boden & (innen==1),"322e3b",staub*.6)
    faerben(rgb, boden & (zum_see<5),"65666b",staub)
    faerben(rgb, boden & (zum_see<2),"aa9e89",staub)
    for bis,ton in [(1,"75b0ad"),(3,"508f98"),(6,"346f84"),(10,"2b5972"),(14,"254664")]:
        faerben(rgb, see & (ufer>=bis),ton,fein*4+grau*7)

    bild = png(rgb)
    draw = ImageDraw.Draw(bild)
    dunkel = ["#191a23","#242530","#2b2c37","#383844","#474751"]
    mittel = ["#20202b","#33313c","#413d49","#504e58","#6a666c"]
    heller = ["#292733","#413d48","#544e59","#6f6569","#918587"]
    for _ in range(7500):
        x,y = zufall.randrange(21,S-21),zufall.randrange(21,S-21)
        d = aussen[y,x]
        if 11 < d < 31 and not wand[y,x]:
            palette = dunkel if d>19 else mittel
            facetten(draw, x, y, zufall.randint(10,26), zufall.randint(6,16), palette, zufall)
        elif 2 < d < 10 and zufall.random()<.66:
            facetten(draw, x, y, zufall.randint(7,15), zufall.randint(4,10),
                     zufall.choice([mittel,heller]), zufall)
        elif see[y,x] and ufer[y,x]>=4 and zufall.random()<.44:
            draw.line((x-2,y,x+2,y),"#6ba4ad")

    for _ in range(4900):
        x,y = zufall.randrange(10,S-10), zufall.randrange(10,S-10)
        if 1 <= innen[y,x] < 8 and zum_see[y,x]==5:
            facetten(draw, x, y, zufall.randint(5,9), zufall.randint(3,5), heller, zufall)
    treppe(draw, *(int(2 * (EDGE + c)) for c in ENTRY))
    bild.save(dateien / "underground.png", optimize=True)


if __name__ == "__main__":
    erstellen()
