"""Dächer, Brunnen und Landwirtschaft auf der Hauptinsel."""
from dataclasses import dataclass
import math
import random
from collections import Counter
import versorgung

from ausruestung import best
from insel import terrain, water
from inventar16 import inventory, pay, equip, transport, make_room
from regeln import DAY, LAND_SPEED, NIGHT, calendar
from wege import buildable, free_area
from werkstatt import RECIPES


ROOF_LIFE = {"Schilf": 5, "Ziegel": 10}  # Kalenderjahre
HARVEST_DAY = 160  # Spätsommer im Folgejahr
SEEDS_PER_COB = 20
COBS_PER_FIELD = 4
SOW = {"Säen":"Weizen", "Mais säen":"Mais"}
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
    "Ernten": "Weizen + 10× Saatgut oder 4 Maiskolben",
    "Mahlen": "1 Weizen ergibt 1 Mehl",
    "Wasser holen": "Wasser zum Backen oder Kochen",
    "Brot": "1 Mehl + 1 Wasser · 2 Barren",
    "Mais sammeln": "2 rohe Kolben von der Südwiese",
    "Mais entkörnen": "1 roher Kolben ergibt 20 Maissamen",
    "Mais säen": "Hacke + 20 Maissamen · 1 m² in 20 s",
    "Kessel": "1 Eisen an der Schmiede · wiederverwendbar",
    "Mais kochen": "Feuerstelle, Kessel, Mais + Wasser · 2 Barren",
}
ACTIONS = set(HINTS)
_KOSTEN = {
    "Ofen": {"Stein": 10}, "Mühle": {"Stein": 2},
    "Turm": {"Holz": 8, "Stein": 2}, "Brunnen": {"Stein": 5, "Holz": 2},
    "Ziegel": {"Kohle": 1}, "Ziegeldach": {"Ziegel": 2}, "Schilfdach": {"Schilf": 2},
    "Säen": {"Weizensamen": 50}, "Mahlen": {"Weizen": 1},
    "Brot": {"Mehl": 1, "Wasser": 1},
    "Mais entkörnen": {"Mais": 1}, "Mais säen": {"Maissamen": SEEDS_PER_COB},
    "Kessel": {"Eisen": 1}, "Mais kochen": {"Mais": 1, "Wasser": 1},
}
_DAUER = {
    "Schilf": 6, "Blumen": 2, "Ofen": 30, "Ziegel": 30,
    "Schilfdach": 30, "Ziegeldach": 45, "Iglu": 6, "Brunnen": 45,
    "Turm": 60, "Mühle": 15, "Säen": 20, "Ernten": 8, "Mahlen": 10,
    "Wasser holen": 3, "Brot": 25,
    "Mais sammeln": 6, "Mais entkörnen": 5, "Mais säen": 20,
    "Kessel": 25, "Mais kochen": 20,
}
_BAUTEN = ("Iglu", "Brunnen", "Turm", "Mühle")
_DAECHER = {"Schilfdach": "Schilf", "Ziegeldach": "Ziegel"}


@dataclass(eq=False)
class Field:
    """Ein Feld ist genau einen Quadratmeter groß."""
    pos: tuple
    ripe: float
    crop: str = "Weizen"
    seeds: int = 50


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
        self.cookfire = None
        self.mill = None
        self.igloos, self.wells, self.towers = [], [], []
        self.fields = []
        self.farm_yield = Counter()
        self.grain = Counter()
        self._next_harvest = math.inf
        self._housing_state = None
        # Bisher statisches Schilf wird auf der Karte nun als Rohstoff gezeichnet.
        self._ufer = [(x,y) for x,y,name,_ in self.decor if name == "reeds" and not water(x,y)]
        self.decor[:] = [d for d in self.decor if d[2] != "reeds"]
        rng = random.Random(705)
        punkte = [(rng.randint(-960,960), rng.randint(-960,960)) for _ in range(225)]
        self._wiese = [p for p in punkte if terrain(*p) in ("Grasland", "Wiese")][:65]
        # Die ersten Kolben sind endlich. Weitere wachsen nur nach einer Aussaat.
        self.wild_corn = [(-262,529), (114,512), (289,514)]
        self._wiese = [p for p in self._wiese if p not in self.wild_corn]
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
            crops = sorted({f.crop for f in self.fields if self._next_harvest <= f.ripe <= self.time})
            self._next_harvest = min((f.ripe for f in self.fields if f.ripe > self.time), default=math.inf)
            self.revision += 1
            if crops:
                self.log("Erntereif · " + " und ".join(crops))
        ready = 0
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
            if haus.ready(self.time):
                ready += 1
        state = ready, len(self.people), len(self.reported_deaths)
        if state != self._housing_state:
            self.assign_homes()
            self._housing_state = state

    def settlement_duration(self, p, task, target):
        if task == "Iglu" and best(p, "Schaufel") == "Eisenschaufel":
            return 3
        return _DAUER[task] + transport(self,p,_KOSTEN[task]) if task in _KOSTEN else _DAUER[task]

    def farm_stock(self,p):
        bag=inventory(self,p)
        if self.stores and not p.cave and not p.forest and not p.aboard:
            bag.update(self.grain)
        return bag

    def _voraussetzung(self, p, action):
        if action in SOW:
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
        bag = self.farm_stock(p)
        if action == "Kessel" and not self.forge:
            return "Für den Kessel braucht ihr eine Schmiede."
        if action == "Mais kochen":
            if not self.corn_fire():
                return "Eine einfache Feuerstelle bauen. Der Ofen eignet sich nicht für den Kessel."
            if not self.fire:
                return "Zuerst das Feuer anzünden."
            if not bag["Kessel"]:
                return "Zum Kochen fehlt ein Kessel."
            if not self.stores:
                return "Gekochter Mais braucht eine Kiste oder ein Haus."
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
        fehlt = [f"{n-bag[k]} {k}" for k,n in _KOSTEN.get(action, {}).items() if bag[k] < n]
        if fehlt:
            return "Fehlt · " + ", ".join(fehlt)
        return None

    def corn_fire(self):
        return self.cookfire if self.oven else self.fire_pos

    def _platz_frei(self, pos, action):
        feld=action in SOW
        if feld:
            if terrain(*pos) not in ("Grasland", "Wiese") or not free_area(self,pos,1,1):
                return False
            if any(abs(f.pos[0]-pos[0]) < 1 and abs(f.pos[1]-pos[1]) < 1 for f in self.fields):
                return False
        elif not buildable(self,pos,action) or any(math.dist(f.pos, pos) < 12 for f in self.fields):
            return False
        gebaeude = [self.chest_pos, self.fire_pos, self.cookfire, self.forge, self.mill, *self.wells,
                    *self.towers, *self.igloos, *(h.pos for h in self.houses)]
        return all(math.dist(pos, ort) >= (12 if feld else 45) for ort in gebaeude if ort)

    def _bauplatz(self, p, action, start=None):
        feld=action in SOW
        x,y = start or p.pos
        if self._platz_frei((x,y), action):
            return x,y
        for radius in ((1, 2, 3, 5, 15, 40, 90, 180) if feld else (55, 110, 165)):
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)):
                pos = x + dx * radius, y + dy * radius
                if self._platz_frei(pos, action):
                    return pos
        return None

    def settlement_command(self, p, action, auto, fail):
        tool = "Hacke" if action in SOW else "Schaufel" if action=="Iglu" else None
        if tool and not best(p,tool):
            equip(self,p,tool)
        problem = self._voraussetzung(p, action)
        if problem:
            return fail(problem)
        ziel, objekt, via = p.pos, None, []
        reserviert = [q.target for q in self.people if q is not p and q.task == action]
        if action in ("Schilf", "Blumen", "Mais sammeln"):
            orte = {"Schilf":self.reeds, "Blumen":self.flowers, "Mais sammeln":self.wild_corn}[action]
            frei = [ort for ort in orte if ort not in reserviert]
            if not frei:
                if orte:
                    return fail("Hier sammelt schon jemand.")
                if action == "Mais sammeln":
                    return fail("Alle wilden Kolben sind gepflückt. Mais aus Saatgut anbauen.")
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
                return fail("Keine reifen Felder verfügbar.")
            objekt = min(reif, key=lambda f: math.dist(p.pos, f.pos))
            ziel = objekt.pos
        elif action in _BAUTEN or action in SOW:
            if water(*p.pos):
                return fail("Dafür an Land gehen.")
            ziel = (versorgung.field_site(self,p,action) if auto and action in SOW and self.stores
                    else self._bauplatz(p, action))
            if ziel is None:
                return fail("Kein geeigneter Platz in der Nähe.")
        elif action == "Mahlen":
            ziel = self.mill
        elif action == "Kessel":
            ziel = self.forge
        elif action == "Mais kochen":
            ziel = self.corn_fire()
        elif action == "Mais entkörnen":
            ziel = p.pos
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
        if task in _BAUTEN or task in SOW:
            if not self._platz_frei(p.pos, task):
                self.log("Der Platz ist inzwischen belegt.")
                return
        if task in _DAECHER and (target not in self.houses or target.finished > self.time):
            return
        if task == "Mais kochen" and p.pos != self.corn_fire():
            return
        if task in _KOSTEN:
            cost=Counter(_KOSTEN[task])
            shared=cost & self.grain if self.stores else Counter()
            if not pay(self,p,cost-shared):
                return
            self.grain-=shared
        # Die gemeinsame Saat und die Ernte liegen im Lager. Manuelle Erträge
        # bleiben wie zuvor im persönlichen Inventar.
        basket=self.grain if self.stores and not p.manual else p.bag
        if task in ("Schilf", "Blumen", "Mais sammeln"):
            orte = {"Schilf":self.reeds, "Blumen":self.flowers, "Mais sammeln":self.wild_corn}[task]
            if target not in orte:
                return
            orte.remove(target)
            if task == "Mais sammeln":
                basket["Mais"] += 2
            else:
                p.bag[task] += 3 if task == "Schilf" else 1
        elif task in _DAECHER:
            target.roof = _DAECHER[task]
            target.expires = roof_expiry(self.time, target.roof)
            self.assign_homes()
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
        elif task == "Mais entkörnen":
            basket["Maissamen"] += SEEDS_PER_COB
        elif task == "Kessel":
            basket["Kessel"] += 1
        elif task in SOW:
            crop = SOW[task]
            feld = Field(p.pos, harvest_time(self.time), crop, _KOSTEN[task][crop+"samen"])
            self.fields.append(feld)
            self.farm_yield[task]+=1
            self._next_harvest = min(feld.ripe, self._next_harvest)
            self.wear_out(p, best(p, "Hacke"))
        elif task == "Ernten":
            if target not in self.fields or target.ripe > self.time:
                return
            self.fields.remove(target)
            self.farm_yield["Ernten"]+=1
            if target.crop == "Mais":
                basket["Mais"] += COBS_PER_FIELD
                ertrag = f"+{COBS_PER_FIELD} Maiskolben"
            else:
                basket["Weizen"] += 1
                basket["Weizensamen"] += 10*target.seeds
                ertrag = f"+1 Weizen und +{10*target.seeds} Weizensamen"
        elif task == "Mahlen":
            basket["Mehl"] += 1
        elif task == "Wasser holen":
            p.bag["Wasser"] += 1
        elif task in ("Brot", "Mais kochen"):
            self.chest.food += 2
            self.farm_yield[task]+=2
        self.learn(p, task)
        self.revision += 1
        info = {"Brot": "Brot gebacken · +2 Barren", "Säen": "1 m² Weizen gesät",
                "Wasser holen": "Wasser geholt", "Mais säen": "1 m² Mais gesät",
                "Mais sammeln": "+2 Maiskolben", "Mais entkörnen": "+20 Maissamen",
                "Mais kochen": "Mais gekocht · +2 Barren",
                "Blumen": "Blume gepflückt", "Schilf": "+3 Schilf", "Ziegel": "+2 Ziegel",
                "Mahlen": "Weizen gemahlen · +1 Mehl"}
        self.log(f"{p.name} · " + (ertrag if task=="Ernten" else info.get(task, task + " fertig")))

    def recover_stone(self,p):
        """Nach Verbrauch des Gerölls gezielt nach frei gewordenen Vorräten gehen."""
        if p.cargo or p.carrying or not p.needs.water or p.aboard or p.on_rock:
            return False
        deadline=DAY-NIGHT-self.time%DAY
        choices=[]
        for stack in self.unowned:
            if stack.name not in ("Stein","Spitzhacke","Eisenspitzhacke") or stack.area!="Hauptinsel":
                continue
            distance=math.dist(p.pos,stack.pos)
            if distance/LAND_SPEED+90>deadline or any(q.target is stack for q in self.people):
                continue
            choices.append(stack)
        if not choices:
            return False
        stack=min(choices,key=lambda s:(s.name=="Stein",math.dist(p.pos,s.pos)))
        return make_room(self,p,stack) and self.command(p,"Aufheben",stack,auto=True)

    def stone_plan(self,p,s,action):
        """Zwei Steine für die nächste Picke und bei Bedarf Hilfe für Einsteiger."""
        if not self.houses or s.child or s.hungry or s.thirsty or s.night or s.carrying:
            return action
        recipe=RECIPES.get(action)
        cost=self.housing_cost()["Stein"] if action=="Haus" else recipe.cost.get("Stein",0) if recipe else 0
        if not cost and action not in ("Erkunden","Ausruhen","Schutz"):
            return action
        if action=="Spitzhacke" or not best(p,"Spitzhacke"):
            return action
        if cost:
            if s.bag["Stein"]<cost+2:
                return "Stein"
        elif s.bag["Stein"]<4 and not s.low and not any(
                node.kind=="Stein" and node.loose and not node.depleted for node in self.nodes):
            return "Stein"
        return action

    def settlement_plan(self, p, farming=False):
        """Erst bestehende Dächer und Ernten versorgen, danach neue Vorhaben."""
        bag = self.farm_stock(p)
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
        # Bei zehnfachem Saatgutertrag würde eine automatische Aussaat bis
        # zum letzten Korn die gesamte Insel mit Feldern füllen.
        if not winter:
            for action,crop in SOW.items():
                seed = crop + "samen"
                count=sum(f.crop==crop for f in self.fields)
                target=(4 if crop=="Mais" else 8)*self.mouths_for(p)
                if action in aktiv or count>=target:
                    continue
                if bag[seed] >= _KOSTEN[action][seed]:
                    if bag["Hacke"] or bag["Eisenhacke"]:
                        return action
                    fehlt = RECIPES["Hacke"].missing(bag)
                    return next(iter(fehlt), "Hacke")
                if crop=="Mais" and bag["Mais"] and (count<max(2,self.mouths_for(p)) or bag["Mais"]>1):
                    return "Mais entkörnen"
        if bag["Mais"] and self.stores:
            if bag["Kessel"]:
                if self.corn_fire():
                    if not bag["Wasser"]:
                        return "Wasser holen"
                    return "Mais kochen" if self.fire else "Feuer an"
                if "Feuer" not in aktiv:
                    if not RECIPES["Feuer"].missing(bag):
                        return "Feuer"
                    if bag["Kohle"]:
                        return "Stein"
                    if best(p,"Spitzhacke"):
                        return "Kohle holen"
            elif self.forge and bag["Eisen"] and "Kessel" not in aktiv:
                return "Kessel"
        if self.fire_pos and not self.oven and "Ofen" not in aktiv and (bag["Mehl"] or not farming):
            if bag["Stein"] >= 10:
                return "Ofen"
            if bag["Mehl"]:
                return "Stein"
        if farming:
            return None
        if (self.wild_corn and self.stores and self.fire_pos and not winter and self.forge
                and "Mais sammeln" not in aktiv and not bag["Mais"] and not bag["Maissamen"]
                and not p.mind.knows("Mais sammeln")):
            return "Mais sammeln"
        if winter and not self.igloos and "Iglu" not in aktiv and best(p, "Schaufel"):
            return "Iglu"
        for bau, orte in (("Brunnen", self.wells), ("Turm", self.towers)):
            if not orte and bau not in aktiv and all(bag[k] >= n for k,n in _KOSTEN[bau].items()):
                return bau
        if self.flowers and not bag["Blumen"] and "Blumen" not in aktiv:
            return "Blumen"
        return None
