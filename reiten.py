"""Reiter, Sättel und Pferde teilen sich auf der Hauptinsel eine Position."""
import math

import wege
from insel import water
from regeln import DAY, LAND_SPEED, RIDE_SPEED
from tierwege import dry
from werkstatt import RECIPES
from ausruestung import held
from inventar16 import inventory, limit


FOAL_INTERVAL=3*DAY
HORSE_LIMIT=6
ON_FOOT={"Höhle","Schutz","Kohle holen","Stein holen","Expedition","Wohnen",
         "Hochklettern","Zur Küste","Einsteigen","Tragen","Zum Friedhof",
         "Friedhof","Begraben","Suchen","Ausruhen"}


def available(world,p,horse):
    return (horse.species=="Pferd" and horse.alive and not horse.young and not horse.rider
            and not (horse.pen or horse.gathering or horse.pen_trip or horse.escape)
            and not any(q is not p and q.needs.alive and
                        (q.target is horse or q.ride_pickup is horse) for q in world.people))


def nearest_mount(world,p,selected=None,auto=False):
    can_saddle=held(p,"Sattel") and (not auto or sum(
        available(world,p,a) and not a.saddled for a in world.animals)>2)
    candidates=(a for a in world.animals if (selected is None or a is selected)
                and available(world,p,a) and (a.saddled or can_saddle))
    return min(candidates,key=lambda a:math.dist(a.position(world.time),p.pos),default=None)


def ride_command(world,p,action,selected,auto,fail):
    if action=="Absteigen":
        if not p.horse:
            return fail("Du sitzt auf keinem Pferd.")
        dismount(world,p)
        p.go("Abgestiegen")
    else:
        if p.horse:
            return fail("Du sitzt schon auf einem Pferd.")
        if p.aboard or p.forest or p.cave or p.on_rock or p.carrying:
            return fail("Zum Reiten mit freien Händen auf die Hauptinsel gehen.")
        if selected is not None and getattr(selected,"species",None)!="Pferd":
            return fail("Das ist kein Pferd.")
        horse=nearest_mount(world,p,selected,auto)
        if not horse:
            if selected and selected.young:
                return fail("Das Fohlen muss erst auswachsen.")
            if not held(p,"Sattel") and (not selected or not selected.saddled):
                return fail("Für ein ungesatteltes Pferd brauchst du einen Sattel aus 3 Leder.")
            return fail("Kein erwachsenes Pferd frei.")
        world.leave(p)
        world.go_land(p,"Zum Pferd",horse.position(world.time),"Aufsteigen",horse)
    p.manual=not auto
    return True


def mount(world,p,horse):
    # Erst beim Eintreffen satteln. Ein abgebrochener Weg kostet nichts.
    if (not available(world,p,horse) or water(*p.pos)
            or math.dist(horse.position(world.time),p.pos)>5):
        return
    if not horse.saddled:
        if not held(p,"Sattel"):
            return
        p.bag["Sattel"]-=1
        horse.saddled=True
    horse.trail=None
    horse.rider,p.horse=p,horse
    p.job="Im Sattel"
    if not p.mind.knows("Reiten"):
        world.learn(p,"Reiten")


def dismount(world,p,ort=None):
    """Das gesattelte Pferd wartet dort, wo die Figur absteigt."""
    horse=p.horse
    horse.home=wege.near_free(world,ort or p.pos) or p.pos
    horse.rider=p.horse=None
    if p.job=="Im Sattel":
        p.job="Zu Fuß"


def hit_mount(world,p):
    horse=p.horse
    horse.hp=max(0,horse.hp-1)
    if horse.hp:
        world.log(f"Das Pferd von {p.name} verliert ein Herz.")
    else:
        dismount(world,p)
        horse.alive=False
        horse.saddled=False
        p.bag["Sattel"]+=1
        limit(world,p)
        world.log(f"{p.name} verliert das Pferd und nimmt den Sattel mit.")


def riding_stop(world,p):
    """Ein wartendes Pferd auf dem Weg zur Arbeit mitnehmen. Auftrag und Ziel bleiben erhalten."""
    if (p.manual or p.horse or p.aboard or p.cave or p.forest or p.carrying or p.on_rock
            or p.goal is None or p.task not in (
                "Holz","Stein","Jagd","Angeln","Lager","Wolle","Melken","Zaun","Haus","Pflanzen",
                "Suchen","Erkunden","Werkzeug holen","Lockfutter","Kleider abgeben","Wohnen",
                "Schutz","Eisen holen","Stein holen","Kohle holen","Höhle","Großschiff")
            or world.time-p.born<world.adult_age or p.swimming):
        return
    direct=math.dist(p.pos,p.goal)
    if direct<60:
        return
    # Nur einen Umweg machen, wenn nach Fußweg und Aufsteigen noch Zeit gewonnen wird.
    best_time=(direct-10)/LAND_SPEED
    horse=None
    for a in world.animals:
        if not a.saddled or not available(world,p,a):
            continue
        walk=math.dist(p.pos,a.home)
        total=walk/LAND_SPEED+math.dist(a.home,p.goal)/RIDE_SPEED
        if walk<=250 and total<best_time and dry(p.pos,a.home):
            horse,best_time=a,total
    if horse:
        p.ride_pickup=horse
        p.waypoints.insert(0,p.goal)
        p.goal=horse.home


def pick_up_mount(world,p):
    """Bei einer Flucht des Pferdes oder einer Sperre zu Fuß weitergehen."""
    horse=p.ride_pickup
    if horse and p.goal==horse.home:
        p.ride_pickup=None
        if horse.saddled and not p.manual and any(a is horse for a in world.animals):
            job=p.job
            mount(world,p,horse)
            p.job=job


def ride_plan(world,p):
    """Ein wartendes Pferd in der Nähe nutzen, sonst ein Tier der Herde satteln."""
    crew=world.council.crew
    if p.horse or p.swimming or p in crew:
        return
    # Während einer gemeinsamen Fahrt bleibt der letzte Versorger beim Dorf.
    if crew and not any(q is not p and q not in crew and q.needs.alive and not q.manual
                        and not q.forest and world.time-q.born>=world.adult_age for q in world.people):
        return
    horse=nearest_mount(world,p,auto=True)
    if horse:
        distance=math.dist(horse.position(world.time),p.pos)
        if distance<=550:
            return "Aufsteigen"
    if not p.bag["Sattel"] and not RECIPES["Sattel"].missing(inventory(world,p)):
        # Die beiden letzten freien Tiere bleiben als Zuchtpaar bei der Herde.
        if sum(available(world,p,a) and not a.saddled for a in world.animals)>2:
            return "Sattel"
