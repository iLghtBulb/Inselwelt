# Inselwelt 26 · Auf der Jagd

Starte das Spiel unter Windows mit einem Doppelklick auf **Starten.cmd**. Mira, Finn und Lio spielen von selbst, auch wenn du nur zuschaust. Es gibt am Anfang weder einen Dorfplatz noch Wege, Brücke, Feuer, Kiste oder Werkzeuge. Die Figuren treffen ihre Entscheidungen lokal. Das Spiel benötigt keine Verbindung zum Internet und keinen API-Schlüssel. Beim Schließen endet die Runde. Spielstände lassen sich noch nicht speichern.

## Neu in Version 26

Ein Linksklick auf die **Lagerkiste** zeigt ihren Inhalt. Bis 50 Meter Entfernung kann die gewählte Figur Gegenstände einlagern oder mitnehmen. Aus der Ferne kannst du sie mit **Hingehen** zur Kiste schicken. Ein Klick auf die **Werft** zeigt die Reiseplanung, ein Klick auf das **Großschiff** die Besatzung und Ladung. Ziehen verschiebt weiterhin die Karte.

Alle Lauf-, Reit-, Schwimm- und Fahrgeschwindigkeiten liegen jetzt beim Zehnfachen der ursprünglichen Werte. Die Bewohner laufen 20 m/s, reiten 50 m/s und schwimmen 5 m/s. Wölfe auf der Mutterinsel jagen mit 25 m/s. Kleine Boote fahren 30 m/s. Die Spieluhr, Arbeitszeiten und Tagesrationen bleiben unverändert.

## Neu in Version 25

Die Bewohner sind zu Fuß und im Sattel zehnmal so schnell wie bisher. Sie gehen 20 Meter oder reiten 50 Meter pro Spielsekunde. Für 100 Meter auf einem freien Weg brauchen sie also fünf Sekunden zu Fuß oder zwei Sekunden zu Pferd. Schwimmen, Bootsfahrten, Arbeiten und die Spieluhr behalten ihr bisheriges Tempo.

## Neu in Version 24

### Hauslager und Essenskiste

Wähle die Figur, drücke **I** und öffne **Lager**. Auf der Mutterinsel kannst du bis 50 m vom Lager entfernt Dinge einlagern und entnehmen. Auch eigene Bodenstapel in bis zu 50 m Entfernung sind verfügbar. Ist das Lager zu weit entfernt, kannst du die Figur dorthin schicken. Klicke anschließend auf **Auto**, damit sie wieder selbst plant.

- **Mein Haus · privat** gehört der fest eingezogenen Person. Gäste können den Inhalt weder sehen noch mitnehmen. Bei einem Bewohnerwechsel bleibt das alte Fach verschlossen.
- **Essenskiste · alle** nimmt außer Essen auch Holz, Werkzeuge, Saatgut und andere Dinge auf. Was hier liegt, kann jeder im Dorf abholen. Die Haltbarkeit bleibt erhalten. Bei **Max.** nimmt die Figur nur so viel mit, wie sie tragen kann.
- Die KI kann erreichbare Dinge ins Lager legen und wieder holen. Beim Heimkommen verstauen Bewohner auch Ersatzwerkzeuge und Wertsachen. An der Kiste teilen sie Überschüsse. Vor dem Verarbeiten müssen sie eingelagerte Materialien wieder herausnehmen.
- Zum Nähen eines **Rucksacks** kann die Spitzhacke in der Hand bleiben. Es zählen drei Lederstücke aus der Hand, eigenen Ablagen auf derselben Insel und frei verfügbarem Leder bis 50 m. Anderen Figuren gehörende Ablagen bleiben geschützt. Der Rucksack erweitert den einen normalen Platz auf neun. Der Schwertplatz bleibt separat.

### Was der Rat entscheidet

Öffne **C → Inselrat**. Der Reihe nach sieht jede Figur die bisherigen Argumente und entscheidet selbst. Bei unterschiedlichen Meinungen hat die erste Person das Schlusswort und darf ihre Stimme ändern. Jede Person zählt genau einmal. Für einen Beschluss braucht es mehr als die Hälfte der Stimmen.

1. **Hausbau**. Sobald ein automatischer Bau ansteht, prüft das Spiel die verfügbaren Flächen. Der Rat vergleicht Entfernung zum Lager, Zugang zu Trinkwasser und freien Raum. Gelbe Umrisse zeigen die vorgeschlagenen Plätze auf der Karte, ein grüner den gewählten. Ist der Platz inzwischen belegt, wird neu beraten. Ohne Mehrheit oder bei der Wahl „Abwarten“ wartet das Dorf mindestens einen Tag.
2. **Zeltlager**. Nach der Entdeckung wählen die Mitglieder zwischen Angriff, Verschieben um vier Tage und dauerhaftem friedlichem Umgehen. Ein Angriff braucht zusätzlich zwei einsatzfähige Freiwillige. Wer selbst angegriffen wird, kann sich verteidigen.
3. **Fjordland**. Erst geht es um die Vorbereitung. Wenn Schiff und Proviant bereitstehen, stimmen die Mitglieder über die Abfahrt heute oder morgen, Vertagung oder Absage ab. Mindestens zwei Freiwillige müssen sich auf denselben Tag einigen. Für die Abfahrt werden Wetter, Versorgung, Verfügbarkeit und Besatzung geprüft. Die Rundreise umfasst auch die Rückfahrt.

Die Mitglieder beraten auch bei hohem Zeitraffer. Oberhalb von 10× wechselt das Spiel für die Beratung automatisch auf 1×. Die eingetippte Zahl bleibt gespeichert. Bei pausiertem Modell oder einem Fehler warten neue Beschlüsse auf gültige Antworten. Die KI-Plätze verstorbener Mitglieder können nach dem Bekanntwerden ihres Todes an andere Erwachsene gehen. Sie beginnen mit eigenen Erinnerungen.

## Das lokale Modell

Mit Ministral starten **Mira, Finn, Lio, Nika und Sami**. Bei **1×** kannst du ihre Gespräche am besten verfolgen. Öffne **KI** neben der Pause. Grün bedeutet, dass das Modell lokal antwortet. Gelb zeigt den Start oder eine Störung an. Du kannst die KI dort pausieren oder fortsetzen. Die Spielzeit steuerst du weiter mit der Leertaste.

Die fünf teilen sich ein Sprachmodell. Es beantwortet ihre Anfragen der Reihe nach. Jede Figur bekommt ihre eigene Persönlichkeit, ihre Erfahrungen, ihre Ausrüstung und die öffentlichen Chatnachrichten. **KI ·** markiert die vom Modell formulierten Vorschläge. Sie können bei veränderter Lage verfallen. Bei der nächsten passenden Gelegenheit setzt die Figur ihren Plan um, wenn der Auftrag noch möglich ist.

Die fünf Figuren können unter anderem sammeln, Werkzeuge bauen, in der Mine Rohstoffe suchen, Felder bearbeiten und Dinge lagern. Das Modell entscheidet aus den aktuell möglichen Aktionen. Wegfindung, Versorgung, Gefahr und die Ausführung der Beschlüsse laufen nach Spielregeln. Während das Modell nachdenkt, arbeiten die Figuren weiter. Manuelle Aufträge haben Vorrang. Weitere Bewohner außerhalb des Rats nutzen die Spielregeln.

Beim Sammeln merkt sich jede Figur, was sie wirklich erhalten und wie viel Zeit sie dafür gebraucht hat. Bei Beeren schätzt sie danach anhand der eigenen Erfahrung, ob der Hunger vor der Nacht zu stillen ist. Nach einer erfolglosen Tour versucht sie vorübergehend etwas anderes. Der nächste Vorschlag berücksichtigt diese Erfahrungen. Die Werte gehören nur zu dieser Runde. Das Sprachmodell selbst bleibt unverändert.

Über **10×** oder bei einer Störung übernehmen die Spielregeln die Alltagsarbeit. Zurück bei 1× bis 10× werden wieder individuelle Arbeitspläne angefragt. Beim Wechsel in eine neue Runde beginnen alle mit einem leeren Erfahrungsspeicher.

## Neu in Version 22

Klicke oben rechts auf die Zahl oder auf **Ändern**. Alternativ drückst du **T**. Tippe eine ganze Zahl von 1 bis 6000 ein und bestätige mit **Enter** oder **OK**. So kannst du auch mit 37× spielen. Mit **Esc** behältst du das alte Tempo. Während du tippst, steht die Spielzeit still. War die Runde schon vorher pausiert, bleibt sie es.

Die Zahl zeigt den geschätzten Rechenaufwand in sieben Farben von Hellgrün über Dunkelgrün, Gelbgrün, Gelb, Orange und Hellrot bis Dunkelrot. Bei drei aktiven Bewohnern wechseln die Stufen bei 2×, 10×, 30×, 100×, 600× und 2000×. Größere Dörfer erreichen die höheren Stufen früher. Die Anzeige schätzt den Aufwand anhand der Einwohnerzahl und des Tempos. Sie misst keine CPU-Auslastung.

## Neu in Version 21

Wo die Bewohner oft entlanglaufen oder reiten, entstehen Trampelpfade. Achte zum Beispiel auf die Wege von den Häusern zum Brunnen und zur Furt. Am Ufer enden die Spuren. Im Winter erkennst du die Wege am festgetretenen Schnee.

Die Wege entstehen auch bei Zeitraffer und außerhalb deines Bildausschnitts. Wenn niemand mehr einen Weg benutzt, verblasst er allmählich. Nach spätestens 60 Spieltagen ist er verschwunden.

## Neu in Version 20

### Wie weit reicht das Essen?

Öffne **Dorfleben → Vorräte**. Dort siehst du den Tagesbedarf, die Reichweite des Lagers, die angebauten und reifen Flächen und die bisherigen Erträge aus Milch, Brot und gekochtem Mais. Mit der Leertaste kannst du die Zeit auch in dieser Ansicht anhalten. Der Proviant für das Schiff zählt getrennt.

Im Sommer beginnen die Bewohner, den Vorrat für den Winter aufzustocken. Das Ziel sind **30 Tage** bei drei Barren pro Person und Tag. Sie beschaffen auch im Winter weiter Nahrung. Gegen Winterende sinkt das Ziel auf eine Woche. Wie weit das Dorf kommt, hängt unter anderem von der Größe der Herden und der Zahl der Helfer ab.

Bei der automatischen Feldarbeit teilen sich die Bewohner Saatgut, Ernte und Mehl im Lager. So kann eine Person säen, eine andere ab Tag 160 im Folgejahr ernten und eine dritte das Essen zubereiten. Sie legen mit wachsender Bevölkerung weitere Beete an. Im Winter bleibt die Aussaat gesperrt.

Unter **Daten → Dorf & Feld → Kuh im Gehege melken** kannst du selbst eine Figur zum Melken schicken. Jede ausgewachsene Kuh in einem geschlossenen Gehege gibt höchstens einmal am Tag Milch. Erst wenn die Figur sie ins Lager bringt, kommen **drei Barren** hinzu. Zwei ausgewachsene Kühe oder Schafe können in einem geschlossenen Gehege mit Platz für Nachwuchs ein Kalb oder Lamm bekommen.

### Platz für weitere Häuser

Ab fünf fertigen Häusern können mehrere Erwachsene gemeinsam Holz, Stein und Schilf zum Lager bringen. Unter **Dorfleben** siehst du den gemeinsamen Beitrag zum nächsten Haus. Der Bau kostet insgesamt 20 Holz, 30 Stein und 2 Schilf und dauert fünf Tage. Ist der Dorfkern voll, suchen die Bewohner weiter draußen einen freien Bauplatz.

### Wann fährt das Schiff wieder?

Nach der Rückkehr besprechen die Bewohner mit Ministral frühestens nach sieben Tagen und im klassischen Spiel ab dem nächsten Frühjahr, ob sie erneut nach Fjordland segeln. Sie verwenden dasselbe Schiff. Für eine weitere automatische Reise müssen mindestens zwei Erwachsene abfahren können, mindestens ein Erwachsener muss zurückbleiben und im Lager muss nach dem Beladen noch Essen für sieben Tage liegen. Bei Gewitter warten sie. **Werft** oder **V** zeigt die bisherigen Reisen und den nächsten Schritt an.

## Neu in Version 19

### Auf der Karte

Die Navigation oben links führt zur **Mutterinsel**, in die **Mine**, nach **Fjordland**, zur **Werft** und zum **Schiff**. Mit der Taste oben in der Mitte oder der Leertaste pausierst du die Runde.

Links zeigt das Thermometer Wetter und Temperatur. Oben rechts auf der Karte findest du die Koordinaten am Mauszeiger, das Lager, die Feuerstelle und die Tiere. Klicke ein Tierbild an, um die Tiere dieser Art nacheinander zu sehen.

Wähle rechts einen Bewohner. Unter der Karte findest du **Auto**, **Inventar**, **Folgen** und **Daten**. In der Mine und auf dem Globus liegen diese Tasten rechts. **Daten** öffnet das Profil der Figur. Hier findest du auch Aufträge, Werkstatt, Schmiede, Dorf & Feld und Wissen.

### Warum wächst mein Dorf gerade nicht?

Unter **Dorfleben** stehen Wohnplätze, Essensvorrat und der aktuelle Grund, falls kein Nachwuchs möglich ist. Jede Person braucht ein eigenes Haus. Mehrere Erwachsene können sich auf das nächste Haus vorbereiten. Sie suchen abgelegte Spitzhacken, holen freie Steine und legen Material für Ersatzwerkzeug zurück. Der Hausbau dauert weiterhin fünf Tage.

### Wann legt das Schiff ab?

**Werft** oder **V** zeigt, was für die erste Reise noch fehlt. Die Bewohner suchen nach abgelegten Scheren und Ersatzmaterial. Wenn das Dorf sonst hungert, kann die Werft unverladenen Proviant zurückgeben. Die Besatzung füllt ihn vor der Abfahrt wieder auf. Nach der Heimkehr stehen das Abfahrtsdatum und das Rückkehrdatum im Werftfenster. Mit **Pause bei Abfahrt** verpasst du auch im Zeitraffer den Aufbruch nicht.

### Fundstücke

Drücke **B** oder zoome heran. Ein Rechtsklick auf ein Fundstück schickt die gewählte Figur dorthin. Im Inventar kannst du Gegenstände in Reichweite direkt aufheben. Fehlt Platz, lege etwas ab oder nähe einen Rucksack. Im Automatikmodus nehmen die Figuren brauchbare eigene und herrenlose Dinge in der Nähe mit. Lockfutter in Gehegen bleibt für die Tiere liegen.

## Das große Schiff

### Personen und Fracht

Drücke **L** oder wähle **Schiff** in der Werft. Das Menü hält die Spielzeit an. Die vier Bereiche haben getrennte Kapazitäten.

- **Personen** umfasst 100 Plätze einschließlich der Person am Steuer. Wähle einzelne Reisende oder **Alle einsteigen**. Schließe das Menü, damit sie zum Schiff gehen. Öffne es mit **L** erneut, sobald alle an Bord sind.
- **Tiere** nimmt bis zu 50 freie Tiere auf. Tiere mit Reiter, auf der Flucht oder in einem laufenden Auftrag bleiben an Land.
- **Waren** hat 50 Plätze. Bis zu 1.000 Samen einer Sorte oder 1.000 Fäden belegen jeweils einen Platz.
- **Essen** hat keine Obergrenze. Der Proviant wird während der Fahrt verbraucht. Lebensmittel belegen keine Warenplätze.

An beiden Anlegern kannst du **1**, **10** oder **Alle** wählen und die jeweilige Menge einladen oder ausladen. Wähle eine Figur aus, um ihre Vorräte zu sehen. Ausgeladene Waren liegen am Steg. Übrige Ladung bleibt bis zum Ausladen an Bord.

### Was liegt auf dem Boden?

Bei vollem Inventar legen die Bewohner Überschüsse ab. Nach der Jagd bleibt oft Leder liegen, nach dem Holzfällen sind es Baumsamen. Zoome heran oder drücke **B**, um alle Ablagen zu sehen. Zeige mit der Maus auf einen Stapel, um Inhalt und Menge zu prüfen. Bewusst abgelegte Gegenstände und Futter für die Tiere bleiben auch in der Übersicht sichtbar.

## Die Reise nach Fjordland

### Wie fährt das Dorf von selbst nach Fjordland?

Lass mindestens zwei Erwachsene auf der Hauptinsel auf **Auto**. Öffne **Werft** mit **V**, auf der Karte oder im Atlas unter **Fjordland**. Dort siehst du, wer mitfahren möchte und wer lieber wartet. Du kannst auch den Materialvorrat prüfen und Aufträge fürs Handwerk geben.

Mit **Pause bei Abfahrt** hält der Zeitraffer an, sobald die Besatzung ablegt. Die Kamera springt zum Schiff. Mit der Leertaste geht es weiter. Der Schalter ist anfangs ausgeschaltet.

Die Bewohner achten bei der Abstimmung auf Wohnraum, Vorräte, Schafe und eine Schmiede. Der Bau beginnt, wenn mindestens zwei Figuren zustimmen und die Ja-Stimmen in der Mehrheit sind. Sonst besprechen die Bewohner die Reise später noch einmal.

### Vom Schaf zum Segel

Das große Schiff braucht **100 Holz und 400 Stück Stoff**. Die Bewohner teilen sich die Arbeit.

1. Mit einer Schere holen sie pro Schur eine Wolle. Für das Segel sind **400 Schuren** nötig. Dasselbe Schaf kann alle zwei Spieltage erneut geschoren werden.
2. Aus einer Wolle entstehen in vier Minuten **1.000 Fäden**.
3. Für die gemeinsame Nähmaschine brauchen sie zusätzlich **vier Stück Werkholz**. An der Maschine verarbeitet eine Figur 1.000 Fäden in drei Minuten zu einem Stück Stoff. Die Zeiten gelten für ausgeruhte Figuren.

Wenn du mithelfen möchtest, wähle eine Figur auf der Hauptinsel aus. Sie kann Holz, Werkholz, Wolle, ganze Bündel mit je 1.000 Fäden und fertigen Stoff an die Werft liefern.

### Die Überfahrt zum Ostkap

Für die erste Reise sammeln die Bewohner mindestens **24 Barren** aus dem Nahrungsüberschuss und dem Proviant an Bord. Mindestens zwei satte Erwachsene mit Trinkwasser treffen sich am Westufer. Wer zwei Herzen hat, bekommt Vorrang. Mit einem Herz darf man ebenfalls mitfahren. Sind Kinder auf der Insel, bleibt mindestens ein Erwachsener bei ihnen. Wenn der Vorrat reicht, können bis zu 100 Personen mitfahren. Bei Gewitter warten sie. Im Herbst und Winter brauchen sie Winterkleidung. Für jede Person sind 12 Barren und Wasser für 4 Tage eingeplant. Bei 100 Personen sind das 1.200 Barren für die Hinfahrt. Nach dem Besuch im Dorf am Ostkap ergänzt die Mannschaft dort den Proviant für die Rückfahrt.

Das ursprüngliche Schiffstempo lag bei **4,5 Knoten** (rund 8,3 km/h). Bei einer [Versuchsfahrt des Wikingerschiffsmuseums in Roskilde](https://www.vikingeskibsmuseet.dk/en/professions/boatyard/experimental-archaeological-research/sailing-trials/trial-voyages) erreichte der Nachbau *Ottar* diesen Durchschnitt auf einer Teilstrecke von 147 Seemeilen mit leichtem Rückenwind. In Version 26 fährt es mit **45 Knoten**. Für 100 km braucht es bei **1× etwa 72 Minuten**, also rund **2,5 Spieltage**. Die Crew nimmt pro Person vier Tagesrationen mit, damit auch eine späte Abfahrt abgedeckt ist.

### Selbst eine Fahrt starten

1. Nach der Heimkehr kannst du das große Schiff wieder benutzen. Lass eine bis 100 Figuren über **L** oder per Rechtsklick einsteigen. Pro Person brauchst du 12 Barren. Die kleinen Boote bleiben für Fahrten rund um die Inseln und auf den Seen.
2. Wähle **Schiff → Überfahrt starten**. Alternativ kannst du die Reise mit einer Figur an Bord im Atlas starten.
3. Am Ostkap besuchen Figuren auf **Auto** das Dorf. Per Rechtsklick kannst du sie auf Erkundung schicken. Für die Rückfahrt müssen alle lebenden Mitreisenden zu Fuß bis auf 300 m an den Steg kommen. Wähle **Fjordland → Zurück zur Insel**.

## Neu in Version 16

### Der Kontinent Fjordland

**Fjordland** oder **G** öffnet den Atlas. Klicke auf eine Zahl oder einen Ortsnamen, um mit der Kamera dorthin zu springen. **Auf der Erde zeigen** zeigt die Lage auf dem Globus. Mit **Pos1** oder **Karte** kommst du zur Inselgruppe zurück. Die offenen Meeresflächen ändern sich mit dem Ort. Es gibt keine gespiegelten Bildhälften mehr.

Der Kontinent hat rund 24,7 Millionen km² Landfläche. Die kürzeste Strecke von der Westküste zum Ostkap beträgt 100 km. In der Steppe ziehen Bisons und Wildpferde umher. Auf dem Wolkengrat findest du Bergziegen, auf dem Blausee Enten und in den Wäldern Beeren, Wölfe und Bären. Vögel ziehen über die Landschaft. Die Goldwüste liegt südlich der großen Seen. Fahre mit der Maus über ein Tier, um seinen Namen zu lesen.

Die Simulation berechnet entfernte Tiergruppen erst in der Nähe einer Kamera oder eines Reisenden. Die Herden bleiben an ihre Landschaft gebunden. Die Dörfer rechnen Ernten und Nachwuchs auch ohne Zuschauer weiter. Ihre Bewohner folgen einfacheren Tagesabläufen als die Inselbewohner. Die Küstenleute und die Bauern am Weidenhof versorgen Gäste. Im Lager Rotfels greifen Barbaren an. Wölfe laufen mit 27 m/s und treffen für ein Herz. Bären laufen mit 13,5 m/s und treffen für zwei Herzen.

Die Bauern am Ostkap geben Reisenden Mais mit, solange sie Vorräte haben. In der Nähe des Hafens findest du westlich im Wald Raubtiere.

### Inventar, Wohnplätze und Weiden

- **Inventar** oder **I** zeigt getragene Gegenstände und Bodenstapel bis 50 m Entfernung. Ein Schwert hat einen eigenen Platz. Daneben ist ein Platz frei. Ein Rucksack aus drei Leder bringt acht weitere Plätze. Getragene Kleidung und Rüstung haben eigene Plätze. Jagdbeute belegt einen normalen Platz. Bis zu 1.000 Samen einer Sorte belegen einen Platz.
- **Ablegen** legt einen Gegenstand bei der Figur ab. Bei Saatgut wählst du zwischen einem Samen und einem Stapel. Eine andere Figur kann die Sachen aufheben. Das gilt auch für Gegenstände in einem beleuchteten Teil der Mine.
- Überschüsse bleiben als Stapel am Fundort liegen. Beim Bauen können die Figuren eigene Baustoffe auf derselben Insel heranschaffen. Das kostet zusätzliche Arbeitszeit. Über das Meer nehmen sie nur ihre Ausrüstung und die Bootsladung mit.
- Pro Haus gibt es einen Wohnplatz. Besuch ist möglich. Ein Kind braucht ein freies Haus. Unter **Dorfleben** siehst du die Belegung.
- **Werkstatt → Freies Gehege zeichnen** erlaubt rechteckige Gehege auf freiem Boden der Hauptinsel. Klicke zwei gegenüberliegende Ecken an. Vor dem zweiten Klick siehst du den Holzbedarf von zwei Holz pro Meter. Mit **Esc** brichst du ab.
- Mit einem Linksklick auf das Tor öffnest oder schließt du es. Ein Rechtsklick öffnet das Tor und legt einen Futterbarren im Gehege aus. Du kannst auch Essen im Gehege ablegen. Schließe das Tor, wenn die Tiere im Gehege sind. Auch Wölfe können durch offene Tore laufen.

### Vom Maiskolben zum Abendessen

Auf der Südwiese wächst Wildmais. **Dorf & Feld → Mais sammeln** bringt zwei rohe Kolben. **Mais entkörnen** macht aus einem rohen Kolben 20 Samen. Mit einer Hacke kannst du damit einen Quadratmeter bestellen. Der Mais wird wie der Weizen im folgenden Spätsommer reif. Ein Feld liefert vier Kolben.

Schmiede unter **Dorf & Feld** einen wiederverwendbaren Kessel aus einem Eisen. Hole Wasser und wähle **Mais kochen**. Pro Kolben und Portion Wasser erhält das Lager zwei Barren. Dafür muss eine gewöhnliche Feuerstelle brennen. Hast du schon einen Ofen, baue in der Werkstatt aus drei Stein und einer Kohle eine zweite Feuerstelle.

## Neu in Version 15

Zeige mit der Maus auf einen Ort der Erde und drehe das Mausrad. So kannst du auch auf der Rückseite der Erde bis zur Oberfläche zoomen. **+** und **−** zoomen zur Bildmitte.

Ziehe die Ansicht mit der linken Maustaste oder halte eine Pfeiltaste gedrückt. Drücke zum Beispiel **↑** und **→** zusammen, um nach rechts oben zu fahren. Das geht auch in der Pause. Auf dem offenen Ozean stehen unten die Koordinaten der Bildmitte. **Pos1** oder **Karte** zeigt wieder die Inselgruppe.

## Neu in Version 14.1

Wölfe suchen im ganzen Wald nach ungeschützten Tieren. Wenn **Folgt einer Fährte** am Wolf steht, nähert er sich der Beute. Ab 70 Metern kann die Verfolgung beginnen. Auch Tiere in der Nähe eines satten Wolfs fliehen. In der **Chronik** kannst du Jagden und Bisse nachlesen. **Dorfleben** zeigt auch an, ob das Rudel gerade eine Fährte verfolgt, jagt oder satt ist.

## Neu in Version 14

Zoome bei Nacht in die Karte hinein. Am Wolf steht, wen er verfolgt, zum Beispiel **Jagt Mira**. Flüchtende Tiere erkennst du am Hinweis **Flieht**. Bei Bewohnern siehst du die Flucht in der Aufgabenanzeige.

Das Rudel beginnt mit drei Wölfen. Jeder getötete Wolf fehlt ab sofort für den Rest der Runde. Unter **Dorfleben → Schutz der Herde** steht die Zahl der überlebenden Wölfe auch bei Tag. Erst eine neue Spielrunde startet wieder mit drei Wölfen.

## Neu in Version 13

Drücke **E** oder klicke auf **? → Erde**. Halte die linke Maustaste gedrückt und ziehe die Kugel in eine beliebige Richtung. Das Mausrad zoomt. Mit der Leertaste stoppst du die Spielzeit und kannst dich in Ruhe umsehen.

Öffne **Planeten** und wähle die Sonne oder einen der sieben anderen Planeten. Die Kamera dreht sich so, dass du den Himmelskörper neben der Erde siehst. Unten steht seine Entfernung in Millionen Kilometern. Du kannst auch direkt auf seinen Namen am Himmel klicken. Ziehe mit der Maus, um die Verfolgung zu beenden.

**E** richtet den Blick wieder auf die Inseln. **Inseln markieren** zeigt einen gelben Suchkreis. Mit einem Klick auf die Inseln oder auf **Karte** kommst du zurück.

Der Himmel folgt der Spieluhr. Als ersten Frühlingstag habe ich den 20. März 2026 gewählt. Die Positionen von Sonne und Planeten werden offline nach [Bahndaten des JPL](https://ssd.jpl.nasa.gov/planets/approx_pos.html) angenähert. Die Sonne beleuchtet die Erde. In dieser Weitwinkelansicht erscheinen die Planeten als Lichtpunkte. Damit du auch die lichtschwächsten findest, erhalten sie eine Mindesthelligkeit. Die Milchstraße, die Hintergrundsterne und die Wolken sind frei gestaltet.

## Neu in Version 12.1

Der Vulkan hat in allen vier Jahreszeiten einen breiteren Krater und ausladendere Schneehänge. Die Höhe bleibt gleich. Der Strand und die Klippe an der Ostküste bleiben frei.

## Neu in Version 12

### Die Erde und die Sandinsel

Zoome mit dem Mausrad oder **−** immer weiter heraus. Über **E** kommst du direkt zur Ansicht der Ozeanwelt vor der Milchstraße. Die drei Inseln sind dort nur wenige Pixel groß. Mit **Inseln markieren** findest du sie wieder. Ein Klick auf die Inseln oder **Karte** bringt dich zurück. Die Simulation läuft beim Zoomen weiter, außer du drückst die Leertaste für eine Pause.

Die kleine Sandinsel liegt nördlich des Kanals. Wähle eine Figur mit Zugang zu einem freien Boot aus und klicke mit rechts auf den Sand. Für eine gemeinsame Reise gib beiden Figuren vor dem Ablegen dasselbe Ziel. Per Rechtsklick auf die Hauptinsel geht es wieder nach Hause. Auf der Sandinsel gibt es kein Trinkwasser.

Auf der Waldinsel ragt der verschneite Vulkan jetzt höher über das Zeltlager. Der Geysir liegt auf einer eigenen Lichtung südöstlich der Zelte. Im Meer siehst du einen Hai nur beim Angriff und Fische nur beim Sprung aus dem Wasser. Die Gefahr beim Schwimmen bleibt bestehen.

### Pferde und Reiten

Klicke oben auf der Karte auf das Pferdebild, um ein Pferd zu finden. Weitere Klicks zeigen dir die anderen Pferde. Das geht auch bei Kühen, Schafen und Enten. Wenn sich der Umweg auf längeren Arbeitswegen lohnt, holen die Bewohner ein bereits gesatteltes Pferd und reiten zum ursprünglichen Ziel.

1. Für jede erlegte Kuh und jedes erlegte Pferd bekommt die Figur ein Stück Leder. Wie bei der übrigen Jagd benötigt sie eine Waffe. Die Kuh liefert zusätzlich Fleisch.
2. Unter **Werkstatt → Sattel** verarbeitet die Figur drei Stück Leder. Ausgeruht dauert das 30 Spielsekunden.
3. Rechtsklick auf ein erwachsenes Pferd lässt die Figur aufsteigen. Unter **Aufträge → Pferd reiten** sucht sie selbst ein geeignetes Pferd. Beim Absteigen bleibt der Sattel auf dem Tier.

Im Sattel legt die Figur an Land 50 Meter pro Sekunde zurück. Zu Fuß sind es 20. Die Anzeige unten zeigt die Herzen des Pferdes. Bei Angriffen und im Feuer trifft der Schaden zuerst das Pferd. Erst nach dessen Tod treffen weitere Angriffe die Rüstung oder die Figur. Hunger, Durst und extreme Temperaturen betreffen sie weiterhin direkt. Vor dem Schwimmen, einer Bootsfahrt und dem Betreten eines Hauses oder der Mine steigt sie ab.

Am Anfang gibt es zwei bis drei Pferde. Zwei erwachsene Pferde in der Nähe voneinander können alle drei Tage ein Fohlen bekommen. Es wächst in zwei Tagen heran. Die Herde kann auf sechs Pferde anwachsen.

### Wege und Sicht

Figuren und Tiere verschwinden hinter Baumkronen. Bei der ausgewählten Figur wird die Krone leicht durchsichtig. Die Herden umgehen Baumstämme und passen ihre Wanderwege an, wenn gepflanzte Bäume ausgewachsen sind. Blumen sind kleiner und Häuser und Schmieden halten mehr Abstand. Friedhöfe lassen die Hänge des Vulkans frei.

## Zu zweit im kleinen Boot

### Wo entsteht das Boot?

Im Automatikmodus vergleichen die Bewohner freie Uferstellen. Sie berücksichtigen ihr Reiseziel, den Fußweg, die freie Ausfahrt und ihre Persönlichkeit. Für die Waldinsel suchen sie an der Ostküste, für das Wrack im Südwesten. Beim gemeinsamen Bau zählt auch der Weg der zweiten Person. Die Figur erklärt ihre Wahl im Chat oder im Inselrat. Wähle die Figur aus oder blende mit **M** die Ortsnamen ein, um die Boje mit Wimpel am Bauplatz zu sehen.

### Zu zweit unterwegs

Jedes kleine Boot hat zwei Plätze. Die erste Person an Bord steuert, die zweite fährt mit. Wenn beide dieselbe Überfahrt planen, wartet das Boot am Ufer auf die zweite Person. Wer allein unterwegs ist, kann auch allein losfahren. Für eine gemeinsame Reise prüft der Inselrat zuerst, ob ein Boot frei ist. Wenn eins fehlt, baut es eine Person für beide aus insgesamt 30 Holz.

Wähle die erste Figur und klicke mit der rechten Maustaste auf ein Boot am Ufer. Wiederhole das mit der zweiten Figur am selben Boot. Unten auf der Karte kannst du beide einzeln auswählen. Gib der Person am Steuer per Rechtsklick aufs Wasser den Kurs vor. Steigt sie am Ufer aus, übernimmt die andere das Steuer.

## Wege durchs Dorf

### Wer wählt den Grabplatz?

Die Bewohner entscheiden selbst, wo sie ihre Toten bestatten. Sie vergleichen den Trageweg und freie Plätze auf bestehenden Friedhöfen mit neuen Standorten. Vorsichtige Figuren meiden gefährliche Wege. Wer viel Wert auf Gemeinschaft legt, bleibt lieber nahe beim Dorf und den anderen Gräbern. Neugierige mögen die Aussicht am Hügel oder am Wasser. Im Chat erfährst du nach der Fundmeldung, warum sich die Figur für den Platz entschieden hat.

Ein Friedhof bietet Platz für zwölf Gräber in drei Reihen. Die Gänge dazwischen bleiben frei. Die Figuren gehen um Gräber, Gebäude und Baumstämme herum. Türen und Arbeitsplätze bleiben erreichbar. Auch in der Mine weichen sie Gräbern aus und halten Leitern und den Ausgang frei.

Mit **Linksklick auf eine Leiche → Leiche tragen** kannst du selbst eingreifen. Wähle per Rechtsklick ein Ziel und dann **Ablegen** oder **Hier begraben**. Zum Tragen brauchst du freie Hände, zum Begraben eine Schaufel. Über **Grabplatz suchen** übernimmt die Figur die Wahl. Stirbt der Träger, bleiben beide Leichen mit ihren jeweiligen Sachen vor Ort.

### Boote am Ufer

1. Wähle **Werkstatt → Boot für zwei bauen**. Bei diesem Auftrag geht die Figur mit 30 Holz zu einem freien Steg und baut dort das Boot. Der Bau dauert ausgeruht 55 Spielsekunden. Am Meer gibt es Liegeplätze auf beiden Inseln. Für ein Boot auf dem See schickst du die Figur vor dem Bau ans Ost- oder Westufer eines Sees.
2. Klicke mit der rechten Maustaste auf ein freies Boot. Die Figur läuft dorthin und steigt ein. Mit einem Rechtsklick aufs Wasser gibst du den Kurs vor. Auf der Fahrt schützt das Boot vor Haien und legt drei Meter pro Sekunde zurück.
3. Fahre ans Ufer und klicke **Aussteigen**. Das Boot bleibt dort und kann später wieder benutzt werden. Boote auf einem See bleiben auf diesem See. Wer zur Waldinsel oder zum Wrack will, braucht ein Boot am Meer. Die Automatik übernimmt den Weg zum Liegeplatz, die Fahrt und das Anlegen.

## Dorfleben

Die Bewohnerliste enthält nur Lebende. Mit **Tote** oben rechts öffnest du die separate Liste der verstorbenen Bewohner und Barbaren. Hier siehst du die Todesursache, die letzte Tätigkeit, Zeitpunkt und Fundstatus. Diese Angaben bleiben nach der Beerdigung erhalten. Nur du kannst diese Übersicht öffnen. Die KIs erfahren weiterhin erst durch einen eigenen Fund oder den Chat von einem Tod.

Auf beiden Inseln verschwinden alte Baumstümpfe nach **sieben Spieltagen**. An dieser Stelle kannst du vorher oder nachher mit einem Samen einen Baum pflanzen. Von selbst wächst dort kein Holz nach.

### Zum Wrack fahren

Das Klippenriff folgt unten links auf der Karte der Südwestküste. Klicke oben rechts auf **Dorfleben → Riff zeigen**. Solange ein Wrack dort liegt, kannst du auch direkt auf der Karte **Wrack zeigen** anklicken.

Mit **Dorfleben → Pause bei Schiffbruch** hält die Zeit beim nächsten Schiffbruch an und die Kamera springt zum Wrack. So verpasst du auch bei 6000× keine Fahrt. Klicke zum Zuschauen auf **10×**. Die Pause bei Schiffbruch ist anfangs ausgeschaltet.

- Sobald die Schiffbrüchigen das Dorf informiert haben, kann ein satter, mit Wasser versorgter Erwachsener mit Boot selbst losfahren. Vor dem Aufbruch prüft die Figur auch, ob sie den Rückweg bis zu Essen und Wasser schafft. Ist noch kein Boot vorhanden, kann eine KI aus 30 Holz eines bauen. Während der Fahrt springst du über **Dorfleben → Fahrt ansehen** direkt zur Figur.
- Du kannst auch eine Figur mit Boot auswählen und **Dorfleben → Zum Wrack** anklicken oder mit der rechten Maustaste auf den Schiffsrumpf klicken. Der goldene Weg zeigt den Kurs zwischen den Felsen. Ein Rechtsklick auf ein anderes Ziel übernimmt die Steuerung. Mit **Auto** gibst du die Kontrolle zurück.
- Wer einen Felsen rammt, verliert ein Herz und hält an. In den Lücken kann man gefahrlos hindurchfahren. Wer ohne Boot schwimmt, muss weiterhin auf Haie achten.
- Die Suche am Wrack dauert ausgeruht 30 Spielsekunden. In der Ladung liegen **2 bis 5 Gold**, **3 bis 6 Eisen** und eine Eisenaxt, ein Eisenschwert, eine Eisenspitzhacke oder ein Eisenpanzer. Pro Wrack gibt es genau eine Ladung. Die Figur meldet den Fund im Chat und fährt zur Bucht zurück.

### Klippenriff und Schiffbrüchige

Bei jedem neuen Gewitter besteht beim ersten Donner eine Chance von **2,5 %** auf einen Schiffbruch. Die Zahl der Dorfbewohner hat darauf keinen Einfluss. Ein Erwachsener treibt auf Holz zum Strand der Hauptinsel und kommt nach 150 Spielsekunden an. Das Wrack bleibt zwei Spieltage sichtbar.

Die Person behält 1 bis 3 Gold, 2 bis 5 Eisen und einen wertvollen Gegenstand. Im Chat erklärt sie ihr Handwerk. Die anderen Bewohner lernen dabei die passenden Rezepte. Unter **Wissen** kannst du sie nachlesen. Ein Neuankömmling gehört keiner der bisherigen Familien an und kann nach acht Tagen selbst einen Familienwunsch haben.

### Wölfe und Herdenschutz

- Nachts verfolgen Wölfe auf der Hauptinsel Schafe, Kühe, Pferde und Bewohner auch über den Waldrand hinaus. Jede dritte Nacht kann ein Wolf eine Fährte im Grasland aufnehmen. Verliert er die Spur oder dauert die Jagd zu lange, gibt er auf.
- Die Tiere fliehen und kehren nach der Gefahr auf ihre Weide zurück. Hat ein Wolf ein Tier eingeholt, bleiben sechs Sekunden bis zum ersten Biss. Ein Biss kostet das Tier ein Herz. Nach einem Fang ist das Rudel bis zum Morgen satt. In der nächsten Nacht können die Wölfe wieder Tiere jagen.
- Im Automatikmodus unterbrechen Bewohner bei Gefahr ihre Arbeit und fliehen. Bewaffnete wehren sich, wenn sie eingeholt werden, und helfen anderen in der Nähe. Für die manuelle Jagd wählst du eine bewaffnete Figur und klickst mit rechts auf den Wolf. **Aufträge → Wolf jagen** wählt den nächsten Wolf aus. Ein Wolf hat zwei Herzen. Jeder Treffer nutzt die Waffe ab. Mit einem Bogen kann die Figur aus der Entfernung schießen.
- In der Automatik bauen die KIs zunächst ein Gatter für Schafe. Ab drei fertigen Häusern können sie bei wachsenden Herden zusätzliche Gehege für Schafe und Kühe anlegen und freie Plätze mit Lockfutter besetzen. Ein 8 Meter langes Gatter kostet 16 Holz und bietet vier Tieren Platz. Bei der Jagd lassen sie Zuchtpaare im geschlossenen Gehege am Leben.
- Für den manuellen Bau gehst du bis auf 25 Meter an die Herde heran. Wähle in **Werkstatt** die Zaunlänge und anschließend **Zaun**. 4, 8 und 12 Meter ergeben geschlossene Gehege für 1, 4 und 9 Tiere. Ein einzelnes Meterstück bietet keinen Schutz. Während des Baus laufen nahe Tiere hinein. Schutz besteht erst nach Fertigstellung.

### Familien

Später geborene KIs berücksichtigen bereits gemeldete Todesfälle beim Planen der Vorräte. Unentdeckte Todesfälle bleiben weiterhin unbekannt. Passende Erwachsene verabreden sich abends für dasselbe bezugsfertige Haus. Treffen die Vorräte erst nachts ein, prüfen sie ihre Pläne erneut. Geschwister, Halbgeschwister sowie Eltern und ihre Kinder bilden kein Paar. Bei zwei Bewohnern müssen einschließlich des Kindes mindestens 18 Barren im Lager sein.

## Weitere Funktionen

- **C → Suche** zeigt die Gespräche über vermisste Bewohner. Wenn drei Spieltage lang niemand eine Person gesehen hat, verabreden sich bis zu zwei Erwachsene zu einer Suche. Sie folgen der letzten bekannten Spur und überprüfen weitere Orte. Wer jemanden lebend wiederfindet, sagt im Chat Bescheid. Ein unbemerkter Tod löst keine Nachricht aus.
- **Linksklick auf ein Haus** öffnet die Innenansicht mit Bewohnern, Tür, Dach und Vorräten. Mit **Vorheriges** und **Nächstes** wechselst du zwischen Gebäuden. Auch Baustellen kannst du ansehen. Die Zeit läuft weiter, bis du pausierst. Der Blick hinein verändert die Tür nicht.
- **Rechtsklick auf den großen Felsen im Westsee oder die Klippe der Waldinsel** schickt die Figur auf derselben Insel zum Aufstieg. Der Aufstieg dauert 20 Sekunden. Oben markieren gelbe Punkte die Kante. Mit **Hinunterklettern** kommst du in 15 Sekunden sicher zurück. Wer einfach über die Kante läuft, stürzt tödlich ab, auch mit Panzer.
- Das **Thermometer** links zeigt die Außentemperatur in °C. Sie hängt von Jahreszeit, Tageszeit und Wetter ab. Im Winter brauchen die Bewohner draußen Winterkleidung, im Sommer müssen sie diese ausziehen. Andernfalls kostet sie das draußen alle 180 Sekunden ein Herz. Haus, Iglu oder Höhle unterbrechen die Gefahr. Rüstung allein hält nicht warm.
- **Schmiede → Schere** kostet 1 Eisen und dauert 25 Sekunden. Mit **Aufträge → Schaf scheren** holst du 1 Wolle. Die **Werkstatt** verarbeitet 2 Wolle in 2 Minuten zu einem Mantel. Bewohner in der Automatik versorgen auch das Lager mit Mänteln und wechseln selbst die Kleidung. Manuell geht das unter **Aufträge**. Eisenpanzer und Winterkleidung sieht man direkt am Körper, auch wenn beides zusammen getragen wird.
- **Aufträge → Schlafen** funktioniert ab 20 Uhr. Auch nächtliche Ruhe im Haus oder bei einer Rast zählt. Wer weniger als zwei der zehn Nachtminuten schläft, braucht am nächsten Tag je versäumter Nacht 25 % der ursprünglichen Arbeitszeit zusätzlich. Aus vier Minuten werden erst fünf, dann sechs. Ausreichend Schlaf setzt das Tempo zurück. **Wissen** zeigt das Arbeitstempo. Laufen, Klettern und Kämpfen bleiben gleich schnell.
- Nachts streifen **bis zu drei Wölfe** durch den Wald der Hauptinsel. Ein Biss kostet ein Herz. Ein Eisenpanzer fängt den Treffer ab und nutzt sich dabei ab. Die Wölfe meiden die Nähe einer brennenden Feuerstelle.

## Zuschauen

- **60×** lässt eine Minute in einer Sekunde vergehen. Bei **600×** dauert ein kompletter Tag 2,9 Sekunden. Mit **6000×** kannst du Jahreszeiten und Ernten beobachten. Ein Jahr dauert bei voller Geschwindigkeit rund 106 Sekunden. Bei großen Dörfern kann es länger dauern. Die Leertaste pausiert das Spiel.
- Das Mausrad oder die Tasten **+** und **−** zoomen. Mit gedrückter linker Maustaste ziehst du die Karte. Klicke auf die Zoomzahl unten rechts, um zur Übersicht zurückzukehren. Die Karte lässt sich 48-fach und die Höhle 12-fach vergrößern.
- Beim Herauszoomen schrumpfen Figuren, Häuser, Tiere, Bäume und Symbole mit der Karte. In der Übersicht trägt nur die ausgewählte Figur ein Namensschild. Eng beieinanderstehende Bewohner lassen sich einzeln anklicken. Auch in der Mine werden Leitern, Fackeln und Erze kleiner.
- Wähle rechts eine Figur aus. **Folgen** oder **F** hält sie im Bild. Mit den Pfeilen über der Liste kannst du weitere Bewohner auswählen.
- **Mutterinsel** zeigt alle drei Inseln und die Überfahrten. In der Mine und auf dem Globus heißt die Taste **Karte**. **Mine** öffnet die unterirdischen Ebenen. **M** zeigt die Namen der Landschaften. **K** blendet die Grenze zum tiefen Meer ein. Beide Schalter findest du auch unter **?**. Ein Klick auf das Wetter wechselt zwischen Sonne, Wolken, Regen und Gewitter. Gewitter und Blitze laufen ohne Ton.
- **Wissen** zeigt Empfindungen, Erfahrungen, Rezepte und Familie der ausgewählten Figur. Unter **Chat** siehst du die Gespräche. **Mehr** oder **C** öffnet den laufenden Chat. Scrolle für ältere Gespräche nach oben. **Chronik** zeigt die Ereignisse. Eine fehlende Zutat wird dort angezeigt.

Die Figuren geben einen Wasserfund weiter und können einander um Hilfe bei der Jagd oder um Steine bitten. Der Chat verwendet vorgegebene Sätze passend zum Spielgeschehen. Die Figuren handeln lokal nach programmierten Regeln, ohne GPT oder API-Kosten.

## Persönlichkeiten und Inselrat

Wähle rechts eine Figur und klicke auf **Profil**. Dort siehst du Mut, Vorsicht, Neugier, Teamgeist und ihren letzten Beitrag im Rat. Mira bevorzugt friedliche Lösungen. Lio will neue Wege erkunden. Finn achtet auf die Vorräte und lässt sich eher auf ein Wagnis ein, wenn ihn jemand begleitet. Jedes Kind erhält ein eigenes Profil.

Sobald jemand auf der Waldinsel anlegt und das Zeltlager meldet, beraten die Erwachsenen im Automatikmodus über einen Angriff. Klicke auf **Inselrat** neben dem Chat oder drücke **C** und wähle **Inselrat**. Der goldene Punkt zeigt neue Beiträge an. Du kannst im Chat pausieren und mit dem Mausrad ältere Beiträge lesen.

Ein Angriff braucht eine Mehrheit und mindestens zwei Freiwillige. Bei einer Vertagung beraten sie frühestens nach vier Spieltagen erneut. Entscheidet der KI-Inselrat, das Lager friedlich zu umgehen, bleibt es dabei. Es gibt keinen festen Angriffstag.

Zwei Freiwillige besorgen bei Bedarf Holz und Stein und stellen Waffen her. Beide müssen gegessen und getrunken haben. Sie treffen sich an ihrem gemeinsamen Boot und warten aufeinander. Bei Gewitter, am Abend oder bei weniger als einem Tagesvorrat im Dorf legen sie nicht ab. Du kannst mit **Folgen** eine der beiden Figuren begleiten.

Sie fahren nebeneinander, nehmen sich gemeinsam eine Wache vor und kehren danach zurück. Verletzungen beeinflussen die nächste Entscheidung. Ein manueller Auftrag an einen Teilnehmer kann die Vorbereitung abbrechen.

## Eingreifen

- Ein Rechtsklick auf die Karte schickt die gewählte Figur zum Ziel. Ein Klick auf **Aufträge** öffnet die Auswahl für Holz, Stein, Schafwolle, Jagd, Angeln, Essen, Trinken und Haus. Nach einem Auftrag wartet die Figur, bis du wieder auf **Auto** klickst.
- Mit **Mine** oben links siehst du die Mine. Um die ausgewählte Figur dorthin zu schicken, klicke unten auf **In die Mine schicken**. Nimm für die ersten Fackeln Holz mit.
- Die **Werkstatt** oder **W** zeigt dir die Grundrezepte. Eisenrezepte und Haltbarkeit findest du unter **Schmiede**. Ein Klick auf ein Rezept startet die Herstellung, wenn die Figur genug Material trägt. Wenn etwas fehlt, steht es in der Chronik. Für ein Gehege wähle 4, 8 oder 12 Meter Zaun und baue in der Nähe eines Tiers.
- Bei einer gebauten Feuerstelle kannst du das Feuer per Auftrag an- oder ausmachen. Zum Kochen nach dem Anzünden mit der Beute **Beute zum Lager** wählen.

## Todesfälle entdecken und Verstorbene begraben

Als Zuschauer siehst du die ganze Karte und die Herzen der Bewohner. Jede Figur weiß zunächst nur von den Todesfällen, die sie selbst entdeckt hat. Im Freien muss sie sich der Leiche auf 24 Meter nähern. In der Mine braucht sie auf derselben Ebene einen beleuchteten, direkten Sichtweg von höchstens 5 Metern.

Der erste Finder erzählt nach 16 Spielsekunden im Inselchat vom Fund. Erst dann erfahren auch die übrigen Bewohner davon. Stirbt der Finder vorher, kann nur ein anderer Augenzeuge berichten. Unter **Wissen → Todesfälle** siehst du für jede Figur, wen sie selbst gefunden hat und von wem sie im Chat erfahren hat. Wenn alle Bewohner ausgeschieden sind, bleibt die Karte ohne Meldung stehen. Über **Neu** kannst du eine weitere Runde starten.

Eine kleine Tasche an einer Leiche zeigt, dass dort noch etwas liegt. Halte den Mauszeiger darüber, um den Inhalt zu sehen. Wähle einen lebenden Bewohner auf derselben Insel oder Minenebene und klicke mit der rechten Maustaste auf die Leiche. Der Bewohner geht zum Fundort und sucht vier Spielsekunden lang. In der Mine braucht er einen beleuchteten Weg. Auf See gelten die normalen Regeln für Boote und Haie.

Auch im Automatikmodus können Bewohner in der Nähe Gegenstände finden und mitnehmen. Wer zuerst zugreift, erhält die Sachen. Werkzeuge behalten ihre Resthaltbarkeit. Trägt eine Figur bereits Jagdbeute, bleibt eine zweite Portion am Fundort liegen.

**Begraben** geht mit einem Rechtsklick auf eine Leiche ohne Tasche. Eine Schaufel aus 1 Holz und 1 Stein braucht dafür 30 Spielsekunden, eine Eisenschaufel 15. Erst beim Abschluss nutzt sich die Schaufel einmal ab. Im Wasser wird die Leiche vorher ans Ufer gebracht. Am Grabstein siehst du mit der Maus den Namen, den Tag und wer das Grab angelegt hat. Erwachsene kümmern sich auch selbst um bekannte Funde und können bei Bedarf eine Schaufel bauen. Essen und Trinken gehen vor.

## Bergbau und Licht

**Die vier Symbole oben** zeigen von links nach rechts Kohle, Eisen, Gold und Fackeln im Rucksack der ausgewählten Figur. Wechsle rechts den Bewohner, um seine Bestände zu sehen. Aufgestellte Fackeln und verbrauchte Rohstoffe zählen nicht mit. Halte die Maus über die Leiste. Unter dem Inventar siehst du dann, wie viele Fackeln auf der gewählten Ebene stehen. An der Leiter zeigt der Mauszeiger auch an, ob dort eine Fackel brennt.

**Ebenen ansehen.** Klicke auf **Mine** und dann oben links auf **Ebene 1**, **Ebene 2** oder **Ebene 3**. Auch die Tasten **1**, **2** und **3** funktionieren, sogar in der Pause. Damit bewegst du nur die Kamera. **Folgen** bringt dich zur ausgewählten Figur zurück.

**Die Figur wechseln lassen.** Für jeden neuen Schacht braucht die Figur eine Spitzhacke und eine Fackel. Klicke auf **Tiefer graben**. Die Figur steigt nach dem Graben von selbst hinab. An vorhandenen Leitern genügen **Hinauf** und **Hinab** oder ein Rechtsklick auf das Leitersymbol. Wenn beide Leitern an derselben Stelle stehen, führt die linke nach oben und die rechte nach unten. Für die Benutzung brauchst du kein Werkzeug.

Nur gepflanzte Bäume wachsen nach. Abgebaute Felsen, Erzvorkommen und Wandblöcke sind endgültig verbraucht. Die Verteilung der Erze in den Wänden aller drei Ebenen steht schon beim Start fest. Ein neues Spiel erzeugt eine neue Welt.

1. Wähle eine Figur und lass sie mit **Aufträge → Baum fällen** Holz sammeln. Ohne Werkzeug sammelt sie mit **Stein abbauen** jeweils sechs lose Steine von einem kleinen Geröllhaufen. Diese Haufen sind begrenzt. Mit **1 Holz und 2 Stein** baust du unter **Werkstatt** die erste Spitzhacke. Schicke die Figur dann zur Mine.
2. **1 abbauen** holt ein Stück vom nächsten erreichbaren Fundort. Über **Aufträge** kannst du gezielt Kohle, Eisen, Gold oder Stein auswählen. Nahe der Eingangstreppe gibt es Kohle. Ein Rechtsklick auf hellen Boden schickt die Figur an diese Stelle.
3. **Wand** öffnet den nächsten erreichbaren Abschnitt. Mit einem Rechtsklick auf den beleuchteten Rand wählst du eine bestimmte Wand. Ein Steinblock gibt direkt einen Stein. Bei Kohle, Eisen oder Gold legt die Figur eine Ader frei. Das Material bleibt sichtbar liegen, bis es einzeln abgebaut wird. Auch ein neuer Schacht kann Adern freilegen. Etwa drei von tausend Wandblöcken enthalten Gold.
4. Eine **Feuerstelle** auf der Insel kostet 3 Stein und 1 Kohle. **Fackel bauen** kostet 1 Holz und 1 Kohle. **Aufstellen** verbraucht eine Fackel am Standort der Figur. Stelle sie nahe am Rand des Lichts auf, um weiterzukommen. Auf der Insel geht das über die Werkstatt.
5. Der Ausgang erhellt bis zu 55 m, jede Fackel bis zu 43 m. Felswände werfen Schatten. Nur beleuchtete Stellen sind sichtbar und als Ziele erreichbar. Fackeln bleiben brennen.
6. **Tiefer graben** benötigt eine fertige Fackel. Die Figur stellt sie unten automatisch an der Leiter auf. Auf Ebene 2 und 3 gibt es kein Tageslicht. Auch schwaches Licht auf der Wandkante und dem Standplatz genügt zum Graben. Wenn sich der ganze Felsblock öffnet, kann der hintere Teil im Dunkeln liegen. Mit **Hinab** und **Hinauf** kann die Figur die Leiter beliebig oft nutzen. **Ausgang** führt über die Leitern bis zur Insel.

### Erzadern beobachten

Zoome an die beleuchtete Stelle heran. **Eisen ×3** bedeutet, dass noch drei Stücke in der Ader stecken. Während des Abbaus zeigt ein grüner Balken den Fortschritt. Bei **10×** dauert ein Stück Eisen mit der Steinpicke 18 echte Sekunden.

Die Figuren bauen Erz selbstständig ab. Für einen manuellen Auftrag klicke mit der rechten Maustaste auf die Ader oder ihre Beschriftung. Jeder fertige Auftrag liefert ein Stück. Mit **Auto** entscheidet die Figur wieder selbst. Ein abgebrochener Versuch verbraucht weder Erz noch einen Werkzeugeinsatz. Leere Adern wachsen nicht nach.

| Arbeit | Steinspitzhacke | Eisenspitzhacke |
|---|---:|---:|
| Erzführende Wand öffnen | 1 min | 30 s |
| 1 Kohle | 2 min | 1 min |
| 1 Eisen | 3 min | 1 min 30 s |
| 1 Gold | 5 min | 2 min 30 s |
| 1 Stein | 6 min | 4 min |
| Schacht graben | 30 s | 15 s |

Die Zeiten gelten für ausgeruhte Bewohner bei einfacher Geschwindigkeit. Das Freilegen einer Ader mit **Wand** und jedes einzelne Stück kosten jeweils einen Einsatz der Spitzhacke.

## Schmiede und Haltbarkeit

Eine Schmiede kostet 8 Stein, 5 Holz und 2 Kohle. Der Bau dauert 90 Sekunden. Alle Figuren können sie anschließend gemeinsam benutzen. Zum Schmieden geht die Figur dorthin. Gold kannst du vorerst sammeln.

| Werkzeug | Kosten | Einsätze |
|---|---|---|
| Spitzhacke | 1 Holz und 2 Stein | 6 |
| Eisenspitzhacke | 1 Holz, 3 Eisen und 1 Kohle | 50 |
| Steinschwert | 1 Holz und 2 Stein | 18 |
| Eisenschwert | 1 Holz, 3 Eisen und 1 Kohle | 54 |
| Steinschaufel | 1 Holz und 1 Stein | 18 |
| Eisenschaufel | 1 Holz, 2 Eisen und 1 Kohle | 54 |
| Eisenaxt, Eisenhacke oder Eisenspeer | je 1 Holz, 2 Eisen und 1 Kohle | 54 |
| Eisenpanzer | 5 Eisen und 1 Kohle | 6 geschützte Treffer |
| Schere | 1 Eisen | 30 |

Eisenwerkzeuge beschleunigen den Abbau, das Fällen, das Pflanzen oder die Jagd. Die Figur benutzt das passende Eisenwerkzeug automatisch. Gewöhnliche Äxte, Hacken und Speere halten je 18 Einsätze, ein Bogen 24 und eine Angel 20. Erst ein erfolgreicher Einsatz zählt. Wird ein Werkzeug unbrauchbar, wechselt die Figur zum nächsten vorhandenen Exemplar.

## Waldinsel, Beeren und Bäume

Die kleinere Waldinsel beginnt mit 225 Bäumen. Sie hat kein Trinkwasser, keine Tiere und keine Nahrung. Iss und trink vor der Fahrt. Für **Aufträge → Zur Waldinsel** reicht ein freier Platz in einem Boot mit diesem Ziel. Im Kanal sind Haie. Ein Panzer ersetzt kein Boot. Auf der Waldinsel kannst du Holz schlagen, Bäume pflanzen und über **Zur Hauptinsel** wieder zurückfahren.

Alternativ kannst du mit einem Rechtsklick direkt ein Ziel auf der anderen Insel wählen. Mit Boot fährt die Figur zum Steg und läuft zum Ziel. An der Ostküste steht eine Klippe. Der Vulkan ist ungefährlich, der Geysir südöstlich des Zeltlagers kostet beim Betreten ein Herz.

Vier Barbaren mit Äxten und Schwertern bewachen die Zelte. Jeder hat zwei Herzen. Im Nahkampf zieht ein Treffer eines Barbaren ein Herz ab. Der Eisenpanzer kann sechs Treffer abfangen. Ein Steinschwert macht 0,5 Herzen Schaden, ein Eisenschwert 1,5. Wähle auf der Waldinsel **Angreifen**, um einen Barbaren anzugreifen. **Saatgut suchen** führt zwischen die Zelte. Dort sind vier Portionen zu je 50 Weizensamen versteckt. Die Wachen lassen sich umgehen.

Die Barbaren patrouillieren und fällen am Waldrand bis zu zwei Bäume pro Person. Sie tragen Holz und Baumsamen mit sich. Sie errichten keine Gebäude und stellen keine neue Ausrüstung her. Zeige mit der Maus auf einen Barbaren, um seine Tätigkeit und seinen Holzvorrat zu sehen. Seine Waffe und die gesammelten Rohstoffe bleiben bei ihm, wenn er stirbt.

Jeder gefällte Baum gibt einen Samen. Mit **Aufträge → Baum pflanzen** setzt du ihn auf freiem Boden oder an einem alten Stumpf ein. Der Setzling ist nach genau zwei Spieljahren ausgewachsen. Schaltjahre zählen mit. Beim Heranzoomen siehst du die verbleibenden Tage. Bei 600× dauert ein Jahr etwa 17 Minuten und 40 Sekunden.

**Beeren sammeln** lässt die Figur eine Portion am Busch essen. Sie bringt einen Viertelbarren und zählt zum Tageslimit. Abgeerntete Büsche bleiben leer.

Jeder Donnerschlag hat eine Brandchance von 0,1 %. Ein Blitz kann auf einer der Inseln einen Baum zerstören. Das Feuer brennt 75 Spielsekunden lang. Wer ihm bis auf 21 Meter nahe kommt, verliert pro Brand höchstens ein Herz. Ein Eisenpanzer fängt einen solchen Treffer oder einen Haiangriff ab.

## Lernen und Überleben

Die Figuren beginnen ohne bekannte Rezepte oder Erfahrungen. Sie spüren Hunger und Durst. Sie lernen zum Beispiel nach einem erfolglosen Jagdversuch, dass eine Waffe nötig ist. Beim Ausprobieren von Materialien merken sie sich erfolgreiche Rezepte. Die Reihenfolge ihrer Versuche und ihre Ziele sind in Python programmiert. Es sind lokale Spielfiguren ohne GPT-Anbindung.

Ein Tageszyklus hat 2 Minuten Sonnenaufgang, 15 Minuten Tageslicht, 2 Minuten Abend und 10 Minuten Nacht. Die erste Runde beginnt nach Sonnenaufgang. Um 05:00 Uhr kostet jeder unerfüllte Bedarf ein Herz. Jede Figur startet mit zwei Herzen, braucht täglich drei Barren Essen und einen Liter Trinkwasser und kann höchstens fünf Barren essen. Vier oder fünf gegessene Barren verringern den Bedarf am Folgetag um einen oder zwei. Bach und Quelle liefern unbegrenzt Wasser. Die Figuren trinken vom trockenen Ufer aus.

Zur Jagd braucht die Figur ein Schwert, eine Axt, eine Spitzhacke, eine Hacke, einen Speer oder einen Bogen. Ein Treffer nutzt die Waffe einmal ab. Kühe haben drei Herzen, Schafe und Enten je eines. Kälber, Lämmer und Küken haben je ein halbes Herz. Sie werden nach zwei Tagen erwachsen. In jedem See starten drei Enten. Zwei erwachsene Enten können Nachwuchs bekommen, bis vier im See schwimmen. In der Automatik versuchen die Jäger, ein erwachsenes Paar je Tierart und bei Enten je See zu erhalten. Manuelle Jagd ist auch danach möglich.

Kühe und Schafe ziehen in zwei Herden über die Hauptinsel. Sie legen gemeinsame Weidepausen ein. Die Jungtiere schließen zur Gruppe auf. Die Herden gehen um die Seen herum und nutzen die Furten am Bach. Eingezäunte Tiere bleiben im Gehege. Erwachsene Enten starten und landen allmählich und fliegen in weiten Bögen zum anderen See und zurück. Während sie Küken betreuen, bleiben sie am Wasser.

Bei mindestens zwei erwachsenen Enten und weniger als vier Enten insgesamt schlüpft morgens ein gelbes Küken im jeweiligen See. Die Küken folgen einem Elternteil. Nach zwei Spieltagen schwimmen sie selbstständig.

Eine Ente ergibt zwei Barren roh oder vier gebraten. Eine Kuh ergibt 10 Barren roh oder 20 gebraten. Ein Schaf ergibt 5 roh oder 12 gebraten. Roh kostet ein Herz und die Figur isst sofort einen Barren. Zum Angeln braucht man eine Angel. Ein gebratener Fisch gibt drei Barren. Häuser und Kiste ermöglichen Zugriff auf den gemeinsamen Vorrat.

## Bau und Nachwuchs

Ein Baum liefert 4 bis 7 Holz. Ein Felsen enthält 6 bis 10 Steine, die einzeln abgebaut werden. Ein erschöpftes Vorkommen bleibt leer. Schafe lassen sich alle zwei Tage scheren. Aus einer Wolle entstehen in 4 Minuten 1.000 Fäden. Werkholz aus einem Holz dauert 7 Minuten. Für einen Bogen werden ein Faden und ein Werkholz verarbeitet, für eine Angel ein Faden und ein gewöhnliches Holz. Ein kleines Boot kostet 30 Holz, ein Meter Zaun 2 Holz. Die Werkstatt zeigt weitere vorläufige Preise und Zeiten.

Ein Haus kostet 20 Holz, 30 Stein und 2 Schilf. Die Baustelle wird nach fünf vollen Tageszyklen zum Wohnhaus. Der Bau läuft weiter, während die Figuren anderen Aufgaben nachgehen. Sie können Türen öffnen und schließen. Nachts und bei Regen schließen sie gewöhnlich die Tür.

Zwei erwachsene Figuren mit Familienwunsch können sich nachts im selben Haus besuchen und Nachwuchs bekommen, wenn sie satt sind, getrunken haben und für alle einschließlich des Kindes zwei Tagesrationen eingelagert sind. Der Wunsch wächst über acht Tage. Kinder werden nach 18 Spieltagen erwachsen. Pro Haus gibt es einen Wohnplatz. Für Nachwuchs muss ein weiteres bezugsfertiges Haus frei sein. Auch Kühe und Schafe bekommen Nachwuchs, solange jeweils mindestens zwei erwachsene Tiere übrig sind. Als Obergrenzen gelten 15 Kühe und 12 Schafe. Ein großes Dorf kann mehr verbrauchen, als die Jagd hergibt.

## Dorf & Feld

Unter **Dorf & Feld** siehst du die Rohstoffe einer Figur und kannst ihr einen Bau- oder Feldauftrag geben. Die folgenden Mengen sind Spielregeln.

- **Schilf** liefert drei Stängel am Seeufer. **Blumen** dienen als Schmuck. Beides wächst im nächsten Frühling wieder.
- Jedes neue Haus erhält ein Schilfdach für fünf Kalenderjahre. Ein Dach ohne Haltbarkeit fällt ein und das Haus wird unbewohnbar. Decke es mit zwei Schilf oder zwei Ziegeln neu ein. Ziegel halten zehn Kalenderjahre. Die Uhr läuft ab Fertigstellung oder Erneuerung. Schaltjahre zählen mit.
- **Ofen** baut die Feuerstelle für zehn Steine aus. Mit einer Kohle brennt die Figur dort zwei Ziegel. Zum Brennen und Backen muss das Feuer an sein.
- Der **Brunnen** braucht fünf Steine und zwei Holz. Die Figuren trinken dort und holen Wasser zum Backen, wenn er näher liegt als der Bach. Der **Aussichtsturm** kostet acht Holz und zwei Steine.
- **Schnee** fällt im Winter. Mit einer Steinschaufel dauert ein Iglu sechs Sekunden, mit einer Eisenschaufel drei. Ein Iglu bietet Schutz und schmilzt im Frühling. Im Winter lassen sich weder Bäume noch Weizen pflanzen.

### Vom Saatgut zum Brot

1. Hole mit dem Boot Weizensamen aus dem Zeltlager. Auf der Hauptinsel brauchst du eine Hacke oder Eisenhacke. **Weizen säen** verarbeitet in 20 Sekunden 50 Samen auf einem Quadratmeter Wiese oder Grasland.
2. **Ernten** ist ab Tag 160 des Folgejahres möglich. Das gilt für Aussaat im Frühling, Sommer und Herbst. Beim Heranzoomen siehst du, wie lange es noch dauert. Pro Feld erhältst du eine Portion Weizen und 500 Weizensamen, also die zehnfache Saatmenge.
3. Baue aus zwei Steinen eine **Mühle**. **Mahlen** macht aus der Ernte eines Quadratmeters eine Portion Mehl.
4. **Wasser holen** füllt eine Portion am Bach oder Brunnen ab. **Brot backen** verbraucht eine Portion Mehl und eine Portion Wasser. Das fertige Brot bringt zwei Barren in den gemeinsamen Vorrat. Dafür muss eine Kiste oder ein bewohnbares Haus vorhanden sein.

## Python

Auf einem anderen PC brauchst du Python ab Version 3.10, pygame-ce und NumPy. Getestet wurde mit Python 3.14, pygame-ce 2.5.8 und NumPy 2.5.5. Unter Windows kannst du die Bibliotheken mit `py -m pip install pygame-ce numpy` installieren. Das Spiel startet im Ordner mit `py spiel.py`. Mit `py spiel.py --erde` öffnest du es direkt in der Erdansicht. Die Tests laufen mit `py -m unittest`.

- `regeln.py` enthält Tageszeiten, Kalender, Nahrung, Wasser und Herzen.
- `charakter.py` beschreibt die Persönlichkeiten. `inselrat.py` steuert Diskussion, Abstimmung, Vorbereitung und gemeinsamen Angriff.
- `expedition.py` plant die gemeinsame Reise. `naeherei.py` regelt die Stoffherstellung, `fernreise.py` die Überfahrt und `schiffgrafik.py` zeichnet Schiff, Werft und Nähmaschine.
- `insel.py`, `waldinsel.py` und `hoehle.py` beschreiben die Grundkarten in Metern. `bergbau.py` berechnet Gänge, Erze, Licht und Wege. `minenarbeit.py` regelt die Aufträge unter Tage.
- `natur.py` steuert Überfahrten, Pflanzen und Brände. `ausruestung.py` enthält Eisenrezepte und Haltbarkeit.
- `reiten.py` regelt das Reiten, `reitgrafik.py` zeichnet Pferde und Reiter. `sandinsel.py` und `sandgrafik.py` beschreiben die neue Insel. `orbit.py` zeigt die Erde und den Sternenhimmel.
- `siedlung.py` enthält die Regeln für Dächer, Gebäude und Landwirtschaft. `kampf.py` verwaltet Zeltlager, Kämpfe, Geysir und Gespräche.
- `fundstuecke.py` verwaltet Fundorte, Berichte, Ausrüstung und den Transport. `friedhof.py` und `friedhofgrafik.py` wählen und zeichnen Grabplätze. `wege.py` plant Umwege um Hindernisse. `bootsplatz.py` vergleicht mögliche Bauplätze. `boote.py` regelt Liegeplätze, Besatzung und Bootsfahrten. `tierwege.py` berechnet Wanderwege und Entenflüge.
- `vermisst.py` erfasst Begegnungen und organisiert die Suche. `jahreszeiten.py` regelt Schlaf, Kleidung und Temperatur.
- `familien.py` plant Treffen. `schiffbruch.py` regelt Schiffbrüche und Bergungsfahrten. `riffweg.py` enthält Felsumrisse, Kollisionen und die Fahrrinne. `riff.py` zeichnet die Südwestbucht und das Wrack. `woelfe.py` und `gehege.py` regeln Wolfsjagd und Herdenschutz.
- `hausblick.py` zeichnet die Innenansichten. `klettern.py` und `felsgrafik.py` steuern Aufstieg, Abstieg und die sichtbaren Felskanten.
- `simulation.py` steuert den Ablauf. `verhalten.py` enthält die Auswahl der Handlungen und `werkstatt.py` die Baukosten und Zeiten.
- `karte.py` zeichnet die Insel. `spiel.py` zeigt das Spielfenster und verarbeitet Eingaben. `donner.py` erzeugt das Grollen.
- `weltblick.py` steuert die Kamera. `sonnensystem.py` berechnet die Positionen am Himmel. `globusgrafik.py` zeichnet die beleuchtete Erde, den Sternenhimmel und die Lichtpunkte.
- Die fertigen Grafiken liegen in `assets`. Um sie mit den Skripten in `art` neu zu erzeugen, brauchst du zusätzlich Pillow.

## Ein Update fertigstellen

Für neue Spielversionen enthält `aktualisieren.py` die Versionsnummer und den Fenstertitel. Zum Abschluss eines Updates startet `py -B aktualisieren.py` im Spielordner die Tests, erstellt eine geprüfte ZIP-Datei und öffnet anschließend automatisch ein neues Spielfenster. Bereits laufende Runden bleiben offen. Für den normalen Spielstart reicht **Starten.cmd**.
