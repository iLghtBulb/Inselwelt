"""Gemeinsame Vorratsplanung. Die Figuren müssen jede Arbeit selbst ausführen."""
from math import ceil
from ausruestung import best
from inventar16 import retrieve
from regeln import DAY, NIGHT, TAGESBEDARF

MILK=3
WINTER_DAYS=30


def target_days(w):
    """Im Sommer aufstocken. Im Winter darf der Vorrat bis auf eine Woche sinken."""
    _,day,days,season=w.date
    if season=="Winter":
        return min(WINTER_DAYS,max(7,days-day+1))
    if season=="Herbst":
        return WINTER_DAYS
    if season=="Sommer":
        return min(WINTER_DAYS,7+max(0,day-92)//4)
    return 10 if w.werft.aktiv and w.werft.reisen else 7


def dairy(w,p):
    day=int(w.time//DAY)
    return [a for a in w.animals if a.species=="Kuh" and a.alive and not a.young
            and a.milk_day!=day and a.pen and a.pen.closed and not a.pen_trip
            and not any(q is not p and q.target is a for q in w.people)]


def supply(w,p,s,alive):
    if (s.thirsty or s.child or s.carrying or not s.storage or not s.flame
            or not w.homes or s.hungry and s.food or s.night and s.food or p in w.meetings):
        return False
    mouths=len(alive)
    days=target_days(w)
    if w.chest.food>=days*mouths*TAGESBEDARF:
        return False
    urgent=w.chest.food<4*mouths
    if not urgent and (w.time%DAY>DAY-NIGHT-370 or not s.my_house and mouths<5):
        return False
    working=sum(bool(q.cargo) or q.task in ("Jagd","Angeln","Melken") for q in alive
                if not q.manual and not q.aboard and not q.cave and not q.forest)
    if working>=max(1,ceil(mouths/(3 if urgent else 5))):
        return False
    # Überschüssige Tiere nutzen. Mit wenigen Tieren lieber melken.
    # Eine zweite Person kann eine andere Herde übernehmen.
    def attempt(task):
        return w.command(p,task,auto=True)
    if p.weapon and (urgent or not any(q.task=="Jagd" for q in alive)):
        for kind,n,minimum in (("Kuh",s.cattle,6),("Schaf",s.sheep,6),("Ente",s.ducks,6)):
            if n>minimum and attempt(kind):
                return True
    if dairy(w,p) and attempt("Melken"):
        return True
    if urgent and s.bag["Angel"]:
        return attempt("Angeln")
    return False


def cultivate(w,p,s,action):
    """Die Feldarbeit unter mehreren Erwachsenen aufteilen, ohne Bau und Werft stillzulegen."""
    if (s.thirsty or s.hungry or s.child or s.carrying or s.night or not w.homes
            or not s.flame or not s.food or p in w.meetings or w.time%DAY>DAY-NIGHT-160
            or action in ("Haus","Schilf","Schilfdach","Winterkleidung","Kleider abgeben",
                          "Sattel","Aufsteigen","Feuer an","Spitzhacke")):
        return False
    busy={q.task for q in w.people if q is not p and q.needs.alive}
    if "Ernten" not in busy and any(f.ripe<=w.time for f in w.fields):
        return w.command(p,"Ernten",auto=True)
    if s.low and not s.procuring or not s.my_house and not w.fields and len(w.homes)<3:
        return False
    # Ein Arbeitstag auf dem Hof, danach ist Zeit für andere Vorhaben.
    if (int(w.time//DAY)+p.role)%3 and action not in ("Erkunden","Ausruhen","Schutz","Blumen"):
        return False
    plan=w.settlement_plan(p,farming=True)
    if plan=="Hacke":
        for tool in ("Eisenhacke","Hacke"):
            if retrieve(w,p,tool):
                return True
    if plan=="Stein" and not best(p,"Spitzhacke"):
        return False
    if plan and plan not in busy and w.command(p,plan,auto=True):
        return True
    if (w.wild_corn and w.date[3]!="Winter" and "Mais sammeln" not in busy
            and not s.bag["Mais"] and not p.staged["Spitzhacke"] and not p.staged["Eisenspitzhacke"]):
        return w.command(p,"Mais sammeln",auto=True)
    return False


def field_site(w,p,crop):
    """Zusammenhängende Beete anlegen. Reservierte, belegte und nasse Stellen überspringen."""
    x,y=w.stores[0]
    reserved={q.goal for q in w.people if q.task in ("Mais säen","Säen")}
    planted={f.pos for f in w.fields}
    sign=1 if crop=="Mais säen" else -1
    for radius in (95,185,275,365):
        for side in (1,-1):
            for i in range(120):
                pos=x+sign*(38+(i%12)*6),y+side*(radius+(i//12)*5)
                if pos not in reserved and pos not in planted and w._platz_frei(pos,crop):
                    return pos
    return w._bauplatz(p,crop)
