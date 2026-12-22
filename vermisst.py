"""Sichtkontakte und gemeinsame Suche. Die Spur ist eine Kopie des letzten Treffens."""
from collections import deque
from dataclasses import dataclass, field
import math
from insel import terrain, CAVE, HILL, FORDS
from natur import LANDING
from regeln import DAY, DAWN, NIGHT
from festland import KAP

MISSING_AFTER=3*DAY


@dataclass(frozen=True)
class Trace:
    time: float
    pos: tuple
    place: str
    cave: bool = False
    depth: int = 0
    forest: bool = False


def sighting(p,now):
    if p.inside:
        place="im Haus von "+p.inside.owner
    elif p.cave:
        place=f"in der Mine auf Ebene {p.depth+1}"
    elif p.forest:
        place="auf der Waldinsel"
    elif p.pos[0]<=KAP:
        place="in Fjordland"
    elif math.dist(p.pos,CAVE)<65:
        place="am Höhleneingang"
    elif math.dist(p.pos,LANDING)<80:
        place="am Oststeg"
    else:
        x,y=p.pos
        region=terrain(x,y)
        place={"Meer":"auf See","Strand":"am Strand","Wald":"im Wald","Bach":"am Bach",
               "Wiese":"auf der Westwiese" if x < -300 else "auf der Südwiese",
               "See":"am Westsee" if x<0 else "am Ostsee","Hügel":"am Hügel",
               "Quelle":"an der Quelle","Furt":"an der Furt"}.get(region,
               "im Norden" if y < -250 else "im Süden" if y>250 else "in der Inselmitte")
    return Trace(now,p.pos,place,p.cave,p.depth,p.forest)


@dataclass
class Search:
    trail: Trace | None
    attempts: int = 0
    next_trip: float = 0
    assigned: dict = field(default_factory=dict)


class Missing:
    def init_search(self):
        self.searches={}
        self.reported_deaths=set()
        self.search_messages=deque(maxlen=240)
        self.next_sighting=0
        self.next_rollcall=0

    def search_say(self,p,line):
        self.say(p,line)
        self.search_messages.appendleft(self.messages[0])

    def end_search(self,name):
        self.searches.pop(name,None)
        for q in self.people:
            if q.task=="Suchen" and q.target==name and not q.manual:
                q.go("Suche beendet")

    def record_sightings(self,people):
        for i,p in enumerate(people):
            for q in people[:i]:
                if p.inside is not q.inside or p.cave!=q.cave or p.forest!=q.forest:
                    continue
                if math.dist(p.pos,q.pos)>(5 if p.cave else 62):
                    continue
                if p.cave and (p.depth!=q.depth or len(self.mine.floors[p.depth].route(p.pos,q.pos))!=1):
                    continue
                for witness,seen in ((p,q),(q,p)):
                    trail=sighting(seen,self.time)
                    witness.mind.sightings[seen.name]=trail
                    if seen.name in self.searches:
                        self.search_say(witness,f"Ich habe {seen.name} {trail.place} gefunden. Alles gut!")
                        self.end_search(seen.name)

    def missing_tick(self):
        if self.time<self.next_sighting:
            return
        self.next_sighting=self.time+4
        # An Bord sind alle auf derselben Position. Ein gemeinsamer Eintrag in
        # der Schiffsliste reicht, auch bei einer manuell gestarteten Fahrt.
        people=[p for p in self.people if p.needs.alive and not (p.boat and p.boat.large)]
        self.record_sightings(people)
        if self.time<self.next_rollcall:
            return
        self.next_rollcall=self.time+30
        # Der Namensliste entnehmen wir nur, wen es im Dorf gab. Ob jemand
        # gestorben ist, wissen die anderen erst durch Fund oder Nachricht.
        for resident in sorted(self.people,key=lambda p:self.searches[p.name].attempts if p.name in self.searches else 0):
            name=resident.name
            if resident in self.werft.crew or (resident.boat and resident.boat.large):
                if name in self.searches:
                    self.end_search(name)
                continue
            if name in self.reported_deaths or self.time-max(DAWN,resident.born,resident.arrived)<MISSING_AFTER:
                continue
            others=[p for p in people if p.name!=name and p not in self.werft.crew and not p.mind.knows_death(name)]
            if not others:
                self.end_search(name)
                continue
            trail=max((p.mind.sightings[name] for p in others if name in p.mind.sightings),
                      key=lambda x:x.time,default=None)
            if trail and self.time-trail.time<MISSING_AFTER:
                continue
            team=[p for p in others if not p.manual and p.pos[0]>KAP and self.time-p.born>=self.adult_age
                  and p not in self.council.crew and p.name not in self.searches]
            if not team:
                continue
            if name not in self.searches:
                self.searches[name]=Search(trail)
                lead=team[0]
                self.search_say(lead,f"Hat jemand {name} gesehen? Seit drei Tagen fehlt jede Spur.")
                reply=next((p for p in others if p is not lead),lead)
                where=(f"Zuletzt war {name} {trail.place}." if trail else
                       f"Vielleicht ist {name} am Bach oder bei der Höhle.")
                self.search_say(reply,where+" Wir sollten dort nachsehen.")
            case=self.searches[name]
            if self.time>=case.next_trip:
                case.assigned={key:n for key,n in case.assigned.items() if any(p.name==key for p in team)}
            if self.time>=case.next_trip and not case.assigned:
                free=[p for p in team if not any(p.name in s.assigned for s in self.searches.values())]
                for p in free[:2]:
                    case.assigned[p.name]=case.attempts
                    case.attempts+=1
                if free:
                    case.next_trip=self.time+DAY

    def search_trip(self,p):
        if (p in self.council.crew or p.cargo or p.summit or p.aboard or
                not p.needs.water or p.needs.eaten<p.needs.required or self.time%DAY>DAY-NIGHT-110):
            return False
        for name,case in self.searches.items():
            if p.name not in case.assigned or p.mind.knows_death(name):
                continue
            n=case.assigned[p.name]
            trail=case.trail if n%6==0 else None
            if trail and trail.cave and not p.forest:
                if not p.cave:
                    self.search_say(p,"Ich sehe in der Mine nach.")
                    return self.command(p,"Höhle",auto=True)
                if p.depth<trail.depth and self.command(p,"Hinab",auto=True):
                    return True
            if trail and trail.forest and not p.forest and self.has_boat(p) and not p.cave:
                self.search_say(p,"Ich setze zur Waldinsel über und suche dort.")
                return self.command(p,"Waldinsel",auto=True)
            if p.cave or p.forest:
                if not trail or p.cave!=trail.cave or p.forest!=trail.forest:
                    return False
                if not self.command(p,"Ziel",trail.pos,auto=True):
                    del case.assigned[p.name]
                    return False
                p.job,p.task,p.target="Sucht "+name,"Suchen",name
                place=trail.place
            else:
                routes=[(FORDS[0],"an der Furt"),(CAVE,"am Höhleneingang"),(HILL,"am Hügel"),
                        ((-510,100),"auf der Westwiese"),((424,-270),"im Wald"),(LANDING,"am Oststeg")]
                dest,place=routes[(n if not case.trail else n-1)%len(routes)]
                if trail:
                    dest,place=trail.pos,trail.place
                    if trail.forest or dest[0]<=KAP or terrain(*dest) in ("Meer","Sandinsel"):
                        dest,place=LANDING,"am Oststeg"
                self.leave(p)
                self.go_land(p,"Sucht "+name,dest,"Suchen",name)
            del case.assigned[p.name]
            self.search_say(p,f"Ich suche {name} {place}.")
            return True
        return False
