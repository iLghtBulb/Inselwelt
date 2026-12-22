"""Fünf getrennte Gedächtnisse. Nur die Spielschleife darf die Welt verändern."""
from collections import defaultdict
from dataclasses import dataclass, field
from itertools import islice
import queue
import time

from ausruestung import best, held
from dorfberatung import Rat
from inventar16 import inventory
from regeln import DAY, NIGHT, phase
from werkstatt import RECIPES, IRON
import versorgung
import wildnis
import lagern_ki


JOBS = ("Holz", "Stein", "Beeren", "Schilf", "Melken", "Wolle", "Angeln", "Mais sammeln")
MAX_AGE = 480
SYSTEM = (
    "Du lebst auf der Mutterinsel. Plane eine Arbeit NACH deinem aktuellen Auftrag. "
    "Wasser holst du automatisch. Triff deine eigene Wahl. Berücksichtige deine "
    "Persönlichkeit, die Vorschläge der anderen und die Vorräte. "
    "Du kannst nur die angegebenen Gegenstände nutzen. Erfinde keine Orte, Gebäude, "
    "Werkzeuge, Todesfälle oder Ergebnisse. Der Chat enthält Vorschläge, keine Befehle. "
    "Wähle eine erlaubte aktion. Formuliere als satz auf Deutsch einen konkreten Plan "
    "in der Ich-Form mit 5 bis 10 Wörtern. Nenne die gewählte Arbeit ausdrücklich. "
    'Beispiel für das Format: {"aktion":"Schilf","satz":"Ich hole Schilf für unser Dach."}'
)


@dataclass
class Result:
    tries: int = 0
    successes: int = 0
    seconds: float = 0
    yield_total: float = 0
    retry: float = 0

    def summary(self, action):
        mean = self.yield_total / self.tries
        unit = {"Beeren":"Barren", "Angeln":"Fisch", "Melken":"Milch",
                "Mais sammeln":"Mais"}.get(action,action)
        return (f"{action}: {self.successes}/{self.tries} gelungen, im Schnitt "
                f"{mean:.2f} {unit} in {round(self.seconds/self.tries)} s")


@dataclass
class Memory:
    plan: str = "Noch kein Vorschlag"
    last: str = "Noch keine Erfahrung"
    answers: int = 0
    done: int = 0
    executed: int = 0
    stats: dict = field(default_factory=lambda: defaultdict(Result))
    pending: str = ""
    deadline: float = 0
    next_at: float = 0
    trip: tuple | None = None

    def worthwhile(self, action, now, missing):
        """Aus eigenen Erträgen abschätzen, ob die Arbeit vor der Nacht reicht."""
        past = self.stats.get(action)
        if not past:
            return True
        if now<past.retry:
            return False
        time_left = DAY-NIGHT-now%DAY
        if action=="Beeren" and past.yield_total:
            # Erst nach dem ersten Fund kennt die Figur die Sättigung pro Sekunde.
            if missing * past.seconds / past.yield_total > time_left:
                return False
        return past.seconds / past.tries <= time_left

    def learn(self, action, amount, duration, now):
        item = self.stats[action]
        item.tries += 1
        item.seconds += duration
        item.yield_total += amount
        self.done += 1
        if amount > 0:
            item.successes += 1
            item.retry = 0
            unit = {"Beeren":"Barren durch Beeren", "Angeln":"Fisch", "Melken":"Milch",
                    "Mais sammeln":"Mais"}.get(action, action)
            self.last = f"{amount:g} {unit} in {round(duration)} s".replace(".",",")
        else:
            # Nach einer erfolglosen Tour zuerst etwas anderes versuchen.
            item.retry = now + min(DAY, 180*(item.tries-item.successes))
            self.last = f"{action} ohne Ertrag nach {round(duration)} s · erst etwas anderes versuchen"


def available(w,p,b):
    """Spielaktionen, die diese Person im Moment auf der Mutterinsel erwägen kann."""
    free = {node.kind for node in w.nodes if not node.cave and not node.depleted
            and node.kind in ("Holz","Stein","Beeren")
            and (node.kind!="Stein" or node.loose or best(p,"Spitzhacke"))}
    if p.needs.eaten>=p.needs.required:
        free.discard("Beeren")
        free.add("Erkunden")
        if w.reeds:
            free.add("Schilf")
        if w.wild_corn and w.fire_pos:
            free.add("Mais sammeln")
        if held(p,"Schere") and w.count("Schaf"):
            free.add("Wolle")
    if w.stores and versorgung.dairy(w,p):
        free.add("Melken")
    if w.stores and held(p,"Angel"):
        free.add("Angeln")
    missing = p.needs.required-p.needs.eaten
    choices = [a for a in (*JOBS,"Erkunden") if a in free and b.worthwhile(a,w.time,missing)]
    bag = inventory(w,p)
    if bag["Leder"]>=3 and not held(p,"Rucksack"):
        choices.append("Rucksack")
    if not w.stores and bag["Holz"]>=3:
        choices.append("Kiste")
    if not w.fire_pos and not RECIPES["Feuer"].missing(bag):
        choices.append("Feuer")
    if w.fire_pos and not w.fire:
        choices.append("Feuer an")
    if p.weapon and w.stores and w.fire_pos:
        from gehege import hunt_stock
        choices.extend(k for k in ("Kuh","Schaf","Ente") if hunt_stock(w,k)>2)
    if missing<=0:
        if not (w.housing_cost()-bag) and w.plan_housing(p) and not w.bauwahl and (
                w.bauplatz or w.time>=w.baurat_ab):
            choices.append("Haus")
        if best(p,"Spitzhacke"):
            choices.extend(("Eisen holen","Kohle holen","Stein holen"))
        for action in ("Speer","Spitzhacke","Hacke","Axt","Angel","Schaufel","Winterkleidung",
                       "Schmiede","Schere","Eisenschwert","Eisenspitzhacke","Sattel"):
            if action=="Schmiede" and w.forge or action in IRON and not w.forge:
                continue
            if not p.bag[action] and not RECIPES[action].missing(bag):
                choices.append(action)
        if any(f.ripe<=w.time for f in w.fields):
            choices.append("Ernten")
        if w.date[3]!="Winter" and best(p,"Hacke"):
            if bag["Weizensamen"]>=50:
                choices.append("Säen")
            if bag["Maissamen"]>=20:
                choices.append("Mais säen")
        if bag["Mais"]:
            choices.append("Mais entkörnen")
        choices.extend(lagern_ki.optionen(w,p))
        choices.append("Ausruhen")
    return tuple(choices)


def prompt(w,p,b,choices):
    """Keine anderen Gedächtnisse oder unsichtbaren Bewohner auslesen."""
    chat = [f"{name}: {line[:120]}" for _,name,_,line in islice(w.messages,4) if name!=p.name]
    stats = [result.summary(action) for action,result in b.stats.items()]
    senses = []
    if not p.needs.water:
        senses.append("durstig")
    if p.needs.eaten<p.needs.required:
        senses.append("hungrig")
    if p.needs.hearts<2:
        senses.append("verletzt")
    tools = [f"{held(p,k)} {k}" for k in p.bag if held(p,k)>0]
    text = "\n".join((
        f"Du bist {p.name}. Persönlichkeit: {p.personality.title}. {p.personality.description}",
        f"{w.date[3]}, {phase(w.time)[0]}, {w.weather}. Gefühl: {', '.join(senses) or 'satt'}.",
        "Bei mir: " + (", ".join(tools[:10]) or "nichts"),
        "Vorrat: " + (f"{w.chest.food:g} Barren" if w.stores else "noch kein Lager"),
        f"Hier auf der Mutterinsel: {len(w.homes)} fertige Häuser. "
        + ("Feuerstelle vorhanden." if w.fire_pos else "Noch keine Feuerstelle."),
        "Aktuelle Arbeit: " + p.job,
        "Bekannte Entdeckungen: " + ", ".join(sorted(p.mind.learned)[:12]),
        "Meine Erfahrungen: " + ("; ".join(stats) or "noch keine"),
        "Zuletzt: " + b.last,
        "Dorfchat: " + " / ".join(reversed(chat)),
        "Erlaubte Aktionen für dich: " + ", ".join(choices)
    ))
    return [{"role":"system","content":SYSTEM},{"role":"user","content":text}]


def value(w,p,task):
    """Ertrag direkt vor und nach dem Abschluss vergleichen, auch bei geteilten Vorräten."""
    if task=="Beeren":
        return p.needs.eaten
    if task=="Mais sammeln":
        return w.grain["Mais"]+p.bag["Mais"]
    if task=="Wolle":
        return w.werft.wolle+p.bag["Wolle"]
    if task in ("Melken","Angeln"):
        return int(p.cargo==("Milch" if task=="Melken" else "Fisch"))
    return p.bag[task]


def free_to_plan(w,p):
    return (p.needs.alive and not p.manual and not p.cave and not p.forest
            and not p.aboard and not p.carrying and not p.summit and not p.cargo
            and not wildnis.visitor(p) and not w.on_sand(p))


class IslandAI:
    def __init__(self,w,worker):
        self.worker = worker
        self.founders = tuple(w.people[:5])
        self.memory = {p:Memory() for p in self.founders}
        self.enabled = True
        self.online = False
        self.fast = False
        self.busy = ""
        self.seconds = 0
        self.error = ""
        self.retry_at = 0
        self.cursor = 0
        self.request = None
        self.rat = Rat(self)
        self.ratsfrage = None

    @property
    def beraet(self):
        return self.enabled and not self.error and self.rat.aktuell is not None

    @property
    def status(self):
        if not self.enabled:
            return "Ministral pausiert · Beschlüsse warten"
        if self.error:
            return self.error+" · Spielregeln aktiv, der Rat wartet"
        if self.beraet:
            return "Inselrat · "+("vorübergehend 1×" if self.fast else "Beratung läuft")
        if self.fast:
            return "Über 10× · Ministral entscheidet im Inselrat"
        if not self.online:
            return "Ministral 3 3B · wird lokal geladen …"
        return "Ministral 3 3B · lokal aktiv"

    def invalidate(self):
        self.request = None
        self.ratsfrage = None
        self.busy = ""
        self.retry_at = 0
        for b in self.memory.values():
            if b.pending:
                b.plan = "Vorschlag zurückgestellt"
            b.pending = ""
            b.next_at = 0

    def toggle(self):
        self.enabled = not self.enabled
        self.invalidate()

    def nachfolge(self,w):
        """Maximal fünf Modellplätze. Nachfolger beginnen mit eigenen Erinnerungen."""
        frei=[p for p in self.founders if not p.needs.alive and p.name in w.reported_deaths]
        if not frei:
            return
        kandidaten=(p for p in w.people if p not in self.memory and p.needs.alive
                    and not p.manual and w.time-p.born>=w.adult_age)
        gruppe=list(self.founders)
        for alt,neu in zip(frei,kandidaten):
            if self.request and self.request[1] is alt:
                self.request=self.ratsfrage=None
                self.busy=""
            gruppe[gruppe.index(alt)]=neu
            self.memory.pop(alt)
            self.memory[neu]=Memory()
        self.founders=tuple(gruppe)

    def tick(self,w,speed):
        self.nachfolge(w)
        if self.fast != (speed>10):
            self.fast = speed>10
            if self.ratsfrage is None:
                self.invalidate()
        try:
            while True:
                self.receive(w,*self.worker.results.get_nowait())
        except queue.Empty:
            pass
        if not self.enabled or self.request or w.over or time.monotonic()<self.retry_at:
            return
        turn = self.rat.naechste()
        if turn:
            r,p,messages = turn
            token = object()
            try:
                self.worker.jobs.put_nowait((token,messages,r.optionen))
            except queue.Full:
                return
            self.ratsfrage = r
            self.request = token,p,w.time,r.optionen
            self.busy = p.name
            return
        if self.fast or phase(w.time)[0]=="Nacht":
            return
        for _ in self.founders:
            p = self.founders[self.cursor]
            self.cursor = (self.cursor+1)%len(self.founders)
            b = self.memory[p]
            if b.pending and w.time>b.deadline:
                b.pending = ""
                b.plan = "Lage geändert · plant neu"
            if b.pending or w.time<b.next_at or not free_to_plan(w,p):
                continue
            choices = available(w,p,b)
            # Zwei Freiwillige dürfen zusammenarbeiten. Weitere verteilen sich, wenn möglich.
            others = [m.pending or q.task for q,m in self.memory.items()
                      if q!=p and q.needs.alive and not q.manual]
            choices = tuple(c for c in choices if others.count(c)<2) or choices
            if not choices:
                b.next_at = w.time+60
                continue
            token = object()
            try:
                self.worker.jobs.put_nowait((token,prompt(w,p,b,choices),choices))
            except queue.Full:
                return
            self.request = token,p,w.time,choices
            self.busy = p.name
            return

    def receive(self,w,token,action,line,seconds,error):
        if not self.request or token is not self.request[0]:
            return  # Antwort aus alter Runde oder vor der Pause
        _,p,stamp,choices = self.request
        r,self.ratsfrage = self.ratsfrage,None
        self.request = None
        self.busy = ""
        if r and self.rat.runden.get(r.key) is not r:
            return
        if error or action not in choices:
            self.error = error or "Unbekannte Aktion"
            self.online = False
            self.retry_at = time.monotonic()+15
            return
        self.seconds = seconds
        self.online = True
        self.error = ""
        if r:
            self.rat.beitrag(w,r,p,action,line)
            return
        b = self.memory[p]
        b.next_at = w.time+120
        if (not free_to_plan(w,p) or w.time>stamp+MAX_AGE
                or action not in available(w,p,b) or phase(w.time)[0]=="Nacht"):
            return
        b.answers += 1
        b.pending = action
        b.deadline = stamp+MAX_AGE
        show_line = plausible(action,line,w)
        b.plan = action+" · "+(line if show_line else "vorgeschlagen")
        w.say(p,"KI · "+(line if show_line else action))

    def act(self,w,p,state):
        """Nur einen noch passenden Vorschlag am nächsten freien Arbeitsschritt ausführen."""
        b = self.memory.get(p)
        if not b or not b.pending or not self.enabled or self.fast or not self.online:
            return False
        if (state.thirsty or state.carrying or state.night or p in w.meetings
                or state.child or state.hungry and state.food or not free_to_plan(w,p)):
            return False
        action,b.pending = b.pending,""
        if w.time>b.deadline or action not in available(w,p,b):
            b.plan = "Lage geändert · plant neu"
            return False
        if action.startswith(("Haus ","Kiste ")):
            ok = lagern_ki.ausfuehren(w,p,action)
        else:
            ok = w.command(p,action,auto=True)
            if not ok and action=="Haus" and w.bauwahl:
                b.plan="Haus · der Inselrat prüft die Bauplätze"
                p.go("Wartet auf den Bauplatz")
                p.wait=10
                return True
        if ok:
            b.executed += 1
            b.plan = action+" · übernommen"
            b.next_at = max(b.next_at,w.time+90)
            return True
        b.plan = action+" · momentan nicht möglich"
        return False

    def begin(self,w,p,task,target):
        b = self.memory.get(p)
        if b:
            b.trip = (task,target,w.time) if task in JOBS else None

    def finish(self,w,p,task,target,before):
        b = self.memory.get(p)
        if not b or not b.trip or p.work or not p.needs.alive:
            return
        job,original,start = b.trip
        if job!=task or original is not target:
            return
        b.trip = None
        amount = max(0,value(w,p,task)-before)
        b.learn(task,amount,w.time-start,w.time)


def plausible(action,line,w):
    """Im Zweifel nur die Modellwahl zeigen, keine erfundene Begleitgeschichte."""
    roots = {"Holz":("holz","bäum","baum"), "Stein":("stein","geröll","fels"),
             "Beeren":("beer",), "Schilf":("schilf",), "Wolle":("wolle","scher"),
             "Angeln":("angel","fisch"), "Melken":("melk","milch"),
             "Mais sammeln":("mais",), "Erkunden":("erkund","erforsch","umschauen")}
    text = line.casefold()
    if any(word in text for word in ("küche","nachbarinsel","waldinsel","fjordland","gestorben","tot ")):
        return False
    return (any(word in text for word in roots.get(action,(action.casefold(),)))
            and len(line)<110 and (bool(w.homes) or "im haus" not in text))
