"""Der KI-Inselrat entscheidet über das Zeltlager. Kein Modell oder Fenster nötig."""
import queue
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fuenfergruppe import erweitern
from insel_ki import IslandAI
from inselrat import CAMP_OPTIONS
from natur import LANDING
from regeln import DAY
from simulation import World
from test_boote import moor


ANGRIFF, SPAETER, UMGEHEN = CAMP_OPTIONS


class Rat:
    def __init__(self):
        self.fragen=[]
        self.abgebrochen=[]
        self.antwort=None

    def frage(self,w,key,thema,optionen,teilnehmer,lage):
        self.fragen.append((key,optionen,teilnehmer,lage))
        ergebnis,self.antwort=self.antwort,None
        return ergebnis

    def abbruch(self,key):
        self.abgebrochen.append(key)


class BarbarenratTests(unittest.TestCase):
    def setUp(self):
        self.w=w=World(338)
        erweitern(w)
        self.rat=Rat()
        w.ki=SimpleNamespace(founders=tuple(w.people),rat=self.rat)
        self.c=w.council
        w.chest.food=50
        for p in w.people:
            p.bag["Speer"]=1
            p.needs.eat(3)
            p.needs.drink("Bach")
        w.report_camp(w.people[2])
        w.time=self.c.next_meeting

    def abstimmen(self,*stimmen):
        self.rat.antwort=dict(zip(self.w.people,stimmen,strict=True))
        self.w.council_tick()

    def test_ohne_modellantwort_keine_ersatzabstimmung(self):
        w=self.w
        with patch.object(w,"opinion",side_effect=AssertionError):
            for enabled,fast,error in ((False,False,""),(True,True,""),(True,False,"offline")):
                w.ki.enabled,w.ki.fast,w.ki.error=enabled,fast,error
                w.council_tick()
                w.time+=8*DAY
        self.assertEqual(self.c.stage,"Beratung")
        self.assertFalse(self.c.crew or self.c.attempts or w.council_messages)
        self.assertEqual(len(self.rat.fragen),3)
        key,options,adults,facts=self.rat.fragen[0]
        self.assertEqual((key,options,adults),("barbaren",CAMP_OPTIONS,w.people))
        self.assertIn("Wetter",facts)

    def test_schlusswort_kann_angriffsmehrheit_im_zeitraffer_umkehren(self):
        w=self.w
        worker=SimpleNamespace(jobs=queue.Queue(1),results=queue.SimpleQueue())
        w.ki=IslandAI(w,worker)
        w.council_tick()
        w.ki.tick(w,600)
        for i,wahl in enumerate((ANGRIFF,ANGRIFF,ANGRIFF,UMGEHEN,UMGEHEN,UMGEHEN)):
            self.assertEqual(self.c.stage,"Beratung")
            token,prompt,optionen=worker.jobs.get_nowait()
            self.assertEqual(optionen,CAMP_OPTIONS)
            if i:
                self.assertIn(f"Argument {i-1}",prompt[-1]["content"])
            worker.results.put((token,wahl,f"Argument {i}",1.0,""))
            w.ki.tick(w,600)
            w.council_tick()
        self.assertEqual(self.c.stage,"Umgehen")
        self.assertEqual(self.c.votes[w.people[0]],UMGEHEN)
        self.assertEqual(len(w.council_messages),6)
        self.assertFalse(self.c.crew)

    def test_nur_verfuegbare_gruender_und_abbruch(self):
        w=self.w
        a,b,c,d,e=w.people
        a.manual=True
        b.born=w.time
        c.needs.hearts=0
        w.council_tick()
        self.assertEqual(self.rat.fragen[-1][2],[d,e])
        d.manual=True
        w.council_tick()
        self.assertEqual(self.rat.abgebrochen,["barbaren"])
        self.assertEqual(self.c.stage,"abwarten")

    def test_lager_weg_waehrend_beratung(self):
        w=self.w
        w.council_tick()
        for g in w.guards:
            g.hp=0
        w.council_tick()
        self.assertEqual(self.rat.abgebrochen,["barbaren"])
        self.assertEqual(self.c.stage,"Frieden")

    def test_ohne_mehrheit_erst_vier_tage_spaeter_neu_fragen(self):
        w=self.w
        self.abstimmen(ANGRIFF,ANGRIFF,SPAETER,UMGEHEN,UMGEHEN)
        self.assertFalse(self.c.crew)
        self.assertEqual(self.c.next_meeting,w.time+4*DAY)
        w.time=self.c.next_meeting-1
        w.council_tick()
        self.assertEqual(len(self.rat.fragen),1)
        w.time+=1
        w.council_tick()
        self.assertEqual(len(self.rat.fragen),2)

    def test_umgehen_stoppt_annaeherung_aber_nicht_selbstverteidigung(self):
        w=self.w
        p=w.people[2]
        g=w.guards[0]
        p.forest,p.pos=True,g.pos
        self.assertTrue(w.command(p,"Saatgut",auto=True))
        self.abstimmen(UMGEHEN,UMGEHEN,UMGEHEN,ANGRIFF,ANGRIFF)
        w.time+=30*DAY
        w.council_tick()
        self.assertEqual(self.c.stage,"Umgehen")
        self.assertNotEqual(p.task,"Saatgut")
        self.assertFalse(w.command(p,"Saatgut",auto=True))
        self.assertFalse(w.command(p,"Angreifen",auto=True))
        self.assertFalse(w.council_messages)
        g.strike=w.time
        w.camp_tick(p)
        self.assertEqual((p.needs.hearts,p.task,p.target),(1,"Angreifen",g))
        self.assertTrue(w.command(p,"Angreifen"))  # Manueller Auftrag bleibt erlaubt.

    def test_keine_ersatzleute_fuer_verletzte(self):
        for p in self.w.people[:2]:
            p.needs.hearts=1
        self.abstimmen(ANGRIFF,ANGRIFF,ANGRIFF,SPAETER,UMGEHEN)
        self.assertFalse(self.c.crew)
        self.assertIn("Freiwillige",self.w.council_status)

    def test_echter_aufbruch_nur_mit_freiwilligen_boot_waffen_und_sicherem_wetter(self):
        w=self.w
        w.ki=IslandAI(w,None)
        w.ki.rat=self.rat
        a,b,c,d,e=w.people
        c.needs.hearts=1
        self.abstimmen(ANGRIFF,ANGRIFF,ANGRIFF,SPAETER,UMGEHEN)
        self.assertEqual(set(self.c.crew),{a,b})
        self.assertTrue(any("Angriff beschlossen" in msg for _,msg in w.events))
        for p in self.c.crew:
            p.pos=LANDING
            p.go("Am Steg",task="Warten")
        w.council_tick()
        self.assertEqual(self.c.stage,"Vorbereitung")
        moor(w,a)
        b.bag["Speer"]=0
        w.council_tick()
        self.assertEqual(self.c.stage,"Vorbereitung")
        b.bag["Speer"]=1
        w.change_weather("Gewitter")
        w.council_tick()
        self.assertEqual(self.c.stage,"Vorbereitung")
        w.change_weather("Sonnig")
        for p in (c,d,e):
            p.manual=True
        w.advance(1)
        self.assertEqual(self.c.stage,"Überfahrt")
        self.assertTrue(all(p.task=="Einsteigen" for p in self.c.crew))
        for _ in range(230):
            w.advance(1)
            if self.c.stage=="Angriff":
                break
        self.assertEqual(self.c.stage,"Angriff")
        self.assertTrue(all(p.forest and p.target is self.c.opponent for p in self.c.crew))
        self.assertFalse(w.council_messages)

    def test_klassischer_rat_weiter_mit_persoenlichkeiten(self):
        w=World(338)
        w.report_camp(w.people[2])
        w.time=w.council.next_meeting
        w.council_tick()
        self.assertTrue(w.council_messages)
        self.assertEqual(w.council.stage,"Beratung")
        self.assertCountEqual(w.council.speakers,w.people)


if __name__=="__main__":
    unittest.main()
