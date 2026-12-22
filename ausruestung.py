"""Schmiederezepte und Haltbarkeit der Ausrüstung einer Figur."""

DURABILITY = {
    "Schere": 30,
    "Axt": 18,
    "Hacke": 18,
    "Spitzhacke": 6,
    "Steinschwert": 18,
    "Schaufel": 18,
    "Eisenschwert": 54,
    "Eisenschaufel": 54,
    "Speer": 18,
    "Bogen": 24,
    "Angel": 20,
    "Eisenaxt": 54,
    "Eisenhacke": 54,
    "Eisenspitzhacke": 50,
    "Eisenspeer": 54,
    "Eisenpanzer": 6,
}

# Zutaten, Schmiedezeit in Sekunden, Name der Grafik
IRON = {
    "Schere": ({"Eisen": 1}, 25, "shears"),
    "Eisenschwert": ({"Holz": 1, "Eisen": 3, "Kohle": 1}, 40, "ironsword"),
    "Eisenschaufel": ({"Holz": 1, "Eisen": 2, "Kohle": 1}, 30, "ironshovel"),
    "Eisenaxt": ({"Holz": 1, "Eisen": 2, "Kohle": 1}, 30, "ironaxe"),
    "Eisenhacke": ({"Holz": 1, "Eisen": 2, "Kohle": 1}, 30, "ironhoe"),
    "Eisenspitzhacke": ({"Holz": 1, "Eisen": 3, "Kohle": 1}, 45, "ironpick"),
    "Eisenspeer": ({"Holz": 1, "Eisen": 2, "Kohle": 1}, 30, "ironspear"),
    "Eisenpanzer": ({"Eisen": 5, "Kohle": 1}, 60, "armor"),
}


def held(p, name):
    """Nur die am Körper getragenen Exemplare zählen."""
    return max(0,p.bag[name] - getattr(p,"staged",{}).get(name,0) - getattr(p,"freight",{}).get(name,0))


def best(p, name: str | None) -> str | None:
    """Zum Basiswerkzeug die Eisenvariante wählen, sofern vorhanden."""
    if name not in DURABILITY:
        return None
    eisen = "Eisen" + name.removeprefix("Stein").lower()
    if eisen in IRON and held(p,eisen) > 0:
        return eisen
    return name if held(p,name) > 0 else None


def left(p, name: str | None) -> int:
    """Übrige Einsätze des gerade benutzten Exemplars, ohne Ersatzgeräte."""
    if name not in DURABILITY or held(p,name) <= 0:
        return 0
    return max(0, DURABILITY[name] - p.wear[name])


def use(p, name: str | None) -> bool:
    """Genau einen Einsatz verbuchen. True bedeutet, dass ein Exemplar zerbrach."""
    if name not in DURABILITY or held(p,name) <= 0:
        return False
    p.wear[name] += 1
    if p.wear[name] < DURABILITY[name]:
        return False
    # Geborgene Ersatzgeräte können schon abgenutzt sein.
    del p.wear[name]
    p.bag[name] -= 1
    if p.bag[name] == 0:
        del p.bag[name]
    elif getattr(p,"spare_wear",{}).get(name):
        p.wear[name]=p.spare_wear[name].pop()
        if not p.spare_wear[name]:
            del p.spare_wear[name]
    return True
