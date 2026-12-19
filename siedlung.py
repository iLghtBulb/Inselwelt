"""Dächer, Brunnen und Landwirtschaft auf der Hauptinsel."""
from dataclasses import dataclass
import math
import random

from ausruestung import best
from insel import terrain, water
from regeln import DAY, calendar
from wege import buildable, free_area
from werkstatt import RECIPES


ROOF_LIFE = {"Schilf": 5, "Ziegel": 10}  # Kalenderjahre
HARVEST_DAY = 160  # Spätsommer im Folgejahr
HINTS = {
    "Schilf": "Am See 3 Schilf schneiden",
    "Blumen": "Eine Blume pflücken",
    "Ofen": "Feuerstelle mit 10 Stein ausbauen",
    "Ziegel": "1 Kohle · 2 Ziegel im heißen Ofen",
    "Schilfdach": "2 Schilf · hält 5 Jahre",
    "Ziegeldach": "2 Ziegel · hält 10 Jahre",
    "Iglu": "Im Winter mit Schaufel bauen",
    "Brunnen": "5 Stein + 2 Holz · Trinkwasser",
    "Turm": "8 Holz + 2 Stein · Aussicht",
    "Mühle": "2 Stein · Weizen zu Mehl mahlen",
    "Säen": "Hacke + 50 Weizensamen · 1 m² in 20 s",
    "Ernten": "Ab Tag 160 im Folgejahr reif",
    "Mahlen": "1 Weizen ergibt 1 Mehl",
    "Wasser holen": "Wasser zum Backen holen",
    "Brot": "1 Mehl + 1 Wasser · 2 Barren",
}
ACTIONS = set(HINTS)
_KOSTEN = {
    "Ofen": {"Stein": 10}, "Mühle": {"Stein": 2},
    "Turm": {"Holz": 8, "Stein": 2}, "Brunnen": {"Stein": 5, "Holz": 2},
    "Ziegel": {"Kohle": 1}, "Ziegeldach": {"Ziegel": 2}, "Schilfdach": {"Schilf": 2},
    "Säen": {"Weizensamen": 50}, "Mahlen": {"Weizen": 1},
    "Brot": {"Mehl": 1, "Wasser": 1},
}
_DAUER = {
    "Schilf": 6, "Blumen": 2, "Ofen": 30, "Ziegel": 30,
    "Schilfdach": 30, "Ziegeldach": 45, "Iglu": 6, "Brunnen": 45,
    "Turm": 60, "Mühle": 15, "Säen": 20, "Ernten": 8, "Mahlen": 10,
    "Wasser holen": 3, "Brot": 25,
}
_BAUTEN = ("Iglu", "Brunnen", "Turm", "Mühle")
_DAECHER = {"Schilfdach": "Schilf", "Ziegeldach": "Ziegel"}


@dataclass(eq=False)
class Field:
    """Ein Feld ist genau einen Quadratmeter groß."""
    pos: tuple
    ripe: float


def harvest_time(now):
    _, tag, tage, _ = calendar(int(now // DAY))
    return (int(now // DAY) + tage - tag + HARVEST_DAY) * DAY


def roof_expiry(start, roof):
    """Gleicher Jahrestag und gleiche Uhrzeit, auch über Schaltjahre hinweg."""
    jahr, tag, _, _ = calendar(int(start // DAY))
    ende = jahr + ROOF_LIFE[roof]
    tage = sum(366 if j % 4 == 0 else 365 for j in range(jahr, ende))
    if tag == 366 and ende % 4:
        tage -= 1
    return start + tage * DAY


class Settlement:
    def init_settlement(self):
        self.oven = False
        self.mill = None
        self.igloos, self.wells, self.towers = [], [], []
        self.fields = []
        self._next_harvest = math.inf
        # Bisher statisches Schilf wird auf der Karte nun als Rohstoff gezeichnet.
        self._ufer = [(x,y) for x,y,name,_ in self.decor if name == "reeds" and not water(x,y)]
        self.decor[:] = [d for d in self.decor if d[2] != "reeds"]
        rng = random.Random(705)
        punkte = [(rng.randint(-960,960), rng.randint(-960,960)) for _ in range(225)]
        self._wiese = [p for p in punkte if terrain(*p) in ("Grasland", "Wiese")][:65]
        self.reeds = self._ufer.copy()
        self.flowers = self._wiese.copy()
        self._erntejahr = self.date[0]
        self._naechster_tag = (int(self.time // DAY)+1) * DAY

    def settlement_tick(self):
        if self.time >= self._naechster_tag:
            self._naechster_tag = (int(self.time // DAY)+1) * DAY
            jahr, _, _, saison = self.date
            if self._erntejahr != jahr:
                self._erntejahr = jahr
                self.reeds = self._ufer.copy()
                self.flowers = self._wiese.copy()
                self.igloos.clear()
                self.revision += 1
            if saison == "Winter" and self.flowers:
                self.flowers.clear()
                self.revision += 1
        if self.time >= self._next_harvest:
            self._next_harvest = min((f.ripe for f in self.fields if f.ripe > self.time), default=math.inf)
            self.revision += 1
            self.log("Der Weizen ist reif.")
        for haus in self.houses:
            if not haus.roof:
                continue
            if not haus.expires:
                haus.expires = roof_expiry(haus.finished, haus.roof)
            if self.time >= haus.expires:
                haus.roof, haus.expires = "", 0
                for p in self.people:
                    if p.inside is haus:
                        self.leave(p)
                        p.go("Dach kaputt")
                self.revision += 1
                self.log(f"Das Dach von {haus.owner} muss erneuert werden.")

    def settlement_duration(self, p, task, target):
        if task == "Iglu" and best(p, "Schaufel") == "Eisenschaufel":
            return 3
        return _DAUER[task]

    def _voraussetzung(self, p, action):
        if action == "Säen":
            if self.date[3] == "Winter":
                return "Im Winter ist keine Aussaat möglich."
            if not best(p, "Hacke"):
                return "Zum Säen fehlt die Hacke."
        if action == "Iglu":
            if self.date[3] != "Winter":
                return "Für ein Iglu fehlt der Winterschnee."
            if not best(p, "Schaufel"):
                return "Für das Iglu fehlt die Schaufel."
        if action == "Ofen" and (not self.fire_pos or self.oven):
            return "Der Ofen steht schon." if self.oven else "Zuerst eine Feuerstelle bauen."
        if action in ("Brot", "Ziegel"):
            if not self.oven or not self.fire_pos:
                return "Zuerst die Feuerstelle zum Ofen ausbauen."
            if not self.fire:
                return "Zuerst das Feuer anzünden."
            if action == "Brot" and not self.stores:
                return "Das Brot braucht eine Kiste oder ein Haus."
        if action == "Mahlen" and not self.mill:
            return "Zuerst eine Mühle bauen."
        if action == "Mühle" and self.mill:
            return "Die Mühle steht schon."
        fehlt = [f"{n-p.bag[k]} {k}" for k,n in _KOSTEN.get(action, {}).items() if p.bag[k] < n]
        if fehlt:
            return "Fehlt · " + ", ".join(fehlt)
        return None

    def _platz_frei(self, pos, action):
        feld=action=="Säen"
        if feld:
            if terrain(*pos) not in ("Grasland", "Wiese") or not free_area(self,pos,1,1):
                return False
            if any(abs(f.pos[0]-pos[0]) < 1 and abs(f.pos[1]-pos[1]) < 1 for f in self.fields):
                return False
        elif not buildable(self,pos,action) or any(math.dist(f.pos, pos) < 12 for f in self.fields):
            return False
        gebaeude = [self.chest_pos, self.fire_pos, self.forge, self.mill, *self.wells,
                    *self.towers, *self.igloos, *(h.pos for h in self.houses)]
        return all(math.dist(pos, ort) >= (12 if feld else 45) for ort in gebaeude if ort)

    def _bauplatz(self, p, action):
        feld=action=="Säen"
        if self._platz_frei(p.pos, action):
            return p.pos
        x,y = p.pos
        for radius in ((1, 2, 3, 5, 15, 40, 90, 180) if feld else (55, 110, 165)):
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)):
                pos = x + dx * radius, y + dy * radius
                if self._platz_frei(pos, action):
                    return pos
        return None

    def settlement_command(self, p, action, auto, fail):
        problem = self._voraussetzung(p, action)
        if problem:
            return fail(problem)
        ziel, objekt, via = p.pos, None, []
        reserviert = [q.target for q in self.people if q is not p and q.task == action]
        if action in ("Schilf", "Blumen"):
            orte = self.reeds if action == "Schilf" else self.flowers
            frei = [ort for ort in orte if ort not in reserviert]
            if not frei:
                if orte:
                    return fail("Hier sammelt schon jemand.")
                return fail(f"{action} gibt es wieder im Frühling.")
            ziel = objekt = self.nearest(p, frei)
        elif action in _DAECHER:
            haeuser = [h for h in self.houses if h.finished <= self.time
                       and not any(q is not p and q.target is h and q.task in _DAECHER for q in self.people)]
            if not haeuser:
                return fail("Kein fertiges Haus verfügbar.")
            objekt = min(haeuser, key=lambda h: (bool(h.roof), math.dist(p.pos, h.pos)))
            ziel = objekt.pos
        elif action == "Ernten":
            reif = [f for f in self.fields if f.ripe <= self.time and f not in reserviert]
            if not reif:
                return fail("Kein reifer Weizen verfügbar.")
            objekt = min(reif, key=lambda f: math.dist(p.pos, f.pos))
            ziel = objekt.pos
        elif action in _BAUTEN or action == "Säen":
            if water(*p.pos):
                return fail("Dafür an Land gehen.")
            ziel = self._bauplatz(p, action)
            if ziel is None:
                return fail("Kein geeigneter Platz in der Nähe.")
        elif action == "Mahlen":
            ziel = self.mill
        elif action in ("Brot", "Ziegel", "Ofen"):
            ziel = self.fire_pos
        elif action == "Wasser holen":
            brunnen = self.nearest(p, self.wells) if self.wells else None
            weg = self.drinking_path(p.pos)
            if brunnen and math.dist(brunnen, p.pos) <= math.dist(weg[-1], p.pos):
                ziel = brunnen
            else:
                ziel, via = weg[-1], weg[:-1]
        else:
            return fail("Unbekannte Aufgabe.")
        self.leave(p)
        p.manual = not auto
        if via:
            p.go(action, ziel, action, objekt, via)
        else:
            self.go_land(p, action, ziel, action, objekt)
        return True

    def settlement_done(self, p, task, target):
        """Erst jetzt abbuchen. Andere Figuren oder ein Jahreswechsel können zuvorkommen."""
        problem = self._voraussetzung(p, task)
        if problem:
            self.log(problem)
            return
        if task in _BAUTEN or task == "Säen":
            if not self._platz_frei(p.pos, task):
                self.log("Der Platz ist inzwischen belegt.")
                return
        if task in ("Schilf", "Blumen"):
            orte = self.reeds if task == "Schilf" else self.flowers
            if target not in orte:
                return
            orte.remove(target)
            p.bag[task] += 3 if task == "Schilf" else 1
        elif task in _DAECHER:
            if target not in self.houses or target.finished > self.time:
                return
            target.roof = _DAECHER[task]
            target.expires = roof_expiry(self.time, target.roof)
        elif task == "Ofen":
            self.oven = True
        elif task == "Ziegel":
            p.bag["Ziegel"] += 2
        elif task == "Mühle":
            self.mill = p.pos
        elif task == "Iglu":
            self.igloos.append(p.pos)
            self.wear_out(p, best(p, "Schaufel"))
        elif task == "Brunnen":
            self.wells.append(p.pos)
        elif task == "Turm":
            self.towers.append(p.pos)
        elif task == "Säen":
            feld = Field(p.pos, harvest_time(self.time))
            self.fields.append(feld)
            self._next_harvest = min(feld.ripe, self._next_harvest)
            self.wear_out(p, best(p, "Hacke"))
        elif task == "Ernten":
            if target not in self.fields or target.ripe > self.time:
                return
            self.fields.remove(target)
            p.bag["Weizen"] += 1
        elif task == "Mahlen":
            p.bag["Mehl"] += 1
        elif task == "Wasser holen":
            p.bag["Wasser"] += 1
        elif task == "Brot":
            self.chest.food += 2
        p.bag.subtract(_KOSTEN.get(task, {}))
        self.learn(p, task)
        self.revision += 1
        info = {"Brot": "Brot gebacken · +2 Barren", "Säen": "1 m² Weizen gesät",
                "Ernten": "Weizen geerntet", "Wasser holen": "Wasser geholt",
                "Blumen": "Blume gepflückt", "Schilf": "+3 Schilf", "Ziegel": "+2 Ziegel",
                "Mahlen": "Weizen gemahlen · +1 Mehl"}
        self.log(f"{p.name} · " + info.get(task, task + " fertig"))

    def settlement_plan(self, p):
        """Erst bestehende Dächer und Ernten versorgen, danach neue Vorhaben."""
        bag = p.bag
        winter = self.date[3] == "Winter"
        aktiv = {q.task for q in self.people if q is not p}
        if any(not h.roof and h.finished <= self.time for h in self.houses) and not aktiv.intersection(_DAECHER):
            if bag["Ziegel"] >= 2:
                return "Ziegeldach"
            if self.oven and self.fire and bag["Kohle"]:
                return "Ziegel"
            if bag["Schilf"] >= 2:
                return "Schilfdach"
            if self.reeds:
                return "Schilf"
        if bag["Mehl"] and self.stores:
            if not bag["Wasser"]:
                return "Wasser holen"
            if self.oven:
                return "Brot" if self.fire else "Feuer an"
        if bag["Weizen"]:
            if self.mill:
                return "Mahlen"
            if "Mühle" not in aktiv:
                return "Mühle" if bag["Stein"] >= 2 else "Stein"
        if "Ernten" not in aktiv and any(f.ripe <= self.time for f in self.fields):
            return "Ernten"
        if not winter and bag["Weizensamen"] >= 50:
            if best(p, "Hacke"):
                return "Säen"
            fehlt = RECIPES["Hacke"].missing(bag)
            return next(iter(fehlt), "Hacke")
        if self.fire_pos and not self.oven and "Ofen" not in aktiv:
            if bag["Stein"] >= 10:
                return "Ofen"
            if bag["Mehl"]:
                return "Stein"
        if winter and not self.igloos and "Iglu" not in aktiv and best(p, "Schaufel"):
            return "Iglu"
        for bau, orte in (("Brunnen", self.wells), ("Turm", self.towers)):
            if not orte and bau not in aktiv and all(bag[k] >= n for k,n in _KOSTEN[bau].items()):
                return bau
        if self.flowers and not bag["Blumen"] and "Blumen" not in aktiv:
            return "Blumen"
        return None
