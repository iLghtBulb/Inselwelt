"""Entscheidungen der Bewohner. Kein Import der Welt, ihrer Rezepte oder Bedarfszahlen."""
from dataclasses import dataclass, field
from collections import Counter


@dataclass
class Mind:
    learned: set = field(default_factory=set)
    recipes: dict = field(default_factory=dict)
    # Pro Leiche die erste Quelle und den Zeitpunkt speichern. Auch die vier
    # gleichnamigen Wachen sind einzelne Personen.
    deaths: dict = field(default_factory=dict)
    sightings: dict = field(default_factory=dict)

    def knows_death(self,name):
        return any(body.name==name for body in self.deaths)

    def expected_residents(self,total,reported=()):
        # Später Geborene kennen die Belegung des Dorfs aus alten Meldungen.
        # Noch nicht gemeldete Funde kennt nur der jeweilige Augenzeuge.
        known={body.name for body in self.deaths if body.sprite!="barbar"}
        known.update(name for name in reported if name!="Barbar")
        return max(1,total-len(known))

    def knows(self, name):
        return name in self.learned or name in self.recipes

    def choose(self, s):
        """Die Sinne liefern Hunger und Durst, keine Tagesgrenzen oder Nährwerte."""
        if s.thirsty:
            return "Trinken" if self.knows("Trinkwasser") else "Wasser prüfen"
        if s.carrying:
            if s.storage and s.flame:
                return "Lager"
            if s.storage:
                return "Zum Vorrat"
        if s.hungry and s.food:
            return "Essen"
        if s.child:
            return "Wohnen" if s.night and s.housing else "Ausruhen"

        if s.hungry and not self.knows("Waffe nötig") and not s.weapon and not s.procuring and s.cattle:
            return "Kuh"
        if not s.storage or not s.flame or not s.weapon:
            # Beim Ausprobieren entstehen Gegenstände. Erst danach kennt man die Zutaten.
            if not s.bag["Holz"]:
                return "Holz"
            if not s.bag["Stein"] and (s.role != 0 or s.storage):
                return "Stein"
            return "Probieren"
        if not s.fire:
            return "Feuer an"
        if s.hungry and s.procuring:
            if s.bag["Angel"] and s.cattle<=2 and s.sheep<=2:
                return "Angeln"
            return "Zum Vorrat"
        if (s.hungry or s.low) and not s.procuring:
            if s.cattle > 2:
                return "Kuh"
            if s.sheep > 2:
                return "Schaf"
            if s.ducks>4:
                return "Ente"
            if s.bag["Angel"]:
                return "Angeln"
            if s.hungry and s.cattle and not s.sheep:
                return "Kuh"
        if s.night:
            if s.housing:
                return "Wohnen"
            return "Ausruhen"

        wool = s.bag["Schere"] or s.bag["Wolle"] or s.bag["Faden"]
        if wool and not s.bag["Angel"] and s.sheep and (s.role == 1 or s.cattle <= 3):
            if not s.bag["Wolle"] and not s.bag["Faden"]:
                return "Wolle"
            if not s.bag["Holz"]:
                return "Holz"
            return "Probieren"
        if s.role == 2 and not s.paddock and s.sheep:
            return "Probieren"

        if not s.my_house and s.space:
            if not s.bag["Holz"]:
                return "Holz"
            if not s.bag["Stein"]:
                return "Stein"
            if self.knows("Haus"):
                missing = Counter(self.recipes["Haus"]) - s.bag
                if missing:
                    return next(iter(missing))
                return "Haus"
            # Beide Baustoffe zusammen ausprobieren, ohne eine Bauanleitung zu kennen.
            return "Probieren"
        if wool and s.role == 1 and not s.bag["Bogen"] and s.sheep:
            if not (s.bag["Wolle"] or s.bag["Faden"]):
                return "Wolle"
            if not s.bag["Holz"]:
                return "Holz"
            return "Probieren"
        if s.role == 2 and not s.boat_planned:
            return "Probieren"
        if s.rain:
            return "Schutz"
        return "Erkunden"
