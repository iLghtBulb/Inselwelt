"""Gemeinsamer Schiffbau und wiederkehrende Reisen nach Fjordland."""
from collections import deque
from dataclasses import dataclass, field
from math import ceil, dist

import fernreise as see
from insel import CAVE, water
from inventar16 import area, equip, fits, inventory, pay, retrieve
from ausruestung import best, held
from regeln import DAY, NIGHT, LAND_SPEED, calendar
from werkstatt import RECIPES, FADEN_PRO_WOLLE

VORRAT = 2 * see.PROVIANT
REISE = ("Vorbereiten", "Später beraten", "Absagen")
ABFAHRT = ("Heute mitfahren", "Morgen mitfahren", "Später beraten", "Absagen")
DAUER = {"Segelgarn": RECIPES["Faden"].seconds, "Werftholz": RECIPES["Werkholz"].seconds, "Großschiff": 300}


@dataclass
class Werft:
    phase: str = "Idee"
    site: tuple | None = None
    maschine: tuple | None = None
    holz: int = 0
    werkholz: int = 0
    wolle: int = 0
    faden: int = 0
    stoff: int = 0
    schuren: int = 0
    proviant: int = 0
    crew: tuple = ()
    schiff: object = None
    abfahrt: float | None = None
    heimkehr: float | None = None
    reisen: list = field(default_factory=list)
    naechstes_jahr: int = 0
    next: float = 6 * DAY
    termin: float = 0
    redner: tuple = ()
    stimmen: dict = field(default_factory=dict)
    gruende: set = field(default_factory=set)
    messages: deque = field(default_factory=lambda: deque(maxlen=32))
    hinweis: str = "Erst einmal muss das Dorf Fuß fassen."
    ratstag: int | None = None
    fahrtag: int | None = None
    freiwillige: tuple = ()
    beraten_ab: float = 0

    @property
    def pos(self):
        return self.site[0] if self.site else None

    @property
    def aktiv(self):
        return self.phase == "Vorbereitung"

    @property
    def bedarf(self):
        return max(0,see.STOFF-self.stoff-self.wolle-self.faden//FADEN_PRO_WOLLE)


def say(w,p,text):
    w.council_say(p,text)
    w.werft.messages.appendleft(w.messages[0])


def _adults(w):
    return [p for p in w.people if p.needs.alive and not p.manual and not p.aboard
            and area(p)=="Hauptinsel" and p not in w.council.crew and w.time-p.born>=w.adult_age]


def _ki_frage(w,v,key,frage,optionen,lage):
    """Der Rat schreibt die echten Beiträge in den Chat. Ausbleibende Antworten sind keine Stimmen."""
    teilnehmer=[p for p in _adults(w) if p in w.ki.founders]
    if len(teilnehmer)<2:
        w.ki.rat.abbruch(key)
        v.hinweis="Der Rat braucht mindestens zwei freie Mitglieder."
        return None
    lage+=f" {w.date[3]}, {w.weather}, {int(w.chest.food)} Barren im Lager. Die einfache Fahrt dauert rund {see.DAUER_TEXT} Tage."
    v.next=w.time+3
    stimmen=w.ki.rat.frage(w,key,frage,optionen,teilnehmer,lage)
    if stimmen is None:
        return None
    stimmen={p:a for p,a in stimmen.items() if p in teilnehmer and a in optionen}
    stimmenliste=list(stimmen.values())
    minimum=max(2,len(stimmen)//2+1)
    mehrheit=next((a for a in optionen if stimmenliste.count(a)>=minimum),"")
    w.log("Fjordland · "+(mehrheit or "Keine Mehrheit")+" · "+
          ", ".join(f"{p.name}: {a}" for p,a in stimmen.items()))
    return mehrheit,stimmen


def _ki_reise(w,v):
    if not w.stores or (v.schiff and (v.schiff.voyage or v.schiff.occupants or w.boarding(v.schiff))):
        if v.phase=="Beratung":
            w.ki.rat.abbruch("reise")
        v.phase="Idee"
        v.hinweis="Noch kein Lager." if not w.stores else "Das Schiff ist belegt."
        return
    v.phase="Beratung"
    v.hinweis="Der Rat bespricht die Vorbereitung der Reise."
    lage=(f"Schiff fertig, bisher {len(v.reisen)} Reisen." if v.schiff else
          f"Noch kein Schiff. Bau kostet {see.HOLZ} Holz und {see.STOFF} Stoff. Schafe: {w.count('Schaf')}. Schmiede: {'ja' if w.forge else 'nein'}.")
    result=_ki_frage(w,v,"reise","Sollen wir die Reise nach Fjordland vorbereiten?",REISE,lage)
    if result is None:
        return
    entscheidung,_=result
    if entscheidung==REISE[0]:
        v.phase="Vorbereitung"
        v.site=v.site or see.site(w)
        v.hinweis="Der Rat hat die Vorbereitung beschlossen."
        return
    v.phase="Idee"
    v.hinweis="Die Reise wurde abgesagt." if entscheidung=="Absagen" else "Die Entscheidung ist vertagt."
    v.next=w.time+(30 if entscheidung=="Absagen" else 5)*DAY


def _vertagen(w,v,grund,tage=2):
    v.fahrtag=None
    v.freiwillige=()
    v.beraten_ab=w.time+tage*DAY
    v.hinweis=grund
    w.log("Fjordland · "+grund)


def _ki_abfahrt(w,v,supply):
    """Heute und morgen beziehen sich auf den Spieltag, an dem die Beratung begann."""
    tag=int(w.time//DAY)
    b=v.schiff
    belegt=b.driver or b.voyage or w.boarding(b)
    if v.ratstag is not None and (v.ratstag!=tag or supply<VORRAT or belegt):
        w.ki.rat.abbruch("abfahrt")
        v.ratstag=None
    if v.fahrtag is not None and tag>v.fahrtag:
        _vertagen(w,v,"Der Termin ist verstrichen. Der Rat muss neu entscheiden.")
        return
    if supply<VORRAT:
        v.hinweis=f"Es fehlen noch {ceil(VORRAT-supply)} Barren Proviant."
        return
    if belegt:
        v.hinweis="Das Schiff ist belegt."
        return
    if v.fahrtag is None:
        if w.time<v.beraten_ab:
            return
        if v.ratstag is None and w.time%DAY>800:
            v.hinweis="Am nächsten Morgen ist Zeit für die Terminberatung."
            return
        v.ratstag=tag
        v.hinweis="Der Rat bespricht die Abfahrt nach Fjordland."
        result=_ki_frage(w,v,"abfahrt","Wann möchtest du selbst zur Rundreise nach Fjordland aufbrechen?",
                         ABFAHRT,f"Schiff fertig, {int(supply)} Barren Reiseproviant. Mindestens zwei Freiwillige "
                         f"am selben Tag, je {see.PROVIANT} Barren. Bei Gewitter kein Start.")
        if result is None:
            return
        entscheidung,stimmen=result
        v.ratstag=None
        if entscheidung=="Absagen":
            v.phase="Idee"
            w.chest.food+=v.proviant
            v.proviant=0
            v.hinweis="Die Reise wurde abgesagt."
            v.next=w.time+30*DAY
            return
        if entscheidung not in ABFAHRT[:2]:
            _vertagen(w,v,"Der Rat hat keinen Abfahrtstag festgelegt.",5)
            return
        v.fahrtag=tag+ABFAHRT.index(entscheidung)
        v.freiwillige=tuple(p for p,a in stimmen.items() if a==entscheidung)
    if tag<v.fahrtag:
        jahr,t,*_=calendar(v.fahrtag)
        v.hinweis=f"Geplante Abfahrt J{jahr} · Tag {t} · {len(v.freiwillige)} Freiwillige"
    elif w.time%DAY>800:
        _vertagen(w,v,"Für das Treffen am Steg ist es heute zu spät.")
    elif w.time%DAY:  # Am Tageswechsel zuerst Essen und Wasser abrechnen.
        _launch(w,v)


def _vote(w,p):
    if w.werft.schiff and w.werft.reisen:
        if w.stock_days(p)<3:
            return False,"Wir sollten erst die Vorräte im Dorf auffüllen."
        return True,("Am Ostkap gab es Mais. Ich würde wieder hinfahren."
                     if p.personality.curiosity>=60 else "Ich helfe, wenn genug Leute für die Felder bleiben.")
    if not w.forge and w.werft.bedarf and not w.werft.schiff:
        return False,"Womit scheren wir die Schafe? Wir brauchen zuerst eine Schmiede."
    if w.werft.bedarf and not w.count("Schaf") and not w.werft.schiff:
        return False,"Uns fehlen Schafe für das Segel. Wir sollten warten."
    if not w.homes or not w.stores:
        return False,"Erst will ich ein Dach über dem Kopf. Die Reise kann warten."
    if w.stock_days(p)<(2 if p.personality.caution>=65 else 1):
        return False,"Ich bin fürs Warten. Unser Essen reicht kaum fürs Dorf."
    if p.personality.caution>=65:
        return True,f"Ich bin dafür, wenn wir für {see.TAGE} Tage Essen und Wasser mitnehmen."
    if p.personality.curiosity>=65:
        return True,"Ja! Ich möchte wissen, wer an der Küste von Fjordland lebt."
    return True,"Ich helfe mit. Die Schafe können wir alle zwei Tage wieder scheren."


def debate_block(w,adults):
    """Der gleiche Grund steuert die nächste Beratung und die Anzeige."""
    v=w.werft
    if len(adults)<2:
        return "Wir brauchen zwei freie Erwachsene auf Auto auf der Hauptinsel."
    if v.reisen and len(adults)<3:
        return "Für eine neue Reise muss mindestens eine erwachsene Person im Dorf bleiben."
    if not w.stores:
        return "Noch kein Lager. Wir brauchen eine Kiste oder ein fertiges Haus."
    if v.messages:
        if not v.schiff and v.bedarf:
            if not w.forge:
                return "Die Schmiede für die Scheren fehlt."
            if not w.count("Schaf"):
                return "Uns fehlen Schafe für das Segel."
        if not w.homes:
            return "Wir brauchen ein bewohnbares Haus."
        if w.stock_days(adults[0])<1:
            return "Das Dorf hat noch nicht für einen ganzen Tag zu essen."
    if w.time%DAY>950:
        return "Wir beraten morgen früh."
    return ""


def _debate(w,v):
    adults=_adults(w)
    if v.phase=="Idee":
        reason=debate_block(w,adults)
        if reason:
            v.hinweis=reason
            v.next=w.time+180
            return
        v.redner=tuple(sorted(adults,key=lambda p:-p.personality.curiosity)[:5])
        v.stimmen.clear()
        v.gruende.clear()
        v.phase="Beratung"
        v.hinweis="Die Erwachsenen stimmen über die Überfahrt ab."
        say(w,v.redner[0],"Fahren wir wieder nach Fjordland? Wer übernimmt die Herden und Felder?"
            if v.reisen else "Was meint ihr, wagen wir die Reise nach Fjordland? Mit den kleinen Booten kommen wir nicht so weit.")
    else:
        speaker=next((q for q in v.redner if q in adults and q not in v.stimmen),None)
        if speaker:
            yes,text=_vote(w,speaker)
            v.stimmen[speaker]=yes
            if text in v.gruende:
                # Gleicher Einwand, andere Stimme. Den ersten Sprecher nicht nachplappern.
                idx=len(v.stimmen)-2
                if not yes:
                    text=("Stimmt. Eine so lange Reise muss warten.","Ich bleibe auch erst mal hier.",
                          "Dann verschieben wir es.","Ich stimme ebenfalls dagegen.")[idx]
                elif v.schiff:
                    text=("Ich bin auch dabei.","Wer kümmert sich um die Kühe?",
                          "Lasst uns genug Proviant sammeln.","Eine Woche Essen muss im Dorf bleiben.")[idx]
                else:
                    text=("Ich bin auch dabei.","Ich helfe beim Nähen.","Ich kann Garn spinnen.","Ich hole Holz.")[idx]
            v.gruende.add(text)
            say(w,speaker,text)
        else:
            yes=[q for q in adults if v.stimmen.get(q)]
            if len(yes)<2 or len(yes)*2<=len(v.stimmen):
                v.phase="Idee"
                v.hinweis=("Vertagt. Wir prüfen in fünf Tagen, ob genug Helfer und Essen da sind."
                           if v.schiff else "Vertagt. Das Dorf braucht Häuser, Schafe, eine Schmiede und Essen.")
                if adults:
                    say(w,adults[0],"Dann bleiben wir vorerst hier. Wir sprechen später noch einmal über Fjordland.")
                v.next=w.time+5*DAY
                return
            v.phase="Vorbereitung"
            v.site=v.site or see.site(w)
            v.hinweis="Wir sammeln Holz und scheren die Herde."
            if v.schiff:
                v.hinweis="Wir sammeln neuen Reiseproviant."
                say(w,yes[0],"Unser Schiff ist bereit. Jetzt brauchen wir noch genug Reiseproviant.")
            else:
                say(w,yes[0],"Abgemacht! Ich besorge Holz. Für den Rumpf brauchen wir 100 Stück, für die Nähmaschine vier weitere.")
                say(w,yes[1],"Dann kümmere ich mich um das Segel. Wir müssen die Schafe dafür 400-mal scheren.")
    v.next=w.time+20


def _surplus(w):
    residents=sum(p.needs.alive for p in w.people)
    reserve=3*7 if w.werft.reisen else 7
    return max(0,int(w.chest.food)-max(9,residents*reserve))


def _feed_village(w,v):
    """Noch nicht verladener Reiseproviant darf einen Engpass im Dorf überbrücken."""
    if not v.proviant or not w.stores:
        return
    needed=sum(max(0,p.needs.required-p.needs.eaten) for p in w.people
               if p.needs.alive and not p.aboard and area(p)=="Hauptinsel")
    amount=min(v.proviant,ceil(needed-w.chest.food))
    if amount>0:
        v.proviant-=amount
        w.chest.food+=amount
        w.log(f"Die Werft gibt dem Dorf {amount:g} Barren für die heutigen Mahlzeiten zurück.")


def _crew(w,v):
    b=v.schiff
    if b.driver or w.boarding(b) or b.voyage:
        return (),"Schiff belegt. Mit L kannst du die Reise selbst starten."
    if w.weather=="Gewitter":
        return (),"Wir warten am Ufer, bis das Gewitter vorbei ist."
    if w.time%DAY>800:
        return (),"Für den Weg zum Schiff ist es zu spät. Morgen versuchen wir es wieder."
    adults=_adults(w)
    if len(adults)<2:
        return (),"Wir brauchen zwei freie Erwachsene auf Auto auf der Hauptinsel."
    candidates=adults
    if w.ki is not None:
        candidates=[p for p in adults if p in v.freiwillige]
        if len(candidates)<2 or v.fahrtag!=int(w.time//DAY):
            return (),"Heute fehlen zwei Freiwillige für die Überfahrt."
    fit=[p for p in candidates if p.needs.water and p.needs.eaten>=p.needs.required]
    if len(fit)<2:
        return (),"Erst müssen zwei Erwachsene genug gegessen und getrunken haben."
    if w.date[3] in ("Herbst","Winter"):
        fit=[p for p in fit if held(p,"Winterkleidung")]
        if len(fit)<2:
            return (),"Für die Überfahrt im Herbst und Winter brauchen beide einen Mantel."
    # Am Anleger steigen Reiter wie bei den kleinen Booten automatisch ab.
    # Verlorene Herzen heilen nicht. Gut versorgte Verletzte können mitfahren.
    fit=[p for p in fit if not (p.work or p.cargo or p.carrying or p.on_rock or p.swimming)
         and p.task not in ("Zur Küste","Einsteigen","Aussteigen","An Land","Wrack","Rückfahrt")
         and w.seat_available(p,b,"Steuer")]
    if len(fit)<2:
        return (),"Wir warten auf zwei Reisende mit freien Händen und Zugang zum Steg."
    if w.ki is None:
        fit.sort(key=lambda p:(p.needs.hearts,v.stimmen.get(p,False),p.personality.curiosity),reverse=True)
    # Zwei übernehmen die erste Reise. Wer zusätzlich mitfährt, braucht
    # ebenfalls Essen, ohne die Versorgung daheim zu gefährden.
    budget=v.proviant+b.cargo.food+_surplus(w)
    seats=min(b.capacity,int(budget//see.PROVIANT))
    if v.reisen or w.homes and len(adults)>2:
        # Bei einer besiedelten Insel bleiben Helfer für Tiere und Felder zurück.
        seats=min(seats,max(2,len(adults)//3))
    if v.reisen:
        if len(adults)<3:
            return (),"Wir brauchen noch jemanden für die Versorgung des Dorfs."
        if w.chest.food<21*sum(q.needs.alive for q in w.people):
            return (),"Wir lassen sieben Tage Essen im Dorf. Noch reicht der Vorrat nicht."
    if any(p.needs.alive and w.time-p.born<w.adult_age and area(p)=="Hauptinsel" for p in w.people):
        seats=min(seats,len(adults)-1)
        if len(adults)<3:
            return (),"Ein Erwachsener bleibt bei den Kindern. Uns fehlt jemand für die Reise."
    if seats<2:
        return (),"Die Werft legt Proviant für zwei Reisende zurück."
    return tuple(fit[:seats]),""


def _launch(w,v):
    b=v.schiff
    crew,reason=_crew(w,v)
    if not crew:
        v.hinweis=reason
        return
    v.crew=crew
    v.phase="Zum Schiff"
    v.termin=w.time+DAY
    v.hinweis="Die Besatzung trifft sich am Westufer."
    for p in crew:
        w.command(p,"Einsteigen",b,auto=True)
    if w.ki is not None:
        w.log("Zur Werft · "+", ".join(q.name for q in crew))
    else:
        if len(crew)>2:
            say(w,crew[0],f"Wir sind {len(crew)} für die Reise nach Fjordland. Treffen wir uns am Schiff!")
        else:
            say(w,crew[0],f"{crew[1].name}, komm zum Schiff! Wir fahren zusammen nach Fjordland.")
        say(w,crew[1],"Ich komme. Der Proviant ist verstaut, ich fülle noch die Wasserfässer.")
    v.next=w.time+1


def _journey(w,v):
    b=v.schiff
    v.next=w.time+3
    if v.phase=="Zum Schiff":
        # Nur in klassischen Runden können am Steg noch weitere Personen zusteigen.
        bereit=(set(v.crew).issubset(b.occupants) and not b.pending and not w.boarding(b))
        genug=(b.cargo.food+v.proviant+w.chest.food>=see.PROVIANT*len(b.occupants))
        ungueltig=False
        if w.ki is not None:
            # Während des Fußwegs kann sich der Vorrat ändern oder jemand zusteigen.
            ungueltig=(v.fahrtag!=int(w.time//DAY) or len(v.crew)<2
                       or any(q not in v.crew for q in b.occupants)
                       or any(q not in v.freiwillige or q.manual or not q.needs.alive for q in v.crew))
            bereit=bereit and not ungueltig
            genug=b.cargo.food+v.proviant+_surplus(w)>=see.PROVIANT*len(v.crew)
        if b.voyage or (w.weather!="Gewitter" and bereit and genug and see.start(w,b.driver)):
            v.crew=b.occupants
            v.phase="Auf See"
            v.hinweis="Kurs West zum Ostkap von Fjordland."
            if w.ki is None:
                say(w,b.driver,"Alle an Bord! Wir setzen das Segel. Haltet Ausschau nach den Felsen.")
            v.fahrtag=None
            v.freiwillige=()
        elif ungueltig or w.time>v.termin or any(not p.needs.alive or p.manual or
                (p.boat is not b and p not in w.boarding(b)) for p in v.crew):
            for q in v.crew:
                if q.needs.alive and not q.manual:
                    if q.boat is b:
                        w.exit_boat(q,True,lambda reason:False)
                    elif q in w.boarding(b):
                        q.go("Wartet")
            v.phase="Vorbereitung"
            v.crew=()
            v.hinweis="Die Gruppe war unvollständig. Wir verabreden uns neu."
            v.next=w.time+300
            if w.ki is not None:
                _vertagen(w,v,"Abfahrt ausgefallen. Der Rat bestimmt einen neuen Termin.")
        return
    crew=[p for p in v.crew if p.needs.alive]
    if not crew:
        v.phase="Unterbrochen"
        v.crew=()
        v.hinweis="Die Werft wartet auf Nachricht von der Reise."
        return
    if not b.voyage:
        v.phase="Zurück"
        if w.ki is None:
            say(w,crew[0],"Wir sind wieder zu Hause! Unser großes Schiff hat die Überfahrt nach Fjordland geschafft.")
            v.naechstes_jahr=w.date[0]+1
            v.next=(int(w.time//DAY)+w.date[2]-w.date[1]+1)*DAY
        else:
            v.next=w.time+7*DAY
        v.hinweis="Zurück im Heimathafen. Das Schiff kann erneut auslaufen."
        v.crew=()
        return
    if b.voyage.returning:
        v.phase="Heimfahrt"
        v.hinweis="Auf dem Rückweg zur Hauptinsel."
    elif v.phase=="Auf See" and not b.driver:
        v.phase="Am Ostkap"
        v.termin=w.time+480
        v.hinweis="Landgang bei den Leuten am Ostkap."
        if w.ki is None:
            say(w,crew[0],"Land in Sicht! Am Ostkap von Fjordland liegt ein Dorf. Gehen wir hinüber.")
    elif v.phase=="Am Ostkap" and w.time>=v.termin and not any(p.manual or p.task=="Zum Ostkap" for p in crew):
        # Bei einer nächtlichen Ankunft zuerst den Hafenort besuchen.
        if not all(p.name in w.gifts for p in crew) and (w.time%DAY>=DAY-NIGHT or w.time%DAY<180):
            return
        rueckfahrt=see.start(w,crew[0])
        if rueckfahrt and w.ki is None:
            if all(p.name in w.gifts for p in crew):
                say(w,crew[-1],"Die Leute hier haben uns Mais gegeben! Treffen wir uns am Steg für die Heimfahrt.")
            else:
                say(w,crew[-1],"Treffen wir uns wieder am Steg. Es ist Zeit für die Heimfahrt.")
        v.termin=w.time+120


def tick(w):
    v=w.werft
    v.next=w.time+30
    if v.phase=="Zurück" and v.schiff:
        if v.schiff.voyage or v.schiff.occupants or w.boarding(v.schiff):
            v.next=w.time+300
            return
        if w.ki is None and w.date[0]<v.naechstes_jahr:
            v.next=(int(w.time//DAY)+w.date[2]-w.date[1]+1)*DAY
            return
        v.phase="Idee"
        v.hinweis="Das Dorf bespricht eine weitere Fahrt."
    if v.phase in ("Idee","Beratung"):
        if w.ki is not None:
            _ki_reise(w,v)
        else:
            _debate(w,v)
    elif v.aktiv:
        _feed_village(w,v)
        supply=v.proviant+(v.schiff.cargo.food if v.schiff else 0)
        if supply<VORRAT:
            n=min(_surplus(w),ceil(VORRAT-supply))
            w.chest.food-=n
            v.proviant+=n
            supply+=n
        if v.schiff:
            if w.ki is not None:
                _ki_abfahrt(w,v,supply)
            elif supply>=VORRAT:
                _launch(w,v)
            else:
                v.hinweis=f"Es fehlen noch {ceil(VORRAT-supply)} Barren Proviant."
                if v.reisen:
                    v.hinweis+=" Sieben Tage Essen bleiben im Dorf."
    elif v.crew:
        _journey(w,v)
    else:
        v.next=float("inf")



def _deliver(w,p,manual=False):
    """Überzähliges Rohholz und fertige Waren aus dem persönlichen Vorrat abgeben."""
    v=w.werft
    stock=inventory(w,p)
    parts={}
    if not v.maschine:
        parts["Werkholz"]=min(stock["Werkholz"],max(0,4-v.werkholz))
    parts["Holz"]=min(max(0,stock["Holz"]-(0 if manual else 3)),max(0,see.HOLZ-v.holz))
    parts["Stoff"]=min(stock["Stoff"],v.bedarf)
    if manual:
        free=v.bedarf-parts["Stoff"]
        parts["Faden"]=min(stock["Faden"]//FADEN_PRO_WOLLE,free)*FADEN_PRO_WOLLE
        parts["Wolle"]=min(stock["Wolle"],free-parts["Faden"]//FADEN_PRO_WOLLE)
    parts={k:n for k,n in parts.items() if n>0}
    if not parts or not pay(w,p,parts):
        return False
    for k,n in parts.items():
        setattr(v,k.lower(),getattr(v,k.lower())+n)
    w.log(p.name+" liefert "+", ".join(f"{n} {k}" for k,n in parts.items())+" an die Werft.")
    return True


def command(w,p,task,auto,fail):
    v=w.werft
    if area(p)!="Hauptinsel" or p.aboard:
        return fail("Dafür musst du auf der Hauptinsel sein.")
    if task=="Segelgarn":
        if inventory(w,p)["Wolle"]:
            return w.command(p,"Faden",auto=auto)
        if not w.stores or v.wolle<=sum(q.needs.alive and q.task==task for q in w.people):
            return fail("Zum Spinnen fehlt eine Wolle.")
        w.leave(p)
        p.manual=not auto
        w.go_land(p,"Spinnt Garn für das Segel",w.stores[0],task)
        return True
    if v.schiff:
        return fail("Das Schiff ist schon fertig.")
    if task=="Werft beliefern":
        if not _deliver(w,p,manual=True):
            return fail("Kein passendes Material für die Werft dabei.")
        return True
    if v.holz<see.HOLZ or v.stoff<see.STOFF:
        return fail("Die Werft braucht 100 Holz und 400 Stoff.")
    if any(q.needs.alive and q.task==task for q in w.people):
        return fail("Das Schiff ist schon im Bau.")
    v.site=v.site or see.site(w)
    if not v.site:
        return fail("Am Westufer ist kein freier Anleger.")
    w.leave(p)
    p.manual=not auto
    w.go_land(p,"Baut das große Schiff",v.pos,task)
    return True


def done(w,p,task):
    v=w.werft
    if task=="Werftholz" and v.holz and v.werkholz<4 and not v.maschine:
        v.holz-=1
        v.werkholz+=1
        w.learn(p,"Werkholz")
    elif task=="Segelgarn" and v.wolle:
        v.wolle-=1
        v.faden+=FADEN_PRO_WOLLE
        w.learn(p,"Faden")
    elif task=="Großschiff" and not v.schiff:
        v.schiff=see.build(w,p,v.site)
        if not v.schiff:
            v.site=see.site(w)
            w.log("Die Werft sucht einen neuen Liegeplatz.")
            return
        if w.ki is None:
            say(w,p,"Der Rumpf ist dicht und das Segel sitzt. Unser Schiff liegt am Westufer!")
        else:
            w.log("Das große Schiff ist fertig und liegt am Westufer.")
        if not p.manual:
            v.phase="Vorbereitung"


def _shears(w,p,s):
    # Eine verlegte Schere auf der anderen Seite der Insel ist noch benutzbar.
    # Werkzeuge in der Mine oder auf einem anderen Eiland dürfen die Schmiede
    # währenddessen nicht für alle anderen blockieren.
    if equip(w,p,"Schere") or retrieve(w,p,"Schere"):
        return True
    pile=min((a for a in p.piles if a.area=="Hauptinsel" and a.name=="Schere" and not water(*a.pos)),
             key=lambda a:dist(a.pos,p.pos),default=None)
    if pile and dist(p.pos,pile.pos)/LAND_SPEED < DAY-NIGHT-w.time%DAY:
        w.leave(p)
        w.go_land(p,"Holt die Schere für die Werft",pile.pos,"Werkzeug holen",pile)
        return True
    workers=_adults(w)
    if any(q is not p and (held(q,"Schere") or q.task=="Schere"
            or q.task in ("Werkzeug holen","Aufheben") and q.target.name in ("Schere","Eisen"))
            for q in workers):
        return False
    # Eine herrenlose Schere ist wertvoller als das einzelne Eisen für
    # einen Ersatz. Zum Fund gehen, damit kein Material ins Inventar springt.
    lost=min((a for a in w.unowned if a.area=="Hauptinsel" and a.name in ("Schere","Eisen")
              and (a.name=="Schere" or not p.bag["Eisen"]) and fits(p,a) and not water(*a.pos)
              and dist(a.pos,p.pos)/LAND_SPEED < DAY-NIGHT-w.time%DAY
              and not any(q.task=="Aufheben" and q.target is a for q in w.people)),
             key=lambda a:(a.name!="Schere",dist(a.pos,p.pos)),default=None)
    if lost and w.command(p,"Aufheben",lost,auto=True):
        return True
    if s.bag["Eisen"] and p.bag["Eisen"]:
        return w.command(p,"Schere",auto=True)
    if any(q is not p and q.bag["Eisen"] and inventory(w,q)["Eisen"] for q in workers):
        return False
    if any(q.needs.alive and not q.manual and (q.task in ("Eisen holen","Expedition")
            or q.cave and q.mine_goal in ("Eisen","Erkunden")) for q in w.people if q is not p):
        return False
    if best(p,"Spitzhacke"):
        # Bei einer gewöhnlichen Eisenbestellung wird nur der beleuchtete
        # Eingang bearbeitet. Eine Erkundung kann Fackeln setzen und absteigen.
        if w.time-p.last_trip>3*DAY and not any(n.kind=="Eisen" for n in w.exposed(0)):
            if not (s.bag["Holz"] or s.bag["Fackel"]) and w.command(p,"Holz",auto=True):
                return True
            w.leave(p)
            w.go_land(p,"Sucht Eisen für eine neue Schere",CAVE,"Expedition")
            return True
        return w.command(p,"Eisen holen",auto=True)
    if retrieve(w,p,"Eisenspitzhacke") or retrieve(w,p,"Spitzhacke"):
        return True
    if p.role==1 or all(q.role!=1 for q in workers):
        missing=RECIPES["Spitzhacke"].missing(inventory(w,p))
        return w.command(p,next(iter(missing),"Spitzhacke"),auto=True)
    return False


def plan(w,p,s,action):
    v=w.werft
    if (s.child or s.hungry or s.thirsty or s.carrying or s.night or p in w.meetings
            or s.low and not s.procuring or not w.stores or w.time%DAY>990
            or action in ("Wohnen","Schlafen","Lager","Feuer an","Winterkleidung","Kleider abgeben","Haus")):
        return False
    if v.schiff:
        return False
    # Frühe Hausgründung und die Winterversorgung haben Vorrang.
    if len(w.homes)<4 and w.time<110*DAY and not s.my_house:
        return False
    if not s.my_house and int(w.time//DAY)%3==0:
        return False
    if w.date[3] in ("Herbst","Winter") and not held(p,"Winterkleidung") and action in ("Schere","Wolle"):
        return False
    if v.holz<see.HOLZ or s.bag["Stoff"] or not v.maschine:
        _deliver(w,p)
    busy=[q.task for q in w.people if q.needs.alive]
    def order(name):
        return w.command(p,name,auto=True)
    def work(job,task):
        w.leave(p)
        w.go_land(p,job,w.stores[0],task)
        return True
    if v.stoff>=see.STOFF and v.holz>=see.HOLZ:
        return "Großschiff" not in busy and order("Großschiff")
    if (held(p,"Schere") and v.wolle<10 and v.bedarf>sum(q.werftschur and q.needs.alive for q in w.people)
            and order("Wolle")):
        p.job="Schert für die Werft"
        p.werftschur=True
        return True
    if v.bedarf and v.wolle<6 and not held(p,"Schere"):
        if _shears(w,p,s):
            return True
    if not v.maschine and v.werkholz<4 and v.holz>busy.count("Werftholz") and v.werkholz+busy.count("Werftholz")<4:
        return work("Bearbeitet Holz für die Nähmaschine","Werftholz")
    if not v.maschine and v.werkholz>=4 and "Nähmaschine" not in busy and order("Nähmaschine"):
        return True
    if v.maschine and v.faden>=FADEN_PRO_WOLLE and "Stoff" not in busy and order("Stoff"):
        return True
    if v.wolle>busy.count("Segelgarn") and v.faden<12000:
        return work("Spinnt Garn für das Segel","Segelgarn")
    if v.holz<see.HOLZ and "Holz" not in busy:
        return order("Holz")
    return False

