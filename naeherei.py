"""An einer gemeinsamen Nähmaschine verarbeitet eine Person je ein Garnbündel."""
import wege
from expedition import say
from inventar16 import area, inventory, limit, pay
from werkstatt import FADEN_PRO_WOLLE, Recipe


RECIPES = {
    "Nähmaschine": Recipe({"Werkholz": 4}, 60, "sewing"),
    "Stoff": Recipe({"Faden": FADEN_PRO_WOLLE}, 180, "cloth"),
}
TASKS = frozenset(RECIPES)


def duration(task):
    return RECIPES[task].seconds


def _material(w,p,task,pos,auto):
    """Erst eigenes Material verwenden. Automatische Aufträge nutzen nur den Werftvorrat."""
    (name,count), = RECIPES[task].cost.items()
    own = 0 if auto else min(count,inventory(w,p,pos)[name])
    shared = count-own
    stock = w.werft.werkholz if task=="Nähmaschine" else w.werft.faden
    missing = max(0,shared-stock)
    return name,own,shared,missing


def command(w,p,task,auto,fail):
    if p.aboard or area(p)!="Hauptinsel":
        return fail("Die Nähmaschine gehört auf die Hauptinsel.")
    if any(q.needs.alive and q.task==task for q in w.people):
        return fail("Die Nähmaschine ist belegt." if task=="Stoff" else "Die Nähmaschine ist schon im Bau.")
    site = w.werft.maschine
    if task=="Nähmaschine":
        if site is not None:
            return fail("Die Nähmaschine steht schon.")
        center = w.stores[0] if auto and w.stores else p.pos
        site = wege.building_site(w,center,task,auto)
        if site is None:
            return fail("Hier fehlt Platz für die Nähmaschine.")
        job = "Baut die Nähmaschine"
    else:
        if site is None:
            return fail("Baue zuerst eine Nähmaschine aus vier Werkholz.")
        job = "Näht Stoff"
    name,_,_,missing = _material(w,p,task,site,auto)
    if missing:
        return fail(f"Fehlt · {missing} {name}")
    w.leave(p)
    p.manual = not auto
    w.go_land(p,job,site,task)
    return True


def done(w,p,task):
    """Am Arbeitsende nochmals prüfen, dann Material und Ergebnis zusammen buchen."""
    yard = w.werft
    if task=="Nähmaschine":
        if yard.maschine is not None or not wege.buildable(w,p.pos,task):
            w.log("Der Bauplatz für die Nähmaschine ist inzwischen belegt.")
            return
    elif yard.maschine!=p.pos:
        w.log("Stoff kann nur an der Nähmaschine entstehen.")
        return
    name,own,shared,missing = _material(w,p,task,p.pos,not p.manual)
    if missing or (own and not pay(w,p,{name:own})):
        w.log(f"{p.name} hat inzwischen zu wenig {name}.")
        return
    if task=="Nähmaschine":
        yard.werkholz-=shared
        yard.maschine=p.pos
        say(w,p,"Die Nähmaschine steht! Aus tausend Fäden nähe ich hier ein Stück Stoff.")
    else:
        yard.faden-=shared
        if p.manual:
            p.bag["Stoff"]+=1
            limit(w,p,"Stoff")
        else:
            yard.stoff+=1
            if yard.stoff==200:
                say(w,p,"Die Hälfte des Segels ist fertig. Könnt ihr mir weiter Garn bringen?")
            elif yard.stoff==400:
                say(w,p,"Das letzte Stück ist genäht! Wir haben alle 400 Stück Stoff für das Schiff.")
    if not p.mind.knows(task):
        w.learn(p,task)
        p.mind.recipes[task]=RECIPES[task].cost.copy()
    w.log(f"{p.name} · {task} fertig")
