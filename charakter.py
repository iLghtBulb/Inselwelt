"""Individuelle Eigenschaften und die Entscheidung im Inselrat."""
from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class Personality:
    title: str
    description: str
    courage: int
    caution: int
    curiosity: int
    teamwork: int

    def vote(self, *, food_days, healthy, equipped, volunteers, attacked, danger):
        """Die Gründe im Gespräch folgen denselben Regeln wie die Entscheidung."""
        if not healthy:
            return False, "Ich bin verletzt. Ich bleibe lieber zu Hause."
        if self.title=="Friedlich":
            return False, ("Ich will keinen zweiten Kampf. Wir können das Lager umgehen."
                           if attacked else "Ich bin dagegen. Wir kommen auch friedlich an den Zelten vorbei.")
        if food_days<1:
            return False, "Nein. Erst müssen wir alle satt werden."
        if self.caution>=65 and danger:
            return False, "Bei dem Gewitter fahre ich nicht los. Warten wir ab."
        if self.caution>=65 and food_days<2:
            return False, "Mir ist das zu riskant. Ich will Vorräte für zwei Tage."
        if self.teamwork>=65 and not volunteers and self.courage<65:
            return False, "Allein gehe ich nicht. Wer würde mit mir fahren?"
        # Frühe Zusagen können vorsichtige Nachbarn überzeugen.
        support=min(2,volunteers)*self.teamwork/5
        score=self.courage + self.curiosity/5 + support + (12 if equipped else 0)
        if attacked:
            score+=12
        if score < 31+self.caution*.72:
            return False, "Ich bleibe hier. Wer versorgt sonst unser Dorf?"
        if self.caution>=65:
            return True, "Ich komme mit, wenn wir satt und bewaffnet sind. Ein Boot reicht für uns beide."
        if self.title=="Streitlustig":
            return True, "Ich stimme dafür. Ich gehe mit und stelle mich der ersten Wache."
        if self.curiosity>=75:
            return True, "Ich bin dafür. Ich will den Weg vom Steg zu den Zelten sichern."
        if self.teamwork>=65:
            return True, "Ich komme mit. Wir lassen auf der anderen Seite niemanden zurück."
        return True, "Ich bin dabei. Zusammen trauen wir uns an die Wachen heran."


_PROFILES = {
    "Friedlich": ("Meidet Kämpfe und hilft lieber bei der Versorgung des Dorfes.", 22,82,49,95),
    "Vorsichtig": ("Prüft die Vorräte und lässt sich durch Unterstützung überzeugen.", 51,78,58,87),
    "Neugierig": ("Erkundet die Nachbarinsel und möchte neue Wege ausprobieren.", 80,36,95,73),
    "Mutig": ("Traut sich viel zu und übernimmt bei Gefahr die Führung.", 92,41,64,78),
    "Hilfsbereit": ("Stellt das Dorf an erste Stelle und geht ungern allein ein Risiko ein.", 53,55,56,94),
    "Streitlustig": ("Sucht die Auseinandersetzung und stellt sich früh zur Wahl.", 93,18,58,48),
    "Bedacht": ("Wägt Gefahren ab und wartet auf gutes Wetter und Vorräte.", 39,90,54,77),
}
_FOUNDERS={"Mira":"Friedlich","Finn":"Vorsichtig","Lio":"Neugierig"}


def personality_for(name,parents):
    # Gleiche Personen behalten ihr Profil, ohne das Wetter oder die Erze zu verändern.
    rng=Random("/".join((*parents,name)))
    title=_FOUNDERS.get(name) or rng.choice(tuple(_PROFILES))
    text,*values=_PROFILES[title]
    spread=3 if name in _FOUNDERS else 10
    return Personality(title,text,*(min(100,max(0,x+rng.randint(-spread,spread))) for x in values))
