"""Zeit, Tagesbedarf und gemeinsamer Vorrat der Insel. Alle Zeiten in Sekunden."""

from dataclasses import dataclass, field


RADIUS = 1_000  # Meter
BEWEGUNG = 10  # Gemeinsamer Faktor für Wege, unabhängig von Uhr und Arbeitszeiten.
LAND_SPEED = 2.0 * BEWEGUNG
RIDE_SPEED = 5.0 * BEWEGUNG
GUARD_SPEED = 2.0 * BEWEGUNG
SWIM_SPEED = 0.5 * BEWEGUNG

DAWN = 2 * 60
DAYLIGHT = 15 * 60
DUSK = 2 * 60
NIGHT = 10 * 60
DAY = DAWN + DAYLIGHT + DUSK + NIGHT

TAGESPHASEN = (
    ("Sonnenaufgang", DAWN),
    ("Tag", DAYLIGHT),
    ("Abend", DUSK),
    ("Nacht", NIGHT),
)
JAHRESZEITEN = ("Frühling", "Sommer", "Herbst", "Winter")

TAGESBEDARF = 3
ESSENSLIMIT = 5
ROH = {"Kuh": 10, "Schaf": 5, "Ente": 2}
GEBRATEN = {"Kuh": 20, "Schaf": 12, "Fisch": 3, "Ente": 4}


def calendar(day_index: int) -> tuple[int, int, int, str]:
    """Der erste Spieltag hat Index 0. Jedes vierte Jahr hat 366 Tage."""
    if day_index < 0:
        raise ValueError("Der erste Spieltag hat den Index 0.")
    zyklen, rest = divmod(day_index, 4 * 365 + 1)
    jahr_im_zyklus = min(rest // 365, 3)
    jahr = zyklen * 4 + jahr_im_zyklus + 1
    tage_im_jahr = 366 if jahr % 4 == 0 else 365
    tag = rest - jahr_im_zyklus * 365
    jahreszeit = JAHRESZEITEN[tag * 4 // tage_im_jahr]
    return jahr, tag + 1, tage_im_jahr, jahreszeit


def phase(t: float) -> tuple[str, float]:
    """Aktuelle Tagesphase und Anteil der bereits verstrichenen Phase."""
    zeit = t % DAY
    for name, dauer in TAGESPHASEN:
        if zeit < dauer:
            return name, zeit / dauer
        zeit -= dauer
    raise ValueError("Ungültige Spielzeit.")


@dataclass
class Needs:
    """Bedarf einer einzelnen Figur. Nahrung in Barren, Wasser in Litern."""

    hearts: int = 2
    eaten: float = 0
    water: int = 0
    credit: float = 0

    @property
    def alive(self) -> bool:
        return self.hearts > 0

    @property
    def required(self) -> float:
        return TAGESBEDARF - self.credit

    def drink(self, source: str) -> bool:
        if not self.alive or self.water or source not in ("Bach", "Quelle", "Brunnen"):
            return False
        self.water = 1
        return True

    def eat(self, amount: float) -> float:
        if not self.alive or amount <= 0:
            return 0
        menge = min(amount, ESSENSLIMIT - self.eaten)
        self.eaten += menge
        return menge

    def hurt(self) -> None:
        self.hearts = max(0, self.hearts - 1)

    def finish_day(self) -> int:
        """Je ein Herz für fehlendes Essen und Wasser verlieren, dann neu zählen."""
        vorher = self.hearts
        if self.eaten < self.required:
            self.hurt()
        if self.water < 1:
            self.hurt()
        # Nur die heute zusätzlich gegessenen Barren gelten für morgen.
        self.credit = max(0, self.eaten - TAGESBEDARF)
        self.eaten = 0
        self.water = 0
        return vorher - self.hearts


@dataclass
class Stock:
    """Die Kiste im Lager. Die Spielwelt prüft die Entfernung und die Feuerstelle."""

    food: float = 0
    lager: list = field(default_factory=list,repr=False,compare=False)

    def harvest(self, needs: Needs, species: str, cooked: bool) -> int:
        """Gesamtertrag einschließlich eines direkt gegessenen rohen Barrens."""
        ertrag = (GEBRATEN if cooked else ROH).get(species, 0)
        if not ertrag or not needs.alive:
            return 0
        if cooked:
            self.food += ertrag
        else:
            bite=needs.eat(1)
            if not bite:
                return 0
            needs.hurt()
            self.food += ertrag - bite
        return ertrag

    def feed(self, needs: Needs, amount: float) -> float:
        gegessen = needs.eat(min(self.food, amount))
        self.food -= gegessen
        return gegessen
