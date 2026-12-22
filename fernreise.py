"""Von einem Hafen der Hauptinsel nach Fjordland und auf gleichem Kurs zurück."""
from dataclasses import dataclass
import math

from boote import Boat, sea_path
from bootsplatz import shipyard_free
from festland import KAP
from insel import coast
from regeln import DAY, TAGESBEDARF, BEWEGUNG
import sandinsel

# Versuchsfahrt der Ottar auf See (Vikingeskibsmuseet, Roskilde):
# 4,5 Knoten im Mittel. Die Welt rechnet Wege in Metern und Zeit in Sekunden.
KNOTEN = 4.5 * BEWEGUNG
SPEED = KNOTEN * 1852 / 3600
HAFEN = (KAP-6, 0)
ANKER = (KAP+36, 0)
REISETAGE = 100_000 / SPEED / DAY
DAUER_TEXT = f"{REISETAGE:.1f}".replace(".",",")
TAGE = math.ceil(REISETAGE) + 1
PROVIANT = TAGE * TAGESBEDARF
REICHWEITE = 300
HOLZ = 100
STOFF = 400


@dataclass
class Passage:
    route: tuple
    returning: bool = False
    food: float = 0
    water: int = 0


def _plaetze():
    # Westküste mit freier Ausfahrt. Der große Rumpf liegt weiter draußen.
    for i in (0,-1,1,-2,2,-3,3,-4,4):
        a=math.pi+.08*i
        edge=coast(a)
        yield tuple((round(r*math.cos(a)),round(r*math.sin(a))) for r in (edge-14,edge+28))


def _frei(w,platz):
    return shipyard_free(w,*platz) and bool(_route(platz[1]))


def site(w):
    """Freier Bauplatz an der Westküste mit sicherem Kurs zum Ostkap."""
    return next((platz for platz in _plaetze() if _frei(w,platz)),None)


def build(w,p,platz):
    """Beim Stapellauf den gemeinsam angelieferten Vorrat genau einmal verbauen."""
    yard=w.werft
    if (not p.needs.alive or p.cave or p.forest or p.aboard or not platz
            or yard.site!=platz or math.dist(p.pos,platz[0])>2
            or yard.holz<HOLZ or yard.stoff<STOFF
            or platz not in _plaetze() or not _frei(w,platz)):
        return None
    shore,anchor=platz
    boat=Boat(anchor,False,shore,p.name,home=anchor,facing_left=True,large=True)
    yard.holz-=HOLZ
    yard.stoff-=STOFF
    w.boats.append(boat)
    return boat


def remaining(p):
    """Noch zu fahrende Kilometer einschließlich der Kurswechsel vor der Insel."""
    if not p.boat or not p.boat.driver or p.boat.driver.task!="Fernfahrt":
        return 0.
    driver=p.boat.driver
    points=(driver.pos,driver.goal,*driver.waypoints)
    return sum(math.dist(a,b) for a,b in zip(points,points[1:]))/1000


def _route(anchor):
    # Vor dem südwestlichen Riff um die Felsen herum, danach freies Meer.
    paths=[]
    for buoy in ((-1430,0),(-1430,1160)):
        lane=sea_path(anchor,buoy)
        if lane:
            paths.append((anchor,*lane,ANKER))
    def length(path):
        return sum(math.dist(a,b) for a,b in zip(path,path[1:]))
    route=min(paths,key=length,default=())
    # Ein Tagesvorrat bleibt für einen Beginn kurz vor dem Tageswechsel.
    if length(route)/SPEED + len(route) > (TAGE-1)*DAY:
        return ()
    return route


def ration(p):
    """Nur die fehlende Tagesration aus den Vorräten an Bord verbrauchen."""
    trip=p.boat.voyage
    need=max(0,p.needs.required-p.needs.eaten)
    trip.food-=p.needs.eat(min(need,trip.food))
    if not p.needs.water and trip.water:
        p.needs.water=1
        trip.water-=1


def gather(w,p,dt):
    """Nach einem Besuch im Hafenort am Anleger auf die anderen warten."""
    import wildnis
    captain,boat=p.target
    if p.goal:
        wildnis.move(w,p,dt)
    if not p.needs.alive or p.goal:
        return
    if p.pos!=HAFEN:
        for q in boat.visitors:
            if q.task=="Zum Ostkap" or q is p:
                q.go("Am Ufer")
                q.manual=False
        w.log("Der Weg zum Anleger ist versperrt.")
        return
    crew=[q for q in boat.visitors if q.needs.alive]
    if all(q.pos==HAFEN or q.boat is boat for q in crew):
        start(w,captain if captain in crew else p)
    else:
        p.go("Wartet am Steg",task="Zum Ostkap",target=(captain,boat))


def start(w,p):
    """Auslaufbereites Boot oder Rückkehr von einem Besuch am Kap."""
    def fail(reason):
        w.log(reason)
        return False

    if not p.needs.alive or p.cave or p.forest or p.carrying or p.horse:
        return fail("Für die Überfahrt zu Fuß an den Hafen kommen.")
    b=p.boat
    if b and (b.pending or w.boarding(b)):
        return fail("Warte, bis alle an Bord sind.")
    if b and b.driver and (b.driver.task or b.driver.goal is not None):
        return fail("Das Boot ist noch unterwegs.")
    if not b and p.pos[0]<=KAP:
        b=next((boat for boat in w.boats if boat.voyage and p in boat.visitors
                and boat.shore==HAFEN and not boat.driver),None)
    if not b or not b.large:
        return fail("Für Fjordland brauchst du das große Schiff aus der Werft.")
    if b.voyage:
        if b.pos!=ANKER or p not in b.visitors or b.voyage.returning:
            return fail("Das Boot ist noch unterwegs.")
        crew=[p]+[q for q in b.visitors if q is not p and q.needs.alive]
        if len(crew)>b.capacity:
            return fail("Zu viele Reisende für dieses Schiff.")
        if any(math.dist(q.pos,HAFEN)>REICHWEITE or q.carrying or q.horse or
               (q.boat and q.boat is not b) for q in crew):
            return fail("Zur Rückfahrt müssen alle Reisenden zu Fuß bis auf 300 m an den Steg kommen.")
        if any(q.pos!=HAFEN and not q.aboard for q in crew):
            for q in crew:
                if not q.aboard:
                    q.manual=q not in w.werft.crew
                    q.go("Zur Rückfahrt",HAFEN,"Zum Ostkap",(p,b))
            w.log("Die Reisenden treffen sich zur Rückfahrt am Steg.")
            return True
        for q in crew:
            w.leave(q)
            q.boat=b
            q.pos=ANKER
        b.seat(crew)
        b.voyage.returning=True
        route=b.voyage.route[::-1]
        destination="zur Hauptinsel"
        needed=PROVIANT*len(crew)
        on_board=min(needed,b.cargo.food)
        if on_board<needed:
            w.log("Die Leute am Kap haben den Reiseproviant ergänzt.")
    else:
        if (b not in w.boats or p not in b.occupants or b.lake or not b.shore
                or sandinsel.land(*b.shore) or b.bank()!=b.shore or b.forest):
            return fail("Nur vom Meeresufer der Hauptinsel aus starten.")
        if any(other.voyage and any(q.needs.alive for q in other.visitors) for other in w.boats):
            return fail("Der Anleger am Kap ist belegt.")
        needed=PROVIANT*len(b.occupants)
        on_board=min(needed,b.cargo.food)
        ready=min(needed-on_board,w.werft.proviant)
        from_store=needed-on_board-ready
        if w.chest.food<from_store:
            return fail(f"Für die Überfahrt fehlen {from_store-w.chest.food:g} von {needed} Barren.")
        route=_route(b.pos)
        if not route:
            return fail("Von hier führt kein sicherer Kurs am Riff vorbei.")
        b.origin=b.shore,b.pos
        b.visitors=b.occupants
        b.voyage=Passage(route)
        if b is w.werft.schiff:
            w.werft.abfahrt=w.time
            w.werft.heimkehr=None
        w.werft.proviant-=ready
        w.chest.food-=from_store
        destination="nach Fjordland"
    # Die Tagesrationen erst nach allen Prüfungen aus dem freien Vorrat nehmen.
    b.cargo.food-=on_board
    b.voyage.food=needed
    b.voyage.water=TAGE*len(b.occupants)
    for q in b.occupants:
        q.manual=q not in w.werft.crew
        q.after_sailing=None
        ration(q)
        if q is not b.driver:
            q.go("Fährt mit "+b.driver.name,task="Mitfahrt")
    b.driver.go("Fährt "+destination,route[-1],"Fernfahrt",via=route[1:-1])
    km=f"{remaining(p):.1f}".replace(".",",")
    w.log(f"{b.driver.name} fährt {destination} · {km} km.")
    return True


def arrive(w,p):
    b=p.boat
    home=b.voyage.returning
    shore,anchor=b.origin if home else (HAFEN,ANKER)
    # Das Schiff bleibt beim Landgang am Ostkap für die Rückfahrt reserviert.
    b.cargo.food+=b.voyage.food
    b.voyage.food=0
    for q in reversed(b.occupants):
        w.disembark(q,shore)
        q.pos=shore
        q.manual=False
        q.go("Wieder auf der Insel" if home else "Am Kap von Fjordland")
        q.wait=10
    b.home=anchor
    if home:
        if b is w.werft.schiff:
            w.werft.heimkehr=w.time
            if w.werft.abfahrt is not None:
                w.werft.reisen.append((w.werft.abfahrt,w.time,tuple(q.name for q in b.visitors)))
        b.origin=None
        b.visitors=()
        b.voyage=None
    w.log("Zurück am Heimathafen." if home else "Fjordland erreicht. Zur Rückfahrt am Kap treffen.")
