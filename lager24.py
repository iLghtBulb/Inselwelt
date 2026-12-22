"""Gemeinsame Kiste und verschlossene Hausfächer. Lagerware zählt nicht zum Inventar."""
from collections import Counter
from math import dist

import inventar16 as inv
from ausruestung import DURABILITY, held


class _Futter:
    """Die Kiste zeigt den echten Dorfvorrat. Mahlzeiten ändern ihn auch bei offenem Fenster."""
    name="Futter"
    wear=0

    def __init__(self,kiste):
        self.kiste=kiste

    @property
    def count(self):
        return max(0,int(self.kiste.food))


def ort(w,p,privat):
    if not privat:
        return w.chest_pos
    haus=w.home_for(p)
    return haus.pos if haus else None


def grund(w,p,privat):
    if not p.needs.alive:
        return "Ausgeschieden"
    if p.aboard:
        return "Zuerst aus dem Boot steigen."
    if inv.area(p)!="Hauptinsel":
        return "Nur auf der Mutterinsel verfügbar."
    ziel=ort(w,p,privat)
    if ziel is None:
        return "Noch kein eigener Wohnplatz." if privat else "Noch keine gemeinsame Kiste."
    if dist(p.pos,ziel)>inv.REACH:
        return f"Noch zu weit entfernt · Reichweite {inv.REACH} m"
    return ""


def _lager(w,p,privat):
    if grund(w,p,privat):
        return None
    if privat:
        # Die Figur selbst ist der Schlüssel, auch wenn ein Name erneut vergeben wird.
        return w.home_for(p).lager.setdefault(p,[])
    return w.chest.lager


def ablage(w,p,privat):
    lager=_lager(w,p,privat)
    if lager is None:
        return None
    return list(lager) if privat else kisteninhalt(w)


def kisteninhalt(w):
    """Öffentliche Vorschau. Ein- und Auslagern prüfen weiterhin die Reichweite."""
    lager=list(w.chest.lager)
    if w.chest.food>=1:
        lager.insert(0,_Futter(w.chest))
    return lager


def _eigene_stapel(p):
    return (s for s in p.piles if s.owner is p and s.area=="Hauptinsel"
            and dist(s.pos,p.pos)<=inv.REACH)


def verfuegbar(w,p):
    """Nur eigene Ware in Griffweite. Ferntransport und fremde Stapel sind ausgeschlossen."""
    if not p.needs.alive or p.aboard or inv.area(p)!="Hauptinsel":
        return Counter()
    bestand=inv.carried(p)
    if p.cargo:
        bestand[p.cargo]+=1
    for s in _eigene_stapel(p):
        bestand[s.name]+=s.count
    return bestand


def einlagern(w,p,privat,name,anzahl=1):
    """Genau die gewünschte Menge übertragen. Zuerst eigene Bodenstapel aufräumen."""
    lager=_lager(w,p,privat)
    if (lager is None or type(anzahl) is not int or anzahl<1
            or not isinstance(name,str) or verfuegbar(w,p)[name]<anzahl):
        return False

    def ablegen(n,verschleiss=0):
        if not privat and name=="Futter":
            w.chest.food+=n
            return
        for s in lager:
            if s.name==name and s.wear==verschleiss:
                s.count+=n
                return
        lager.append(inv.Stack(name,n,ort(w,p,privat),"Hauptinsel",wear=verschleiss))

    rest=anzahl
    for s in list(_eigene_stapel(p)):
        if s.name!=name:
            continue
        menge=min(rest,s.count)
        inv._take(w,s,menge)
        ablegen(menge,s.wear)
        rest-=menge
        if not rest:
            return True
    if p.cargo==name:
        p.cargo=""
        p.raw=False
        ablegen(1)
        rest-=1
    if rest and name in DURABILITY:
        for _ in range(rest):
            ablegen(1,inv._remove_wear(p,name,True))
            p.bag[name]-=1
        if not held(p,name):
            p.wear.pop(name,None)
    elif rest:
        p.bag[name]-=rest
        ablegen(rest)
        if name=="Winterkleidung" and not held(p,name):
            p.warm=False
        if name==inv.PACK:
            inv.limit(w,p)
    return True


def nehmen(w,p,privat,stapel,anzahl=1):
    """Nur so viel entnehmen wie vorhanden ist und in die freien Tragplätze passt."""
    lager=_lager(w,p,privat)
    if lager is None or type(anzahl) is not int or anzahl<1:
        return False
    futter=isinstance(stapel,_Futter)
    if futter:
        if privat or stapel.kiste is not w.chest:
            return False
    elif stapel not in lager:
        return False
    rest=anzahl
    while rest and stapel.count:
        menge=min(rest,inv.fits(p,stapel))
        if not menge:
            break
        inv.einpacken(p,stapel,menge)
        if futter:
            w.chest.food-=menge
        else:
            stapel.count-=menge
            if not stapel.count:
                lager.remove(stapel)
        rest-=menge
    return rest<anzahl
