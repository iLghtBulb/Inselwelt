"""Kamera mit erdfestem Längen- und Breitengrad und einem mitlaufenden Himmel."""
from functools import lru_cache
import math

from regeln import DAY, phase
from sonnensystem import himmel


# Umrechnung von der Ekliptik ins Äquatorsystem, J2000.
# https://ssd.jpl.nasa.gov/planets/approx_pos.html
AXIS = math.radians(23.43928)
HOURS = {"Sonnenaufgang": (5, 7), "Tag": (7, 18), "Abend": (18, 20), "Nacht": (20, 29)}


def equatorial(obj):
    x, y, z = obj.richtung
    c, s = math.cos(AXIS), math.sin(AXIS)
    return x, c*y - s*z, s*y + c*z


def sky_time(seconds):
    """Erster Spieltag ist der 20. März 2026. Der Inselmittag bestimmt die Erdrotation."""
    name, part = phase(seconds)
    start, end = HOURS[name]
    hour = start + (end - start)*part
    return 365 + seconds//DAY + (hour - 12)/24


@lru_cache(maxsize=24)
def ephemeris(days):
    objects = himmel(days)
    x, y, _ = equatorial(objects[0])
    meridian = math.atan2(y, x) + math.remainder(days, 1)*math.tau
    return objects, meridian


def local(direction, lon, lat):
    """Weltvektor in Kamerakoordinaten, rechts, oben, zum Betrachter."""
    x, y, z = direction
    horizontal = x*math.cos(lon) + y*math.sin(lon)
    return (y*math.cos(lon) - x*math.sin(lon),
            z*math.cos(lat) - horizontal*math.sin(lat),
            z*math.sin(lat) + horizontal*math.cos(lat))


def focal(size):
    # Weitwinkel. Jeder Bogen am Himmel belegt entlang des Radius gleich viele Pixel.
    return max(.218*size[0], math.hypot(*size)/math.tau)


def project(direction, size):
    x, y, z = direction
    radial = math.hypot(x, y)
    if radial < 1e-10:
        return None  # Genau hinter der Erde oder hinter der Kamera.
    scale = focal(size)*math.atan2(radial, -z)/radial
    return round(size[0]//2 + x*scale), round(size[1]//2 - y*scale)


def wrap(value):
    return math.remainder(value, math.tau)


def grab_angles(start, end, center, radius, lon, lat):
    """Den gegriffenen Oberflächenpunkt unter dem Mauszeiger halten, Norden bleibt oben."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    x0, y0 = (start[0]-center[0])/radius, (center[1]-start[1])/radius
    x1, y1 = x0+dx/radius, y0-dy/radius
    # Am Rand und im freien Himmel kann man die Kugel auch weit über eine
    # Halbkugel ziehen. Dort mit einer gleichmäßigen Drehbewegung fortfahren.
    linear = (-dx / (radius*max(.45, math.cos(lat))), dy/radius)
    span = max(math.hypot(x0, y0), math.hypot(x1, y1))
    a, b = linear
    if span < 1:
        z0 = math.sqrt(max(0., 1-x0*x0-y0*y0))
        z1 = math.sqrt(max(0., 1-x1*x1-y1*y1))
        north = y0*math.cos(lat) + z0*math.sin(lat)
        plane = z0*math.cos(lat) - y0*math.sin(lat)
        # Rückprojektion an beiden Cursorpositionen mit gleicher geografischer Breite.
        ratio = north / math.sqrt(1-x1*x1)
        if abs(ratio)<1 and abs(plane)>.05:
            angle = math.asin(ratio)
            if plane<0:
                angle = math.pi - angle
            tilt = wrap(angle - math.atan2(y1,z1))
            turn = math.atan2(x0, plane) - math.atan2(x1, z1*math.cos(tilt)-y1*math.sin(tilt))
            blend = min(1., (1-span)*9, (1-abs(ratio))*16, (abs(plane)-.05)*7)
            a += blend*wrap(turn-a)
            b += blend*wrap(tilt-lat-b)
    return wrap(lon+a), max(-math.pi/2, min(math.pi/2, lat+b))


class Globe:
    def __init__(self):
        self.lon = self.lat = 0.
        self.target = self.flight = self.grab = None
        self.menu = False
        self.visible = []
        self.labels = []
        self.quality_delay = 0.

    def aim(self, name=None):
        self.menu = False
        self.grab = None
        self.target = name
        self.flight = (self.lon, self.lat, 0.) if name or self.lon or self.lat else None

    def advance(self, dt, days):
        self.quality_delay = max(0., self.quality_delay - dt)
        if not self.flight and not self.target:
            return
        dest = 0.
        if self.target:
            objects, meridian = ephemeris(days)
            body = next(obj for obj in objects if obj.name == self.target)
            x, y, _ = equatorial(body)
            # Rechts neben der Erdkugel bleibt Platz für den Himmelskörper und seinen Namen.
            dest = wrap(math.atan2(y, x) - meridian - 1.45)
        if self.flight:
            lon, lat, t = self.flight
            t = min(1., t + dt/.65)
            amount = t*t*(3 - 2*t)
            self.lon = wrap(lon + amount*wrap(dest - lon))
            self.lat = lat*(1 - amount)
            self.flight = (lon, lat, t) if t < 1. else None
        else:
            self.lon, self.lat = dest, 0.

    def press(self, point):
        self.grab = (point, self.lon, self.lat, False)

    def shift(self,dx,dy,radius,flat):
        if flat:
            self.lon=wrap(self.lon+dx/radius)
            self.lat=wrap(self.lat-dy/radius)
        else:
            self.lon,self.lat=grab_angles((0,0),(-dx,-dy),(0,0),radius,self.lon,self.lat)

    def motion(self, point, center, radius, flat=False):
        if not self.grab:
            return
        start, lon, lat, moved = self.grab
        dx, dy = point[0] - start[0], point[1] - start[1]
        if not moved and math.hypot(dx, dy) < 4:
            return
        self.grab = start, lon, lat, True
        self.flight = self.target = None
        self.quality_delay = .14
        if flat:
            self.lon,self.lat=lon,lat
            self.shift(-dx,-dy,radius,True)
        else:
            self.lon, self.lat = grab_angles(start, point, center, radius, lon, lat)

    def release(self, point):
        grab, self.grab = self.grab, None
        return bool(grab and not grab[3] and math.dist(grab[0], point) < 4)
