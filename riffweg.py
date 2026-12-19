"""Klippenriff an der Südwestküste. Alle Punkte sind globale Kartenmeter."""
import math
import random


BEACH = (-676, 680)
CENTER = (-938, 784)  # Bruchstelle im Kiel
ROUTE = (BEACH, (-742,692), (-786,653), (-853,679), (-846,765), (-883,815), CENTER)
BOAT_CLEARANCE = 7

# Felsfuß x/y, Breite, Höhe, Versatz der Spitze. Die Kette folgt dem Kap im
# Westen und schwenkt vor dem Südstrand wieder nach Osten.
ROCKS = (
    (-1170,370,19,21,4), (-1145,409,41,48,-5), (-1113,423,26,27,-4),
    (-1164,439,24,17,3), (-1129,456,33,29,6), (-1090,475,48,54,9),
    (-1064,480,19,21,2), (-1104,505,27,19,-3), (-1157,503,15,12,2),
    (-1055,530,43,37,-6), (-1006,544,55,51,-7), (-960,548,30,22,4),
    (-1082,564,26,29,1), (-1025,582,18,17,-4), (-932,593,52,54,6),
    (-886,587,29,34,2), (-837,570,21,20,3), (-899,616,28,21,-4),
    (-963,637,34,39,-6), (-1051,640,20,29,1), (-1018,664,52,53,-7),
    (-823,619,40,44,5), (-787,611,22,23,-2), (-754,648,19,14,2),
    (-884,645,27,29,-5), (-992,690,27,32,1), (-1040,712,24,20,-2),
    (-784,739,53,43,8), (-806,765,26,29,-5), (-888,739,35,50,5),
    (-1041,765,42,45,-8), (-1014,782,19,21,3), (-1078,806,19,16,1),
    (-759,817,37,48,4), (-780,846,50,34,-8), (-1013,854,43,41,8),
    (-971,868,33,24,4), (-936,896,46,53,-7), (-874,902,58,56,-8),
    (-838,888,23,24,2), (-900,935,22,19,3), (-730,912,43,53,8),
    (-760,935,21,25,-2), (-818,963,50,55,6), (-781,982,24,18,3),
    (-874,1006,30,30,-5), (-829,1029,26,18,-4), (-747,1044,59,68,7),
    (-777,1059,32,32,4), (-703,1033,28,23,-5), (-675,1071,47,45,-6),
    (-643,1063,28,18,-2), (-734,1102,20,17,2), (-612,1098,41,33,4),
    (-576,1074,24,17,-5), (-549,1104,30,35,2), (-503,1085,28,25,-2),
    (-461,1054,22,15,4), (-430,1051,12,12,2),
)


def silhouette(rock):
    """Umriss in lokalen Anteilen, identisch für Zeichnung und Kollision."""
    x,y,*_ = rock
    rng = random.Random(x*4096 + y)
    a,b,c = rng.uniform(.04,.18),rng.uniform(.53,.73),rng.uniform(.16,.33)
    return ((-.5,.04),(-.42,c),(-.37,c+.02),(-.26,b),(-a,.97),(a*.45,1),
            (.15,.95),(.31,.59),(.3,.4),(.45,.24),(.48,.04),(.25,-.06),(-.25,-.07))


def outline(rock):
    x,y,w,h,lean = rock
    return tuple((x+round(w*dx+lean*level),y-round(h*level))
                 for dx,level in silhouette(rock))


def _bounds(points):
    xs,ys = zip(*points)
    return min(xs),max(xs),min(ys),max(ys)


_OBSTACLES = tuple((_bounds(poly),poly) for poly in map(outline,ROCKS))


def contains(point):
    """Name und Hinweise im ganzen Riff anzeigen, auch in den Fahrrinnen."""
    x,y = point
    if not (-1240 < x < -355 and 290 < y < 1175):
        return False
    return math.dist(CENTER,point) <= 94 or any(
        (x-rx)**2+(y-ry+h/3)**2 < (59+w/2)**2 for rx,ry,w,h,_ in ROCKS)


def _distance_sq(p, a, b):
    dx,dy = b[0]-a[0], b[1]-a[1]
    px,py = p[0]-a[0], p[1]-a[1]
    t = max(0,min(1,(px*dx+py*dy)/(dx*dx+dy*dy or 1)))
    return (px-dx*t)**2 + (py-dy*t)**2


def _cross(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])


def _touches(a,b,polygon):
    # Das Boot überstreicht auch bei Zeitraffer die ganze Strecke. Die vier
    # Endpunktabstände erfassen auch parallele Fahrten knapp neben einer Kante.
    inside = False
    for c,d in zip(polygon,polygon[1:]+polygon[:1]):
        if (_cross(a,b,c)*_cross(a,b,d)<0 and _cross(c,d,a)*_cross(c,d,b)<0):
            return True
        if min(_distance_sq(a,c,d),_distance_sq(b,c,d),
               _distance_sq(c,a,b),_distance_sq(d,a,b)) <= BOAT_CLEARANCE**2:
            return True
        if (c[1]>a[1]) != (d[1]>a[1]):
            if a[0] < c[0] + (a[1]-c[1])*(d[0]-c[0])/(d[1]-c[1]):
                inside = not inside
    return inside


def collision(a,b):
    """Nur einzelne Felskonturen blockieren die Fahrt, auch rückwärts."""
    left,right = min(a[0],b[0])-BOAT_CLEARANCE,max(a[0],b[0])+BOAT_CLEARANCE
    top,bottom = min(a[1],b[1])-BOAT_CLEARANCE,max(a[1],b[1])+BOAT_CLEARANCE
    for (west,east,north,south),polygon in _OBSTACLES:
        if left <= east and right >= west and top <= south and bottom >= north:
            if _touches(a,b,polygon):
                return True
    return False
