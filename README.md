# Inselwelt 26 · Auf der Jagd

Ein Linksklick auf die **Lagerkiste** zeigt ihren Inhalt. Bis 50 Meter Entfernung kann die gewählte Figur Gegenstände einlagern oder mitnehmen. Aus der Ferne kannst du sie mit **Hingehen** zur Kiste schicken. Ein Klick auf die **Werft** zeigt die Reiseplanung, ein Klick auf das **Großschiff** die Besatzung und Ladung. Ziehen verschiebt weiterhin die Karte.

Alle Lauf-, Reit-, Schwimm- und Fahrgeschwindigkeiten liegen jetzt beim Zehnfachen der ursprünglichen Werte. Die Bewohner laufen 20 m/s, reiten 50 m/s und schwimmen 5 m/s. Wölfe auf der Mutterinsel jagen mit 25 m/s. Kleine Boote fahren 30 m/s. Die Spieluhr, Arbeitszeiten und Tagesrationen bleiben unverändert.

Mit der lokalen Installation von **Ministral 3 3B** starten Mira, Finn, Lio, Nika und Sami. Unter **KI** oder **Rat** neben der Pausentaste siehst du ihre Pläne. Die fünf teilen sich ein Modell und haben jeweils eigene Erfahrungen für die laufende Runde.

Öffne **C → Inselrat**, um die Beratungen zu verfolgen. Die Bewohner entscheiden über den Bauplatz für jedes Haus, das Zeltlager am Vulkan, die Vorbereitung der Reise nach Fjordland und den Abfahrtstag. Die mit **KI ·** markierten Beiträge geben die Wahl des Modells wieder. Die Spielregeln prüfen Machbarkeit und Sicherheit. Bis 10× plant das Modell auch einzelne Arbeiten. Bei höherem Tempo schaltet das Spiel für Beratungen kurz auf 1× und kehrt danach zum eingestellten Wert zurück.

Unter **I → Lager** findest du die gemeinsame Essenskiste und das private Hauslager der gewählten Figur. Auch Werkzeuge, Rohstoffe und Samen können eingelagert werden. An die Sachen im Haus kommt nur die Person, die dort wohnt. Die Reichweite beträgt 50 m.

Eine Inselsimulation in Python. Mira, Finn und Lio suchen Wasser und Nahrung, bauen Häuser, erkunden die Mine und entscheiden gemeinsam, wohin sie mit dem Boot fahren. Du kannst zuschauen oder ihnen Aufträge geben. Alle Entscheidungen laufen lokal und das Spiel funktioniert offline.

Unter **Dorfleben → Vorräte** siehst du, wie lange das Essen reicht. Zum Winterbeginn strebt das Dorf Vorräte für 30 Tage an. Die Bewohner melken Kühe, ziehen Jungtiere auf und teilen sich die Arbeit auf den Feldern. Bei Platzmangel sammeln sie gemeinsam Material für weitere Häuser und suchen auch außerhalb des Dorfkerns nach Bauland.

Für die erste Reise nach **Fjordland** stimmt das Dorf im Chat ab. Bleiben die Figuren auf **Auto**, können sie selbst ein großes Schiff aus 100 Holz und 400 Stück Stoff bauen. Nach der Heimkehr kann der KI-Inselrat nach sieben Tagen erneut beraten. Die **Werft** zeigt die Zahl der abgeschlossenen Reisen und was vor der nächsten Abfahrt noch fehlt.

Nachts suchen Wölfe im ganzen Wald nach Schafen, Kühen und Pferden. Sie verfolgen auch Bewohner. Die Gejagten fliehen, bewaffnete Bewohner können eingreifen. Jeder getötete Wolf fehlt bis zum Ende der Runde. Unter **Dorfleben** siehst du, wie viele Wölfe noch im Rudel sind. Die **Chronik** zeigt die Jagden auch im Zeitraffer.

Auf häufig genutzten Wegen entstehen **Trampelpfade**. Im Winter erkennst du sie am festgetretenen Schnee. Wenn niemand mehr vorbeikommt, wachsen die Wege nach und nach zu.

## Start unter Windows

Du brauchst Python ab Version 3.10. Öffne im Spielordner ein Terminal und installiere die beiden Bibliotheken.

```powershell
py -m pip install pygame-ce numpy
```

Starte **Starten.cmd** mit einem Doppelklick oder führe `py spiel.py` aus. Mit `py spiel.py --erde` öffnest du direkt die drehbare Erde.

Die portable Installation unter `%LOCALAPPDATA%\Inselwelt` wird automatisch erkannt. Das Spiel startet dafür einen lokalen Ollama-Dienst ohne Cloudzugriff und beendet ihn beim Schließen. Die großen Modelldateien liegen außerhalb des Spiels und sind nicht im ZIP enthalten. Mit `py spiel.py --klassisch` startest du ausdrücklich die Dreiergruppe ohne Modell.

Ohne das portable Programm startet die bisherige Dreiergruppe. Auf einem anderen PC kannst du optional mit vorhandenem Ollama einmalig `ollama pull ministral-3:3b` ausführen und dann mit `py spiel.py --ministral` den lokalen Dienst auf 127.0.0.1 am Port 11434 verwenden. Das Spiel lädt selbst keine Modelle herunter.

## Steuerung

- Klicke oben rechts auf **Zeitraffer** oder drücke **T**. Gib eine ganze Zahl von 1 bis 6000 ein. **Enter** oder **OK** bestätigt das Tempo, **Esc** verwirft die Eingabe. Die Farbe schätzt den Rechenaufwand von Hellgrün bis Dunkelrot. Mit der Leertaste pausierst du die Runde.
- Wähle rechts eine Figur aus. Unten findest du **Auto**, **Inventar**, **Folgen** und **Daten**. Unter **Daten** findest du auch Aufträge, Werkstatt, Schmiede, Dorf & Feld und Wissen. Die Tierbilder neben den Koordinaten zeigen dir die Herden.
- Über **?** erreichst du die Erde (**E**), die Ortsnamen (**M**) und die Haigrenze (**K**). Das Spiel läuft ohne Ton.
- Unter **Tote** siehst du die Todesursache und die letzte Tätigkeit. Unter **Dorfleben** siehst du, was für Nachwuchs fehlt und wie viele Tiere geschützt sind.
- Ein Rechtsklick auf ein Fundstück lässt die ausgewählte Figur den Gegenstand holen. Im Automatikmodus sammeln die Figuren selbst Dinge ein und nutzen gesattelte Pferde für längere Wege.
- **V** öffnet die Werft. Mit **Pause bei Abfahrt** hält der Zeitraffer an, wenn das Schiff ablegt. Die Kamera folgt den Reisenden.
- **L** öffnet das große Schiff. Einschließlich der Person am Steuer können 100 Personen mitfahren. Dazu kommen 50 Tiere, 50 Warenplätze und beliebig viel Essen. Im Hafen kannst du einladen und ausladen.
- **B** zeigt alle Bodenstapel. Beim Herauszoomen verschwinden automatisch abgelegte Überschüsse aus der Ansicht. Sie bleiben am Fundort verfügbar.
- **G** öffnet den Atlas von Fjordland mit neun Kamerazielen. Die 100 km zum Ostkap dauern rund 2,5 Spieltage. Du kannst auch selbst eine Figur auf dem großen Schiff wählen und auf **Überfahrt starten** klicken. Pro Person brauchst du 12 Barren für die Hinfahrt.
- **I** öffnet das Inventar. Lege Dinge ab, hebe sie auf oder nähe aus drei Leder einen Rucksack für acht zusätzliche Gegenstände.
- Unter **Werkstatt → Freies Gehege zeichnen** wählst du zwei Ecken. Am Tor öffnet oder schließt ein Linksklick den Durchgang. Mit einem Rechtsklick legst du Futter aus.
- Unter **Dorf & Feld** kannst du Mais anbauen, einen Kessel schmieden und an einer einfachen Feuerstelle Mais kochen.
- Zeige auf eine beliebige Stelle der Erde und zoome mit dem Mausrad bis zu 48-fach hinein. Auch über dem offenen Meer bleibt die Kamera dort, wo du hinzoomst.
- Ziehe die Ansicht mit gedrückter linker Maustaste oder nutze die Pfeiltasten. Zwei Pfeile gleichzeitig bewegen die Kamera diagonal. **Pos1** bringt dich zur Übersicht zurück.
- Mit der Leertaste pausierst du die Simulation. Mit **C** öffnest du den Chat.
- Über **Planeten** findest du die Sonne und die anderen Planeten. **Karte** bringt dich zu den Inseln zurück.

Eine Runde endet beim Schließen des Fensters. Spielstände lassen sich noch nicht speichern.

Mehr zu den Spielregeln und den bisherigen Versionen findest du in der [Spielanleitung](Liesmich.md). Die automatischen Tests startest du mit `py -m unittest -q`.
