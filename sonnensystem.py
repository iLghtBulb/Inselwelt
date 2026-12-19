"""Sonne und Planeten für den Blick von der Erde aus, offline berechnet.

Die J2000-Ekliptik hat +X zum Frühlingspunkt und +Z zum Nordpol der
Ekliptik. Beobachtungsort ist näherungsweise der Erde-Mond-Schwerpunkt.
Die Lichtlaufzeit ist berücksichtigt. Aberration, Nutation, Refraktion
und der Standort auf der Erdoberfläche bleiben unberücksichtigt.

Quellen
* https://ssd.jpl.nasa.gov/planets/approx_pos.html (JPL, Tabellen 1, 2a, 2b)
* https://ssd.jpl.nasa.gov/planets/phys_par.html (mittlere Radien, V(1,0))
* https://ssd.jpl.nasa.gov/astro_par.html (astronomische Einheit, Lichtzeit)
* https://nssdc.gsfc.nasa.gov/planetary/factsheet/sunfact.html (Sonne)
* https://arxiv.org/abs/1808.01973 (Mallama und Hilton, 2018, Phasenhelligkeit)
"""
from dataclasses import dataclass
from functools import lru_cache
import math


@dataclass(frozen=True, slots=True)
class Gestirn:
    name: str
    richtung: tuple[float, float, float]
    durchmesser: float  # Radiant, ohne Ringe
    distanz: float  # AE
    farbe: tuple[int, int, int]  # RGB für die Darstellung
    helligkeit: float  # visuelle Größenklasse


_AE_KM = 149_597_870.7
_LICHTTAGE = 499.004783836 / 86400
_START_JD = 2460755.0  # 20. März 2025, 12 Uhr UTC

# Jeweils mittlerer Radius in km und eine für das Spiel gewählte Farbe.
_KOERPER = {
    "Sonne": (695700, (255, 244, 197)),
    "Merkur": (2439.4, (208, 190, 172)),
    "Venus": (6051.8, (255, 241, 203)),
    "Mars": (3389.5, (249, 149, 100)),
    "Jupiter": (69911, (248, 213, 176)),
    "Saturn": (58232, (246, 220, 154)),
    "Uranus": (25362, (164, 232, 236)),
    "Neptun": (24622, (113, 162, 244)),
}

# Große Halbachse, Exzentrizität, Neigung, mittlere Länge, Perihel- und
# Knotenlänge in AE bzw. Grad. Die zweite Zeile ist die Änderung je Jahrhundert.
_NAH = {
    "Merkur": ((0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593),
                (0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081)),
    "Venus": ((0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255),
               (0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418)),
    "Erde": ((1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.00000000),
              (0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0.00000000)),
    "Mars": ((1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891),
              (0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343)),
    "Jupiter": ((5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909),
                 (-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106)),
    "Saturn": ((9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448),
                (-0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794)),
    "Uranus": ((19.18916464, 0.04725744, 0.77263783, 313.23810451, 170.95427630, 74.01692503),
                (-0.00196176, -0.00004397, -0.00242939, 428.48202785, 0.40805281, 0.04240589)),
    "Neptun": ((30.06992276, 0.00859048, 1.77004347, -55.12002969, 44.96476227, 131.78422574),
                (0.00026291, 0.00005105, 0.00035372, 218.45945325, -0.32241464, -0.00508664)),
}

_LANG = {
    "Merkur": ((0.38709843, 0.20563661, 7.00559432, 252.25166724, 77.45771895, 48.33961819),
                (0.00000000, 0.00002123, -0.00590158, 149472.67486623, 0.15940013, -0.12214182)),
    "Venus": ((0.72332102, 0.00676399, 3.39777545, 181.97970850, 131.76755713, 76.67261496),
               (-0.00000026, -0.00005107, 0.00043494, 58517.81560260, 0.05679648, -0.27274174)),
    "Erde": ((1.00000018, 0.01673163, -0.00054346, 100.46691572, 102.93005885, -5.11260389),
              (-0.00000003, -0.00003661, -0.01337178, 35999.37306329, 0.31795260, -0.24123856)),
    "Mars": ((1.52371243, 0.09336511, 1.85181869, -4.56813164, -23.91744784, 49.71320984),
              (0.00000097, 0.00009149, -0.00724757, 19140.29934243, 0.45223625, -0.26852431)),
    "Jupiter": ((5.20248019, 0.04853590, 1.29861416, 34.33479152, 14.27495244, 100.29282654),
                 (-0.00002864, 0.00018026, -0.00322699, 3034.90371757, 0.18199196, 0.13024619)),
    "Saturn": ((9.54149883, 0.05550825, 2.49424102, 50.07571329, 92.86136063, 113.63998702),
                (-0.00003065, -0.00032044, 0.00451969, 1222.11494724, 0.54179478, -0.25015002)),
    "Uranus": ((19.18797948, 0.04685740, 0.77298127, 314.20276625, 172.43404441, 73.96250215),
                (-0.00020455, -0.00001550, -0.00180155, 428.49512595, 0.09266985, 0.05739699)),
    "Neptun": ((30.06952752, 0.00895439, 1.77005520, 304.22289287, 46.68158724, 131.78635853),
                (0.00006447, 0.00000818, 0.00022400, 218.46515314, 0.01009938, -0.00606302)),
}

_ZUSATZ = {
    "Jupiter": (-0.00012452, 0.06064060, -0.35635438, 38.35125000),
    "Saturn": (0.00025899, -0.13434469, 0.87320147, 38.35125000),
    "Uranus": (0.00058331, -0.97731848, 0.17689245, 7.67025000),
    "Neptun": (-0.00041348, 0.68346318, -0.10162547, 7.67025000),
}


def _bahn(name, t, lang):
    basis, raten = (_LANG if lang else _NAH)[name]
    # Außerhalb des langen JPL-Zeitraums (3000 v. Chr. bis 3000 n. Chr.)
    # laufen die Planeten im Spiel mit der letzten gültigen Bahnform weiter.
    epoch = max(-50, min(10, t))
    a, e, i, laenge, perihel, knoten = (x + dx * epoch for x, dx in zip(basis, raten))
    m = laenge + raten[3] * (t - epoch) - perihel
    if lang and name in _ZUSATZ:
        b, c, s, f = _ZUSATZ[name]
        winkel = math.radians(f * epoch)
        m += b * epoch**2 + c * math.cos(winkel) + s * math.sin(winkel)

    # Keplers Gleichung in Radiant mit Newton lösen.
    m = math.radians(math.remainder(m, 360))
    E = m + e * math.sin(m)
    for _ in range(8):
        schritt = (m - E + e * math.sin(E)) / (1 - e * math.cos(E))
        E += schritt
        if abs(schritt) < 1e-12:
            break

    x = a * (math.cos(E) - e)
    y = a * math.sqrt(1 - e*e) * math.sin(E)
    omega = math.radians(perihel - knoten)
    i = math.radians(i)
    k = math.radians(knoten)
    u = x * math.cos(omega) - y * math.sin(omega)
    v = x * math.sin(omega) + y * math.cos(omega)
    w = v * math.cos(i)
    return u * math.cos(k) - w * math.sin(k), u * math.sin(k) + w * math.cos(k), v * math.sin(i)


def _position(name, t):
    # Die präzisere Kurzzeittabelle gilt von 1800 bis 2050. In den fünf
    # Randjahren gleitend wechseln, damit Sterne und Planeten nicht springen.
    anteil = min(t + 2, .5 - t) / .05
    if anteil >= 1:
        return _bahn(name, t, False)
    fern = _bahn(name, t, True)
    if anteil <= 0:
        return fern
    anteil = anteil**2 * (3 - 2*anteil)
    return tuple(x + anteil*(y-x) for x, y in zip(fern, _bahn(name, t, False)))


# Phasenkurven mit aufsteigenden Potenzen des Winkels in Grad. Vereinfachung
# bei Mars ohne jahreszeitliche und bei Saturn ohne Ringhelligkeit.
_PHASE = {
    "Merkur": (-.613, .06328, -.0016336, 3.3644e-5, -3.4265e-7, 1.6893e-9, -3.0334e-12),
    "Venus": (-4.384, -.001044, .0003687, -2.814e-6, 8.938e-9),
    "Mars": (-1.601, .02267, -.0001302),
    "Jupiter": (-9.395, -.00037, .000616),
    "Saturn": (-8.95, -.00037, .000616),
    "Uranus": (-7.19,),
    "Neptun": (-6.87,),
}


def _helligkeit(name, planet, richtung, distanz):
    radius = math.hypot(*planet)
    cosinus = sum(x*y for x, y in zip(planet, richtung)) / radius
    phase = math.degrees(math.acos(max(-1, min(1, cosinus))))
    werte = _PHASE[name]
    if name == "Venus" and phase > 163.7:
        werte = (236.05828, -2.81914, .00839034)
    mag = 0
    for wert in reversed(werte):
        mag = wert + mag * phase
    return mag + 5 * math.log10(radius * distanz)


@lru_cache(maxsize=32)
def himmel(tage: float) -> tuple[Gestirn, ...]:
    """Geozentrische Ansicht nach ganzen oder anteiligen Tagen ab 20.03.2025, 12 UTC."""
    if not math.isfinite(tage):
        raise ValueError("Die Spielzeit muss endlich sein.")
    # Bei der Genauigkeit dieser Bahnen genügt die Spielzeit als Ephemeridenzeit.
    t = (_START_JD - 2451545.0 + tage) / 36525
    erde = _position("Erde", t)
    objekte = []
    for name, (radius, farbe) in _KOERPER.items():
        if name == "Sonne":
            planet = (0., 0., 0.)
        else:
            ort = _position(name, t)
            laufzeit = math.dist(erde, ort) * _LICHTTAGE
            planet = _position(name, t - laufzeit / 36525)
        distanz = math.dist(planet, erde)
        richtung = tuple((x-y) / distanz for x, y in zip(planet, erde))
        durchmesser = 2 * math.asin(radius / (_AE_KM * distanz))
        if name == "Sonne":
            mag = -26.74 + 5 * math.log10(distanz)
        else:
            mag = _helligkeit(name, planet, richtung, distanz)
        objekte.append(Gestirn(name, richtung, durchmesser, distanz, farbe, mag))
    return tuple(objekte)
