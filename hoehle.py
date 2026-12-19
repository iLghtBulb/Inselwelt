"""Kammern und Wege der Kristallhöhle. Ein Rasterfeld ist ein Quadratmeter."""
from collections import deque
from functools import lru_cache
import math


EDGE = 180
ENTRY = (0, 137)
MINES = [
    (-135, -97), (-107, -84), (-84, -122), (-16, -132), (25, -115),
    (96, -109), (138, -95), (88, -67), (-136, -11), (-100, 14),
    (-29, 4), (13, -17), (119, 8), (143, 30), (-113, 90),
    (-96, 123), (-62, 115), (77, 95), (113, 120), (22, 125),
]

# Mittelpunkt und Halbachsen der Räume und der kleinen unterirdischen Seen.
KAMMERN = [
    (-108, -107, 46, 37), (-126, -95, 29, 27), (3, -120, 40, 30),
    (110, -88, 47, 42), (130, -95, 30, 25), (-113, -2, 41, 36),
    (-6, -2, 48, 42), (-27, 11, 33, 23), (128, 19, 34, 31),
    (-95, 104, 49, 39), (-117, 114, 28, 27), (0, 121, 34, 30),
    (100, 105, 40, 38), (121, 105, 28, 30),
]
BECKEN = [(-121, -116, 17, 11), (120, -73, 19, 12), (-80, 90, 15, 11)]

# Jeder Gang hat einen Radius und eine Folge von Punkten entlang seiner Mitte.
GAENGE = [
    (12, [(-108,-107), (-67,-110), (-53,-125), (-25,-127), (1,-122)]),
    (11, [(1,-122), (34,-111), (48,-98), (83,-97)]),
    (12, [(-118,-86), (-107,-60), (-119,-42), (-118,-12)]),
    (12, [(-10,-102), (-26,-84), (-42,-73), (-41,-49), (-17,-28)]),
    (11, [(11,-17), (38,-52), (61,-50), (86,-68)]),
    (12, [(134,-62), (141,-35), (122,-14), (128,19)]),
    (11, [(-117,-7), (-85,-16), (-67,-8), (-27,11)]),
    (13, [(21,15), (55,16), (74,1), (102,9)]),
    (13, [(-130,10), (-141,39), (-124,56), (-124,83)]),
    (12, [(-26,17), (-26,49), (-43,68), (-68,76)]),
    (13, [(-93,119), (-62,125), (-32,113), (3,119)]),
    (13, [(0,121), (9,83), (33,58), (19,26)]),
    (12, [(12,127), (41,131), (70,114), (106,103)]),
    (11, [(110,89), (96,67), (110,45), (129,28)]),
]


def _raster():
    """Gleiche Bodenumrisse für Grafik und Bewegung, mit unregelmäßigen Kanten."""
    n = 2 * EDGE
    maske = bytearray(n*n)

    def ellipse(x, y, a, b, wert):
        for j in range(-b, b):
            breite = round(a * math.sqrt(1 - ((j + .5) / b)**2))
            mitte = (y + j + EDGE) * n + x + EDGE
            maske[mitte-breite:mitte+breite] = bytes([wert]) * (2 * breite)

    for raum in KAMMERN:
        ellipse(*raum, 1)
    for radius, gang in GAENGE:
        for (x,y), (u,v) in zip(gang, gang[1:]):
            schritte = max(abs(u-x), abs(v-y))
            for i in range(0, schritte, 2):
                ellipse(round(x+(u-x)*i/schritte), round(y+(v-y)*i/schritte), radius, radius, 1)
    for see in BECKEN:
        ellipse(*see, 2)

    # Zwei sanfte Verschiebungen erhalten die Breite und den Zusammenhang der Gänge.
    def versatz(i):
        return round(2.2 * math.sin(i*.18) + 1.2 * math.sin(i*.37) + .72 * math.sin(i*.83))

    auslenkung = [versatz(i) for i in range(n)]
    boden = bytearray(n*n)
    for j in range(6, n-6):
        for i in range(6, n-6):
            x = i + auslenkung[j]
            y = j + auslenkung[n-1-x]
            boden[j*n+i] = maske[y*n+x]
    # Einzelne isolierte Pixel an scharfen Felsvorsprüngen auslassen.
    for i, wert in enumerate(boden):
        if wert == 1 and 1 not in (boden[i-1], boden[i+1], boden[i-n], boden[i+n]):
            boden[i] = 0
    return bytes(boden)


FELDER = _raster()  # 0 = Fels, 1 = Weg, 2 = Becken
_N = 2 * EDGE
_SCHRITTE = (1, -1, _N, -_N)


def _mit_abstand():
    # Normalerweise in der Gangmitte gehen. Am Ufer bleibt der Rand zugänglich.
    mitte = FELDER
    for _ in range(4):
        mitte = bytes(wert == 1 and mitte[i-1] == mitte[i+1] == mitte[i-_N] == mitte[i+_N] == 1
                      for i, wert in enumerate(mitte))
    return mitte


_MITTE = _mit_abstand()


def _feld(x, y):
    return (EDGE + math.floor(y)) * _N + EDGE + math.floor(x)


def walkable(x, y):
    return -EDGE <= x < EDGE and -EDGE <= y < EDGE and FELDER[_feld(x, y)] == 1


@lru_cache(maxsize=24)
def _wegweiser(ziel, raster):
    """Breitensuche rückwärts. Für jedes erreichbare Feld die Richtung zum Ziel."""
    richtung = bytearray(_N * _N)
    richtung[ziel] = 5
    offen = deque([ziel])
    while offen:
        i = offen.popleft()
        for code, delta in enumerate(_SCHRITTE, 1):
            j = i + delta
            if not richtung[j] and raster[j] == 1:
                richtung[j] = code
                offen.append(j)
    return richtung


def _gerade(a, b, raster):
    """Prüft alle durchschnittenen Quadrate, auch bei diagonalen Abkürzungen."""
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    i, j = math.floor(x), math.floor(y)
    u, v = math.floor(b[0]), math.floor(b[1])
    while i != u or j != v:
        tx = (i + (dx > 0) - x) / dx if i != u else math.inf
        ty = (j + (dy > 0) - y) / dy if j != v else math.inf
        if abs(tx - ty) < 1e-10:
            if raster[_feld(i+sx, j)] != 1 or raster[_feld(i, j+sy)] != 1:
                return False
        if tx <= ty:
            i += sx
        if ty <= tx:
            j += sy
        if raster[_feld(i, j)] != 1:
            return False
    return True


def route(start, end):
    """Begehbare Wegpunkte bis einschließlich Ziel, bei gesperrtem Weg eine leere Liste."""
    start, end = tuple(start), tuple(end)
    if not walkable(*start) or not walkable(*end):
        return []
    i, ziel = _feld(*start), _feld(*end)
    for raster in (_MITTE, FELDER):
        if raster[i] != 1 or raster[ziel] != 1:
            continue
        if _gerade(start, end, raster):
            return [end]
        richtung = _wegweiser(ziel, raster)
        if richtung[i]:
            break
    else:
        return []
    pfad = []
    while True:
        pfad.append((i % _N - EDGE + .5, i // _N - EDGE + .5))
        if i == ziel:
            break
        i -= _SCHRITTE[richtung[i] - 1]
    pfad.append(end)

    # Lange Sichtlinien ersetzen die kleinen rechtwinkligen Schritte im Raster.
    punkte = [start]
    for j in range(1, len(pfad)):
        if not _gerade(punkte[-1], pfad[j], raster):
            punkte.append(pfad[j-1])
    return punkte[1:] + [end]
