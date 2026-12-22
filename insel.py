"""Karte in Metern. Nullpunkt in der Inselmitte, Norden liegt oben."""
import math
import random
from functools import lru_cache

import sandinsel
import festland
from regeln import RADIUS


SOURCE = (112, -344)
CAMP = (-8, 0)
CHEST = (-88, 52)
FIRE = (72, 43)
CAVE = (-258, -490)
HILL = (-32, -540)
MEADOWS = [(-510, 100, 312, 223), (-28, 538, 325, 210)]
LAKES = [(-464, -230, 219, 145, -0.29), (510, 241, 184, 232, 0.43)]
SHARK_LINE = RADIUS + 30
MAP_EDGE = 1250
BRIDGE_Y = -58
FORD_HALF_WIDTH = 24
TRAILS = []


# Alle zehn Grad ein Eckpunkt. Zwischen ihnen schneiden Buchten ins Land ein.
_RADII = (1000, 1018, 898, 880, 1038, 1083, 963, 850, 917, 985, 910, 923,
          1060, 1036, 907, 914, 1050, 1018, 1032, 981, 825, 929, 1061, 1040,
          926, 881, 984, 1090, 1042, 904, 1028, 1051, 900, 899, 990, 1018)


def _radius(i, t):
    a, b, c, d = (_RADII[j % len(_RADII)] for j in range(i - 1, i + 3))
    radius = b + .5 * t * (c - a + t * (2*a - 5*b + 4*c - d + t * (3*(b-c) + d-a)))
    angle = math.tau * (i + t) / len(_RADII)
    ripple = 14 * math.sin(21 * angle) + 10 * math.sin(33 * angle) + 4 * math.sin(57 * angle)
    return RADIUS * (1 + (radius + ripple - 1000) * min(1, (1 - math.cos(angle)) * 30) / 1000)


_STEPS = 20
_COAST = tuple(_radius(i, j / _STEPS) for i in range(len(_RADII)) for j in range(_STEPS))
_ANGLES = tuple(i * math.tau / len(_COAST) for i in range(len(_COAST) + 1))


def coast(angle, m=math):
    """Radius der Insel in Metern. Null zeigt nach Osten, positive Winkel nach Süden."""
    if m is not math:
        return m.interp(angle % math.tau, _ANGLES, _COAST + _COAST[:1]).astype(m.float32)
    index = (angle % math.tau) * len(_COAST) / math.tau
    i = int(index)
    t = index - i
    return _COAST[i % len(_COAST)] * (1-t) + _COAST[(i+1) % len(_COAST)] * t


def _coast_sections():
    """Jeweils kurze Küstenstücke mit ihrem umschließenden Rechteck vorberechnen."""
    points = [(r * math.cos(a), r * math.sin(a)) for a, r in zip(_ANGLES, _COAST)]
    points.append(points[0])
    for i in range(0, len(_COAST), _STEPS):
        part = points[i:i+_STEPS+1]
        xs, ys = zip(*part)
        segments = []
        for (x, y), (x2, y2) in zip(part, part[1:]):
            u, v = x2 - x, y2 - y
            segments.append((x, y, u, v, u*u + v*v))
        yield min(xs), max(xs), min(ys), max(ys), segments


_SECTIONS = tuple(_coast_sections())


def offshore(x, y):
    """Kürzester Abstand zur Küste, auch in Buchten. Im Inselinneren negativ."""
    if x<-55_000 and abs(y)<5_000_000 and x>-8_000_000:
        return -festland.modell(x,y)[1]*1000*festland.FAKTOR
    radial = math.hypot(x, y) - coast(math.atan2(y, x))
    if abs(radial) < 1e-8:
        return 0.0
    best = radial**2
    for left, right, top, bottom, segments in _SECTIONS:
        dx = left - x if x < left else x - right if x > right else 0
        dy = top - y if y < top else y - bottom if y > bottom else 0
        if dx*dx + dy*dy >= best:
            continue
        for px, py, u, v, length2 in segments:
            dx, dy = x - px, y - py
            t = (dx*u + dy*v) / length2
            if t > 0:
                t = min(1, t)
                dx -= t * u
                dy -= t * v
            best = min(best, dx*dx + dy*dy)
    result=math.copysign(math.sqrt(best),radial)
    if result>0 and math.dist((x,y),sandinsel.CENTER)<result+145:
        return min(result,sandinsel.distance(x,y))
    return result


@lru_cache(maxsize=2048)
def shark_radius(angle):
    """Radius der Haigrenze für die Karte, auch an schrägen Küstenabschnitten."""
    dx, dy = math.cos(angle), math.sin(angle)
    inner, outer = coast(angle) + 30, MAP_EDGE
    if offshore(inner * dx, inner * dy) >= 30:
        return inner
    for _ in range(16):
        middle = (inner + outer) * .5
        if offshore(middle * dx, middle * dy) < 30:
            inner = middle
        else:
            outer = middle
    return outer


def sand_width(angle, m=math):
    shape = m.sin((angle - .13) / 1.02 * math.pi)
    if m is math:
        return 16 + 119 * shape ** .45 if .13 < angle < 1.15 else 12
    return m.where((angle > .13) & (angle < 1.15), 16 + 119 * m.maximum(0, shape) ** .45, 12)


def coast_point(angle, inset=0):
    radius = coast(angle) - inset
    return radius * math.cos(angle), radius * math.sin(angle)


FISHING = coast_point(math.radians(36), 7)


def brook(y, m=math):
    """Die Bildberechnung kann die gleichen Funktionen für ganze Arrays aufrufen."""
    d = y - SOURCE[1]
    return SOURCE[0] + 85 * m.sin(d / 132) + 32 * m.sin(d / 60) + 0.112 * d


def river_width(y, m=math):
    return 17 + 3 * m.cos(y / 53) + 5 * m.sin(y / 110) ** 2


def lake_level(x, y, lake, m=math):
    cx, cy, width, height, angle = lake
    c, s = math.cos(angle), math.sin(angle)
    a = ((x - cx) * c + (y - cy) * s) / width
    b = ((y - cy) * c - (x - cx) * s) / height
    return (a * a + b * b) ** 0.5 - 1 + 0.09 * m.sin(a * 5 + b) * m.cos(b * 4) + 0.055 * m.sin(7 * b)


def terrain(x, y):
    if x<=festland.KAP and festland.moeglich(x,y):
        return festland.NAMEN[festland.biome(x,y)]
    if sandinsel.land(x,y):
        return "Sandinsel"
    if math.hypot(x, y) > coast(math.atan2(y, x)):
        return "Meer"
    if math.hypot(x - SOURCE[0], y - SOURCE[1]) <= 36:
        return "Quelle"
    if y >= SOURCE[1] and abs(x - brook(y)) <= river_width(y):
        if any(abs(y - fy) <= FORD_HALF_WIDTH for _, fy in FORDS):
            return "Furt"
        return "Bach"
    for lake in LAKES:
        if abs(x - lake[0]) <= 300 and abs(y - lake[1]) <= 300 and lake_level(x, y, lake) <= 0:
            return "See"
    if beach(x, y):
        return "Strand"
    for cx, cy, w, h in MEADOWS:
        if ((x - cx) / w) ** 2 + ((y - cy) / h) ** 2 < 1:
            return "Wiese"
    if math.dist((x, y), CAVE) < 62:
        return "Höhle"
    if math.dist((x, y), HILL) < 196:
        return "Hügel"
    if in_forest(x, y):
        return "Wald"
    return "Grasland"


def beach(x, y):
    if sandinsel.land(x,y):
        return True
    if -728 < x < -644 and ((x+686)/42)**2+((y-680)/58)**2<1:
        return math.hypot(x,y) <= coast(math.atan2(y,x))
    angle = math.atan2(y, x)
    return .13 < angle < 1.15 and 0 <= coast(angle) - math.hypot(x, y) < sand_width(angle)


def in_forest(x, y):
    return ((x - 470) / 345) ** 2 + ((y + 400) / 382) ** 2 < 1


def water(x, y):
    return terrain(x, y) in ("Quelle", "Bach", "See", "Meer")


FORDS = [(brook(y), y) for y in (BRIDGE_Y, 385)]
BRIDGE = FORDS[0]  # Frühere Koordinate des Übergangs


def drinkable(x, y):
    """Die Figuren können vom trockenen Ufer aus Wasser schöpfen."""
    if math.dist((x, y), SOURCE) <= 44:
        return True
    return (y >= SOURCE[1] and abs(x - brook(y)) <= river_width(y) + 8
            and terrain(x, y) not in ("Meer", "See"))


def water_spots():
    points = [(SOURCE[0] + 41 * math.cos(i * math.pi/4), SOURCE[1] + 41 * math.sin(i * math.pi/4))
              for i in range(8)]
    points.extend((brook(y) + side * (river_width(y) + 5), y)
                  for y in range(-300, 915, 30) for side in (-1, 1))
    return [pos for pos in points if not water(*pos) and terrain(*pos) != "Furt"
            and offshore(*pos) < -30 and drinkable(*pos)]


DRINKING = water_spots()


def decorations():
    """Stabile Positionen der Pflanzen und Steine bei jedem Jahreszeitenwechsel."""
    rng = random.Random(5704)
    # Auch abseits des Waldes liegen Baumaterialien nahe den drei Startorten.
    result = [(-285, 40, "tree0", .96), (-260, 151, "rock", 1.05),
              (38, -230, "tree2", .95), (160, -207, "rock", .97),
              (7, 276, "rock", 1.04), (-49, 288, "tree1", 1.02),
              (-27, -4, "tree0", .88), (8, 73, "rock", .99)]
    reserve = [(-70, 65), (-140, 95), (-80, 165), (-218, 75), (98, -186), (32, 223)]
    landmarks = [CAVE, SOURCE, HILL, FISHING, *FORDS]

    def clear(x, y, pad):
        return (all(math.dist((x, y), pt) > pad for pt in landmarks)
                and all(math.dist((x, y), pt) > 74 for pt in reserve)
                and all(math.dist((x, y), obj[:2]) > 50 for obj in result[:8]))

    for _ in range(2050):
        x, y = rng.randrange(-1100, 1100), rng.randrange(-1100, 1100)
        if math.hypot(x, y) > coast(math.atan2(y, x)) - 30:
            continue
        location = terrain(x, y)
        if location == "Wald" and clear(x, y, 100):
            result.append((x, y, "tree" + str(rng.choice([0, 0, 1, 2, 2])), rng.uniform(.86, 1.26)))
        elif location in ("Wiese", "Grasland", "Hügel") and clear(x, y, 123):
            if location == "Grasland" and rng.random() < 0.078 and abs(x - brook(y)) > 76:
                result.append((x, y, "tree" + str(rng.randrange(3)), rng.uniform(.7, 1.06)))
            elif rng.random() < 0.16:
                result.append((x, y, rng.choice(["bush", "rock"]), rng.uniform(.55, 1.06)))
        elif location == "Strand" and rng.random() < .18:
            result.append((x, y, "rock", rng.uniform(.47, .84)))
    for lake in LAKES:
        for _ in range(24):
            angle = rng.random() * math.tau
            x, y = lake[:2]
            while lake_level(x, y, lake) < 0.015:
                x += 3 * math.cos(angle)
                y += 3 * math.sin(angle)
            if clear(x, y, 65) and not water(x, y):
                result.append((x, y, rng.choice(["reeds", "reeds", "rock"]), rng.uniform(.5, 1.05)))
    return sorted(result, key=lambda a: a[1])
