"""Auswahl für die Bewohner. Dieselben Reichweiten und Zugriffsrechte wie im Inventar."""
from ausruestung import DURABILITY, held
from inventar16 import fits, REACH, WORN
from math import dist
import lager24


def optionen(w,p):
    """Beschränkt die Auswahl auf wirklich erreichbare, zum Zug passende Gegenstände."""
    if p.cave or p.forest or p.aboard or not p.needs.alive:
        return {}
    result={}
    vorrat=None
    for privat,ziel in ((True,"Haus"),(False,"Kiste")):
        lager=lager24.ablage(w,p,privat)
        if lager is None:
            continue
        if vorrat is None:
            vorrat=lager24.verfuegbar(w,p)
        for item,n in vorrat.items():
            if n>0 and item not in WORN and not (item=="Futter" and p.needs.eaten<p.needs.required):
                result[f"{ziel} lagern {item}"]=(privat,item,None)
        for stapel in lager:
            if fits(p,stapel) and not held(p,stapel.name) and stapel.name!="Futter":
                result.setdefault(f"{ziel} holen {stapel.name}",(privat,stapel.name,stapel))
    return result


def ausfuehren(w,p,aktion):
    eintrag=optionen(w,p).get(aktion)
    if not eintrag:
        return False
    privat,name,stapel=eintrag
    if stapel is None:
        ok=lager24.einlagern(w,p,privat,name)
    else:
        ok=lager24.nehmen(w,p,privat,stapel)
    if ok:
        p.go("Am Hauslager" if privat else "An der Essenskiste")
        p.wait=5
    return ok


def vorrat(w,p,privat):
    """Beim Heimkommen Ersatzwerkzeuge verstauen, am Lager Überschüsse teilen."""
    if p.manual or p.aboard or p.forest or p.cave or not p.needs.alive:
        return
    ort=lager24.ort(w,p,privat)
    if not ort or dist(p.pos,ort)>REACH:
        return
    lager=lager24.ablage(w,p,privat)
    if lager is None:
        return
    # Nur ein fehlendes Werkzeug holen. Kein Umräumen gegen einen Spielerauftrag.
    for s in lager:
        if s.name in DURABILITY and not p.bag[s.name] and fits(p,s):
            if lager24.nehmen(w,p,privat,s):
                break
    sachen=lager24.verfuegbar(w,p)
    for name,n in sachen.items():
        if name in DURABILITY and n>1:
            if lager24.einlagern(w,p,privat,name,n-1):
                return
    if privat:
        for name in ("Blumen","Gold"):
            if sachen.get(name,0) and lager24.einlagern(w,p,True,name,sachen[name]):
                return
    else:
        for name,grenze in (("Leder",6),("Wolle",4),("Schilf",4),("Holz",40),("Stein",40)):
            if sachen.get(name,0)>grenze and lager24.einlagern(w,p,False,name,sachen[name]-grenze):
                return
