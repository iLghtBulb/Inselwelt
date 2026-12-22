"""Entscheidung, Vorbereitung und gemeinsame Überfahrt nach Entdeckung des Zeltlagers."""
import math
from collections import deque
from dataclasses import dataclass, field

import waldinsel
from festland import KAP
from ausruestung import left, held
from inventar16 import inventory
from kampf import damage
from fundstuecke import BURIAL_TASKS
from natur import LANDING, VOYAGE
from schiffbruch import SALVAGE
from regeln import DAY, LAND_SPEED, phase
from werkstatt import RECIPES, WEAPONS


CAMP_OPTIONS = ("Freiwillig angreifen", "Verschieben", "Lager friedlich umgehen")


@dataclass
class Council:
    stage: str = "unbekannt"
    next_meeting: float = 0
    speakers: list = field(default_factory=list)
    votes: dict = field(default_factory=dict)
    crew: tuple = ()
    boat: object = None
    builder: object = None
    announced: set = field(default_factory=set)
    next_line: float = 0
    deadline: float = 0
    opponent: object = None
    injured: bool = False
    attempts: int = 0
    rejected: dict = field(default_factory=dict)


def fed(p):
    return p.needs.water and p.needs.eaten>=p.needs.required


def fit(p):
    return p.needs.hearts==2 or bool(held(p,"Eisenpanzer"))


def armed(p):
    # Eine fast zerbrochene Waffe ist nur mit brauchbarem Ersatz ausreichend.
    return any(held(p,name) and (held(p,name)>1 or left(p,name)*damage(name)>=1)
               for name in WEAPONS if not name.endswith("spitzhacke") and name!="Spitzhacke")


class IslandCouncil:
    def init_council(self):
        self.council=Council()
        self.council_messages=deque(maxlen=400)
        self.council_status="Noch kein Zeltlager entdeckt"

    def council_say(self,p,line):
        self.say(p,line)
        self.council_messages.appendleft(self.messages[0])

    def report_camp(self,p):
        c=self.council
        if c.stage=="unbekannt":
            c.stage="abwarten"
            c.next_meeting=self.time+20
            self.council_status="Das Zeltlager wurde entdeckt"
            if self.ki is None:
                self.council_say(p,"Am Vulkan stehen Zelte. Die Barbaren tragen Äxte und Schwerter.")
            else:
                self.log(p.name+" entdeckt das bewachte Zeltlager am Vulkan.")

    def eligible(self,p):
        return (p.needs.alive and not p.manual and p.pos[0]>KAP and p not in self.werft.crew
                and p.task not in SALVAGE and self.time-p.born>=self.adult_age)

    def stock_days(self,p):
        return self.chest.food / (3*self.mouths_for(p))

    def camp_cleared(self):
        # Die Rückmeldung einer Wache kann ausbleiben, ohne dass ihr Tod schon bekannt ist.
        return not any(g.hp>0 for g in self.guards) and all(
            body.reported_by for body in self.bodies+self.graves if body.sprite=="barbar")

    def opinion(self,p,supporters):
        return p.personality.vote(food_days=self.stock_days(p),healthy=fit(p),
            equipped=armed(p),volunteers=supporters,attacked=self.council.injured,
            danger=self.weather=="Gewitter")

    def model_debate(self):
        """Nur die Stimmen der Ratsmitglieder zählen. Ohne Antworten bleibt die Frage offen."""
        c=self.council
        adults=[p for p in self.ki.founders if self.eligible(p)]
        if len(adults)<2:
            self.ki.rat.abbruch("barbaren")
            self.rest("Zeltlager · Zwei freie Ratsmitglieder nötig",1,quiet=True)
            return
        if c.stage!="Beratung":
            c.stage="Beratung"
            c.votes.clear()
            c.announced.clear()
            self.council_status="Inselrat · Wie gehen wir mit dem Zeltlager um?"
        facts=(f"Am Vulkan stehen Wachen mit Äxten und Schwertern. Wetter: {self.weather}. "
               f"Vorrat: {self.chest.food:g} Barren. Einsatzfähig: {sum(map(fit,adults))} "
               f"von {len(adults)}, bewaffnet: {sum(map(armed,adults))}. "
               "Für einen Angriff müssen sich zwei Freiwillige mit Waffen und Boot vorbereiten. "
               "Verschieben: in vier Tagen neu beraten. Umgehen: dauerhaft Abstand halten.")
        if c.injured:
            facts+=" Es gab bereits Verletzte."
        votes=self.ki.rat.frage(self,"barbaren","Wie sollen wir mit den Barbaren umgehen?",
                                CAMP_OPTIONS,adults,facts)
        if votes is None:
            return
        # Später Verfügbare kommen erst bei der nächsten Beratung dazu.
        if len(votes)<2 or any(p not in adults or v not in CAMP_OPTIONS for p,v in votes.items()):
            self.rest("Zeltlager · Abstimmung nicht mehr gültig",1)
            return
        c.votes=dict(votes)
        c.attempts+=1
        attack,delay,avoid=(sum(v==choice for v in votes.values()) for choice in CAMP_OPTIONS)
        tally=f"{attack} Angriff, {delay} verschieben, {avoid} umgehen"
        if 2*avoid>len(votes):
            c.stage="Umgehen"
            self.council_status="Zeltlager umgehen · "+tally
            self.log(self.council_status)
            for p in self.people:
                if p.needs.alive and not p.manual and p.task=="Saatgut":
                    p.go("Meidet das Zeltlager")
            return
        ready=[p for p,v in votes.items() if v==CAMP_OPTIONS[0] and fit(p)]
        if 2*attack<=len(votes) or len(ready)<2:
            reason="Zu wenige fitte Freiwillige" if 2*attack>len(votes) else "Vertagt"
            self.rest(f"Zeltlager · {reason} · {tally}",4)
            return
        self.log("Angriff beschlossen · "+tally)
        self.prepare_attack(ready,tally)

    def begin_debate(self):
        c=self.council
        adults=[p for p in self.people if self.eligible(p)]
        if len(adults)<2:
            self.council_status="Es fehlen zwei Erwachsene im Automatikmodus"
            c.next_meeting=self.time+DAY
            return
        # Die neugierigsten Bewohner bringen das Thema zur Sprache.
        lead=max(adults,key=lambda p:(fit(p),p.personality.curiosity+p.personality.courage))
        speakers=[lead]+[p for p in adults if p is not lead]
        if c.rejected:
            # Nach einem Nein erst wieder beraten, wenn jemand anders abstimmen würde.
            opinions={}
            for p in speakers:
                opinions[p]=self.opinion(p,sum(opinions.values()))[0]
            if opinions==c.rejected:
                c.next_meeting=self.time+DAY/2
                return
            c.rejected.clear()
        c.stage="Beratung"
        c.votes.clear()
        c.announced.clear()
        c.speakers=speakers
        c.next_line=self.time+22
        self.council_status="Abstimmung über einen Angriff auf das Zeltlager"
        if c.injured:
            line="Wir hatten Verletzte. Sollen wir den Kampf noch einmal riskieren?"
        elif c.attempts:
            line="Die Wachen sind immer noch da. Sollen wir diesmal angreifen?"
        else:
            line="Was meint ihr, sollen wir die Barbaren angreifen oder die Zelte umgehen?"
        self.council_say(lead,line)
        self.log("Der Inselrat berät über die Barbaren.")

    def debate(self):
        c=self.council
        if self.time<c.next_line:
            return
        if c.speakers:
            p=c.speakers.pop(0)
            if not self.eligible(p):
                return
            yes=[q for q,vote in c.votes.items() if vote and self.eligible(q)]
            agree,line=self.opinion(p,len(yes))
            if yes and p.personality.caution>=65 and agree:
                line=f"{yes[0].name}, ich fahre mit dir. Wir brauchen Waffen, volle Mägen und zwei Plätze im Boot."
            elif yes and p.personality.title=="Friedlich" and fit(p):
                line=f"{yes[0].name}, ich bin dagegen. Wir können das Lager doch umgehen."
            c.votes[p]=agree
            self.council_say(p,line)
            c.next_line=self.time+22
            return

        votes={p:v for p,v in c.votes.items() if self.eligible(p)}
        yes=[p for p,v in votes.items() if v and fit(p)]
        tally=f"{sum(votes.values())} dafür, {len(votes)-sum(votes.values())} dagegen"
        c.attempts+=1
        if len(yes)<2 or 2*sum(votes.values())<=len(votes):
            c.rejected=votes
            if votes:
                self.council_say(next(iter(votes)),tally+". Wir greifen vorerst nicht an.")
            self.rest("Kein Angriff · "+tally,4)
            return
        self.prepare_attack(yes,tally)

    def prepare_attack(self,yes,tally):
        c=self.council
        yes.sort(key=lambda p:(self.has_boat(p),p.personality.courage+p.personality.teamwork),
                 reverse=True)
        a,b=c.crew=tuple(yes[:2])
        c.stage="Vorbereitung"
        c.deadline=self.time+10*DAY
        c.builder=max(c.crew,key=lambda p:(p.task=="Boot",p.bag["Holz"]))
        boat=self.team_boat()
        if self.ki is None:
            self.council_say(a,f"{tally}. {b.name}, lass uns zusammen in einem Boot fahren.")
            if boat:
                self.council_say(b,f"Abgemacht, {a.name}. Ein Boot ist frei. Wir treffen uns dort.")
            elif any(q.forest or q.aboard for q in c.crew):
                self.council_say(b,"Nehmen wir das Boot, sobald es zurück ist.")
            else:
                self.council_say(c.builder,"Ich kümmere mich um ein Boot für uns beide.")
        self.council_status=f"Vorbereitung · {a.name} und {b.name}"
        self.log(f"{a.name} und {b.name} bereiten die Überfahrt vor.")

    def rest(self,status,days,*,quiet=False):
        c=self.council
        c.stage="abwarten"
        c.next_meeting=self.time+days*DAY
        c.crew=()
        c.boat=c.builder=None
        c.opponent=None
        c.speakers.clear()
        self.council_status=status
        if not quiet:
            self.log(status)

    def announce_once(self,p,key,line,*,shared=False):
        if self.ki is not None:
            return
        seen=self.council.announced
        entry=(None if shared else p,key)
        if entry not in seen:
            self.council_say(p,line)
            seen.add(entry)

    def team_boat(self):
        """Für die ganze Gruppe nur einen freien Liegeplatz reservieren."""
        c=self.council
        if c.boat and (c.boat.forest or c.boat.driver or self.boarding(c.boat)):
            c.boat=None
        if not c.boat:
            choices=(b for b in self.boats if not b.large and not b.forest and not b.driver and b.shore and
                     not b.lake and math.dist(b.shore,LANDING)<=430 and not self.boarding(b))
            c.boat=min(choices,key=lambda b:sum(math.dist(q.pos,b.shore) for q in c.crew),default=None)
        return c.boat

    def prepare_crew(self,p):
        """Geht durch dieselben Sammel-, Bau- und Verschleißregeln wie normale Aufträge."""
        c=self.council
        if p.forest or p.cargo or not fed(p):
            return False
        boat=self.team_boat()
        build=(not boat and p is c.builder and not any(q.forest or q.aboard for q in c.crew)
               and not any(q.task=="Boot" or q.task in VOYAGE for q in self.people))
        if build or not armed(p):
            if phase(self.time)[0]=="Nacht":
                return False
            recipe="Boot" if build else "Speer"
            supplies=inventory(self,p)
            missing=RECIPES[recipe].missing(supplies)
            if recipe=="Boot":
                needed=RECIPES[recipe].cost["Holz"]-supplies["Holz"]
                self.announce_once(p,recipe,f"Für unser Boot fehlen mir noch {needed} Holz. Ich gehe in den Wald."
                                   if needed>0 else "Das Holz reicht. Jetzt baue ich unser Boot.")
            else:
                self.announce_once(p,recipe,"Ich brauche noch eine verlässliche Waffe. Ich mache einen Speer.")
            return self.command(p,next(iter(missing),recipe),auto=True)
        other=next(q for q in c.crew if q is not p)
        if not boat:
            # Schon während des Baus zum ausgewählten Ufer gehen. Sonst kann
            # die zweite Person kurz vor dem Ablegen einen Tagesmarsch beginnen.
            if (other is not c.builder or self.time%DAY>1020 or self.stock_days(p)<1
                    or other.forest or not fed(other)):
                return False
            if other.task=="Boot":
                shore=other.target[1][0]
                if math.dist(p.pos,shore)>4:
                    self.leave(p)
                    self.go_land(p,"Zum Bootsbau",shore,"Treffpunkt")
                    return True
            elif inventory(self,other)["Holz"]<RECIPES["Boot"].cost["Holz"] or other.goal is not None:
                return False
            p.go("Wartet auf das Boot",task="Warten")
            p.wait=5
            return True
        ready=(f"Ich bin auch bereit, {other.name}. Wir nehmen das Boot von {boat.owner}."
               if (other,"bereit") in c.announced else f"Meine Waffe ist bereit. Wie weit bist du, {other.name}?")
        self.announce_once(p,"bereit",ready)
        if not all(armed(q) and not q.forest and not q.cave for q in c.crew):
            return False
        if self.stock_days(p)<1:
            self.announce_once(p,"Vorrat","Die Vorräte reichen nicht. Erst versorgen wir das Dorf.",shared=True)
            return False
        # Spät am Steg zu übernachten führte am Folgetag zu einem erneuten
        # Tagesmarsch zum Essen und wieder zurück. Am Lager ist der Start kürzer.
        if self.time%DAY+math.dist(p.pos,boat.shore)/LAND_SPEED>1020:
            self.announce_once(p,"Morgen","Heute ist es zu spät. Treffen wir uns morgen nach dem Essen.",shared=True)
            if self.stores:
                store=self.nearest(p,self.stores)
                if math.dist(p.pos,store)>5:
                    self.leave(p)
                    self.go_land(p,"Zum Proviant für morgen",store,"Treffpunkt")
                else:
                    p.go("Rastet")
                    p.wait=DAY-self.time%DAY
                return True
            return False
        if self.weather=="Gewitter":
            self.announce_once(p,"Gewitter","Es donnert. Wir warten am Ufer, bis das Gewitter vorbei ist.",shared=True)
        jetty=boat.shore
        if math.dist(p.pos,jetty)>4:
            self.leave(p)
            self.go_land(p,"Zum gemeinsamen Boot",jetty,"Treffpunkt")
            return True
        self.announce_once(p,"Steg",f"Ich bin am Boot, {other.name}. Ich warte auf dich.",shared=True)
        p.go("Wartet am Steg",task="Warten")
        p.wait=5
        return True

    def council_action(self,p):
        """Nur freiwillige, automatisch gesteuerte Teilnehmer übernehmen Gruppenaufträge."""
        c=self.council
        if p not in c.crew:
            return False
        if c.stage=="Vorbereitung":
            return self.prepare_crew(p)
        if c.stage in ("Überfahrt","Angriff","Heimweg"):
            p.go("Wartet auf Gruppe",task="Warten")
            p.wait=3
            return True
        return False

    def release(self,p):
        if p.manual or not p.needs.alive:
            return
        if p.task in ("Treffpunkt","Warten","Angreifen"):
            p.go("Orientiert sich")

    def retreat(self,line=None):
        c=self.council
        active=[p for p in c.crew if p.needs.alive and not p.manual]
        if active and line and self.ki is None:
            self.council_say(active[0],line)
        for p in active:
            self.release(p)
        if c.stage=="Vorbereitung":
            self.rest("Vorbereitung abgebrochen",3,quiet=not line)
            return
        c.stage="Heimweg"
        self.council_status="Rückkehr zur Hauptinsel"

    def council_tick(self):
        c=self.council
        if c.stage in ("unbekannt","Frieden"):
            return
        if c.stage=="abwarten" and self.time<c.next_meeting:
            return
        if c.stage=="Heimweg":
            survivors=[p for p in c.crew if p.needs.alive and not p.manual]
            if any(p.task in (*VOYAGE,*BURIAL_TASKS,"Durchsuchen","Schaufel") for p in survivors):
                return
            abroad=[p for p in survivors if p.forest]
            if abroad:
                # Nachts ist keine Zeit mehr für den Umweg zum Friedhof.
                # Verwundete bleiben zusammen, statt allein durchs Lager zu laufen.
                safe=self.time%DAY<DAY-600 and all(fit(p) for p in abroad)
                for p in abroad:
                    if self.search_nearby(p,homeward=True) or safe and self.burial_plan(p,homeward=True):
                        return
                if not c.boat or not c.boat.forest:
                    c.boat=self.boat_for(abroad[0],shared=True)
                for p in abroad:
                    self.command(p,"Heimfahrt",auto=True)
            else:
                if len(survivors)==2 and self.ki is None:
                    self.council_say(survivors[0],"Wir sind wieder zu Hause. Jetzt brauchen wir eine Pause.")
                for p in c.crew:
                    self.release(p)
                self.rest("Der Inselrat macht eine Pause",8,quiet=len(survivors)<2)
                if self.camp_cleared():
                    c.stage="Frieden"
                    self.council_status="Keine weiteren Einsätze geplant"
            return
        if self.camp_cleared() and c.stage!="Angriff":
            if c.stage=="Beratung" and self.ki is not None:
                self.ki.rat.abbruch("barbaren")
            if c.crew:
                self.retreat()
            else:
                c.stage="Frieden"
                self.council_status="Keine weiteren Einsätze geplant"
            return
        if c.stage=="Umgehen":
            return
        if self.ki is not None and c.stage in ("abwarten","Beratung"):
            self.model_debate()
            return
        if c.stage=="abwarten":
            self.begin_debate()
            return
        if c.stage=="Beratung":
            self.debate()
            return
        if not all(self.eligible(p) for p in c.crew):
            missing=next((q for q in c.crew if not q.needs.alive),None)
            if missing:
                survivor=next((q for q in c.crew if self.eligible(q)),None)
                if survivor:
                    for body in self.bodies:
                        if body.name==missing.name:
                            self.discover(survivor,body)
                    if not survivor.mind.knows_death(missing.name) and self.time<c.deadline:
                        return
                self.retreat()
            else:
                self.retreat("Uns fehlt jemand. Allein mache ich nicht weiter.")
            return
        a,b=c.crew
        if c.stage=="Vorbereitung":
            if self.time>=c.deadline or not all(fit(p) for p in c.crew):
                self.retreat("Wir sind nicht fit oder noch nicht ausgerüstet. Verschieben wir es.")
                return
            if not all(p.task=="Warten" for p in c.crew):
                return
            boat=self.team_boat()
            if not boat or not all(math.dist(p.pos,boat.shore)<=4 for p in c.crew):
                return
            if self.time%DAY>1020 or any(self.stock_days(p)<1 for p in c.crew) or self.weather=="Gewitter":
                return
            if not all(fed(p) and armed(p) and not p.carrying for p in c.crew):
                return
            if self.ki is None:
                self.council_say(a,f"{b.name}, unser Boot hat zwei Plätze. Steigen wir ein!")
            c.stage="Überfahrt"
            c.deadline=self.time+850
            self.council_status=f"Überfahrt · {a.name} und {b.name} sind auf See"
            for p in c.crew:
                self.command(p,"Waldinsel",auto=True)
            return
        if self.time>=c.deadline:
            self.retreat("Wir müssen vor Tagesanbruch zurück. Auf zum Boot!")
            return
        if c.stage=="Überfahrt":
            if not all(p.forest and not p.aboard and p.task not in VOYAGE for p in c.crew):
                return
            if self.ki is None:
                self.council_say(b,f"{a.name}, bleib bei mir. Wir gehen gemeinsam zur nächsten Wache.")
            c.stage="Angriff"
            self.council_status=f"{a.name} und {b.name} greifen gemeinsam an"
            for p in c.crew:
                if not self.command(p,"Angreifen",auto=True):
                    self.retreat("Der Weg ist versperrt. Zurück zum Boot!")
                    return
            c.opponent=a.target
        elif c.stage=="Angriff":
            if c.opponent.hp<=0:
                self.retreat()
            elif any(not p.weapon for p in c.crew):
                self.retreat("Eine unserer Waffen ist kaputt. Wir ziehen uns zurück!")
