# Inselwelt 13 · Unter dem Sternenhimmel

Eine Inselsimulation in Python. Mira, Finn und Lio suchen Wasser und Nahrung, bauen Häuser, erkunden die Mine und entscheiden gemeinsam, wohin sie mit dem Boot fahren. Du kannst zuschauen oder ihnen Aufträge geben. Alle Entscheidungen laufen lokal und das Spiel funktioniert offline.

## Start unter Windows

Du brauchst Python ab Version 3.10. Öffne im Spielordner ein Terminal und installiere die beiden Bibliotheken.

```powershell
py -m pip install pygame-ce numpy
```

Starte **Starten.cmd** mit einem Doppelklick oder führe `py spiel.py` aus. Mit `py spiel.py --erde` öffnest du direkt die drehbare Erde.

## Steuerung

- Mit dem Mausrad zoomst du vom Dorf bis zur Erde. Halte die linke Maustaste gedrückt und ziehe, um die Ansicht zu bewegen.
- Mit der Leertaste pausierst du die Simulation. Mit **C** öffnest du den Chat.
- Über **Planeten** findest du die Sonne und die anderen Planeten. **Karte** bringt dich zu den Inseln zurück.

Eine Runde endet beim Schließen des Fensters. Spielstände lassen sich noch nicht speichern.

Mehr zu den Spielregeln und den bisherigen Versionen findest du in der [Spielanleitung](Liesmich.md). Die automatischen Tests startest du mit `py -m unittest -q`.
