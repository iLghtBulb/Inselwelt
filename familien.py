"""Besuche und Familienplanung in bewohnbaren Häusern."""
from itertools import combinations
import math
from regeln import DAY, DUSK, NIGHT

BIRTH_GAP=8
EVENING=DAY-NIGHT-DUSK


def compatible(a,b):
    return (a is not b and a.name not in b.parents and b.name not in a.parents
            and not set(a.parents).intersection(b.parents))


def ready_parent(w,p):
    return (p.needs.alive and w.time-p.born>=w.adult_age and p.urge>=1
            and p.needs.water and p.needs.eaten>=p.needs.required)


class Families:
    def init_families(self):
        self.meetings={}
        self.next_family_check=0

    def mouths_for(self,p):
        return p.mind.expected_residents(len(self.people),self.reported_deaths)

    def family_houses(self):
        return [h for h in self.homes if int(self.time//DAY)-h.last_birth>=BIRTH_GAP]

    def family_tick(self):
        # Auch prüfen, wenn die Vorräte erst im Lauf der Nacht ausreichen.
        clock=self.time%DAY
        if clock<EVENING:
            self.next_family_check=self.time+EVENING-clock
            return
        self.next_family_check=self.time+20
        homes=self.family_houses()
        if not homes:
            return
        if clock>=DAY-NIGHT:
            for h in homes:
                if len(h.inside)>=2:
                    self.family(h)
        if clock>DAY-60:
            return
        residents=[p for p in self.people if p.needs.alive]
        if len(residents)>=4*len(self.homes) or self.chest.food<6*(len(residents)+1):
            return
        available=[h for h in self.family_houses() if h not in self.meetings.values()]
        willing=[p for p in residents if ready_parent(self,p) and not p.manual and
                 not (p.work or p.cargo or p.carrying or p.cave or p.forest or p.aboard or p.on_rock)
                 and p not in self.council.crew and p not in self.meetings
                 and p.task not in ("Durchsuchen","Begraben","Bergen","Ans Ufer","Suchen","Wolf")
                 and self.chest.food>=6*(self.mouths_for(p)+1)]
        for a,b in combinations(willing,2):
            if not available:
                break
            if a in self.meetings or b in self.meetings or not compatible(a,b):
                continue
            def walk(h):
                return max(math.dist(p.pos,h.pos) for p in (a,b))
            house=min(available,key=walk)
            if walk(house)>2*(DAY-clock):
                continue
            # Ein gemeinsames Ziel bleibt bis zum Morgen erhalten. Der normale
            # Weg ins Haus und alle Bedingungen für die Geburt gelten weiter.
            available.remove(house)
            self.say(a,f"{b.name}, treffen wir uns heute Abend im Haus von {house.owner}?")
            self.say(b,"Gerne. Da haben wir Platz für ein Kind.")
            for p in (a,b):
                self.meetings[p]=house
                if p.inside is house:
                    p.wait=DAY-clock
                else:
                    self.command(p,"Wohnen",auto=True)

    def family_status(self):
        """Erklärung in der Zuschaueransicht, unabhängig vom Wissen der Figuren."""
        people=[p for p in self.people if p.needs.alive]
        adults=[p for p in people if self.time-p.born>=self.adult_age]
        homes=self.homes
        if len(adults)<2:
            return "Im Dorf gibt es noch keine Erwachsenen." if not adults else "Nur eine erwachsene Person im Dorf."
        if not homes:
            return "Es fehlt ein fertiges Haus mit intaktem Dach."
        if len(people)>=4*len(homes):
            return "Alle Wohnplätze sind belegt."
        pairs=[(a,b) for a,b in combinations(adults,2) if compatible(a,b)]
        if not pairs:
            return "Die Erwachsenen sind zu eng verwandt. Ein Schiffbrüchiger könnte das ändern."
        needed=6*(len(people)+1)
        if self.chest.food<needed:
            return f"Für zwei Tage mit Kind fehlen noch {needed-self.chest.food:g} Barren."
        if not self.family_houses():
            return "Nach einer Geburt braucht das Haus acht Tage Pause."
        pairs=[(a,b) for a,b in pairs if a.urge>=1 and b.urge>=1]
        if not pairs:
            return "Noch kein passendes Paar mit beidseitigem Familienwunsch."
        for a,b in pairs:
            if self.meetings.get(a) and self.meetings.get(a) is self.meetings.get(b):
                return f"{a.name} und {b.name} treffen sich im Haus von {self.meetings[a].owner}."
        if not any(ready_parent(self,a) and ready_parent(self,b) for a,b in pairs):
            return "Mindestens eine Person braucht noch Essen oder Wasser."
        if all(a.manual or b.manual for a,b in pairs):
            return "Für ein automatisches Treffen müssen beide im Automatikmodus sein."
        return "Ein Treffen ist möglich. Beide müssen nachts im selben Haus sein."
