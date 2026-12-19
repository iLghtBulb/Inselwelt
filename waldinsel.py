"""Waldinsel in Metern. Die positive y-Achse zeigt nach Süden."""
import math
from functools import lru_cache
import random

EDGE = 850
DOCK = (-320, 0)
VOLCANO = (-36, -518)
GEYSER = (154, 298)
CLIFF = (261, -343)
VILLAGE = (-42, 85)
GLADE = (-112, 282)
TENTS = [(-109, 53), (22, 49), (-133, 145), (45, 148)]

# Küstenverlauf relativ zu einer langgestreckten Ellipse, ab der Ostküste.
_SHAPE = (
     88, 94, 103, 106, 107, 99, 90, 92, 103, 105, 101, 97,
     98, 106, 104, 95, 91, 96, 100, 99, 108, 112, 111, 104,
     99, 100, 106, 98, 96, 100, 105, 110, 113, 109, 102, 91,
)
_N = 720
_STEP = math.tau / _N


def _radius(i):
    x, y = math.cos(i*_STEP) / 335, math.sin(i*_STEP) / 688
    angle = math.atan2(y, x)
    index = angle * len(_SHAPE) / math.tau
    j = math.floor(index)
    t = index - j
    a, b, c, d = (_SHAPE[k % len(_SHAPE)] for k in range(j-1, j+3))
    scale = b + .5*t * (c-a + t * (2*a - 5*b + 4*c - d + t * (3*(b-c) + d-a)))
    return scale / (100 * math.hypot(x, y)) + 4*math.sin(23*angle) + 2*math.sin(37*angle)


_RADII_FINE = tuple(_radius(i) for i in range(_N))
_SHORE = tuple((r * math.cos(i*_STEP), r * math.sin(i*_STEP))
               for i, r in enumerate(_RADII_FINE))


def coast(angle, m=math):
    """Radius zum Schnittpunkt mit der geraden Kante zwischen zwei Küstenpunkten."""
    i = (angle % math.tau) / _STEP
    if m is math:
        j = int(i)
        radii = _RADII_FINE
    else:  # Für die Bildberechnung mit NumPy
        j = i.astype(int)
        radii = m.asarray(_RADII_FINE)
    a, b = radii[j % _N], radii[(j+1) % _N]
    t = (i - j) * _STEP
    return (a*b * math.sin(_STEP)) / (a * m.sin(t) + b * m.sin(_STEP-t))


def land(x, y):
    return math.hypot(x, y) <= coast(math.atan2(y, x)) + 1e-8


def mountainside(x,y,margin=0):
    """Der Gipfel ist schmaler als der breite Fuß nördlich des Lagers."""
    dx=x-VOLCANO[0]
    return (((dx/(300+margin))**2+((y+238)/(205+margin))**2 < 1)
            or ((dx/(244+margin))**2+((y+408)/(181+margin))**2 < 1))


def _clearing(x, y):
    """Die Kronen sollen die Zelte und die Hänge des Vulkans nicht verdecken."""
    return (math.dist((x, y), DOCK) < 60 or
            math.dist((x, y), GEYSER) < 84 or
            mountainside(x,y,21) or (abs(x-GLADE[0])<83 and abs(y-GLADE[1])<76) or
            ((x-VILLAGE[0])/202)**2 + ((y-VILLAGE[1]-25)/167)**2 < 1 or
            (x > 132 and -583 < y < -175) or
            any(math.dist((x, y), tent) < 94 for tent in TENTS))


@lru_cache(maxsize=1)
def trees():
    """Reproduzierbarer Mischwald außerhalb der Lichtungen."""
    rng = random.Random(13883)
    result = []
    ring = [(round(21*math.cos(i*math.pi/6)), round(21*math.sin(i*math.pi/6)))
            for i in range(12)]
    for _ in range(12000):
        x, y = rng.randrange(-EDGE, EDGE), rng.randrange(-EDGE, EDGE)
        if not land(x, y) or _clearing(x, y):
            continue
        if not all(land(x+u, y+v) for u, v in ring):
            continue
        if any((x-u)**2 + (y-v)**2 < 23**2 for u, v, _, _ in result):
            continue
        # Größere Tannenbestände im Norden und Laubwald an den Südspitzen.
        varieties = (0, 1, 2, 2, 2) if y < -90 else (0, 0, 1, 1, 2)
        result.append((x, y, f"tree{rng.choice(varieties)}", rng.uniform(.68, .99)))
        if len(result) == 225:
            break
    return tuple(sorted(result, key=lambda p: p[1]))


def _cross(a, b, c):
    return (b[0]-a[0]) * (c[1]-a[1]) - (b[1]-a[1]) * (c[0]-a[0])


def _arc(a, b):
    """Küstenpunkte zwischen den Strahlen vom Inselzentrum zu a und zu b."""
    first = math.atan2(a[1], a[0]) / _STEP
    last = math.atan2(b[1], b[0]) / _STEP
    if last < first:
        last += _N
    for i in range(math.floor(first+1e-9)+1, math.ceil(last-1e-9)):
        yield _SHORE[i % _N]


def _clear(a, b):
    # Innerhalb jedes Winkelsektors verläuft die Küste gerade. Deshalb genügt
    # es, die dazwischenliegenden Eckpunkte mit der Verbindungsgeraden zu vergleichen.
    return all(_cross(a, b, p) <= 1e-7 for p in _arc(a, b))


def route(start, end):
    """Trockener Fußweg inklusive Ziel. Start und Ziel dürfen beliebige Landpunkte sein."""
    start, end = tuple(start), tuple(end)
    if not land(*start) or not land(*end):
        return []
    turn = start[0]*end[1] - start[1]*end[0]
    if abs(turn) < 1e-8:  # Die Strecke verläuft radial oder durch die Inselmitte.
        return [end]
    a, b = (start, end) if turn > 0 else (end, start)
    if _clear(a, b):
        return [end]

    # Einwärts versetzte Uferpunkte bilden die innere Hülle der Buchten.
    # Nur Knicke zum Inselzentrum bleiben als mögliche Wegpunkte erhalten.
    path = [a]
    for point in [*((x*.94, y*.94) for x, y in _arc(a, b)), b]:
        while len(path) >= 2 and _cross(path[-2], path[-1], point) >= 0:
            path.pop()
        path.append(point)
    # Abkürzungen zulassen, solange kein Stück der Strecke ins Meer führt.
    simple = [a]
    for i in range(1, len(path)-1):
        if not _clear(simple[-1], path[i+1]):
            simple.append(path[i])
    simple.append(b)
    if turn < 0:
        simple.reverse()
    return simple[1:]
