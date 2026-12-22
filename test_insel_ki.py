"""Reproduzierbare Tests der Spielanbindung ohne Downloads und ohne laufende KI."""
import queue
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fuenfergruppe import erweitern
from insel_ki import IslandAI, Memory, available, prompt
from lokalmodell import LocalModel, Worker, MODEL
from regeln import DAY, NIGHT
from simulation import World


class PlayerTests(unittest.TestCase):
    def setUp(self):
        self.worker = SimpleNamespace(jobs=queue.Queue(1),results=queue.SimpleQueue())
        self.w = w = World(338)
        erweitern(w)
        self.a = w.ki = IslandAI(w,self.worker)
        self.p = w.people[0]

    def reply(self,choice="Beeren",line="Ich pflücke Beeren."):
        token,_,options = self.worker.jobs.get_nowait()
        self.assertIn(choice,options)
        self.worker.results.put((token,choice,line,2,""))

    def test_jede_figur_spricht_und_handelt_selbst(self):
        w,a = self.w,self.a
        texts = []
        for i,p in enumerate(a.founders):
            a.tick(w,1)
            self.assertEqual(p.name,a.busy)
            action=("Holz","Stein","Beeren","Holz","Stein")[i%5]
            texts.append(f"Ich sammle {action}.")
            self.reply(action,texts[-1])
            w.advance(1)
        a.tick(w,1)
        self.assertEqual([line for _,_,_,line in list(w.messages) if line.startswith("KI · ")],
                         ["KI · "+line for line in reversed(texts)])
        self.assertTrue(all(b.answers==1 for b in a.memory.values()))
        w.advance(450)
        self.assertTrue(all(b.executed==1 for b in a.memory.values()))
        self.assertGreater(sum(b.done for b in a.memory.values()),0)

    def test_realer_ertrag_statt_erfundener_chatwerte(self):
        w,a,p = self.w,self.a,self.p
        for q in w.people[1:]:
            q.manual=True
        a.tick(w,1)
        self.reply("Beeren","Ich erwarte 100 Barren.")
        a.tick(w,1)
        for _ in range(650):
            w.advance(1)
            if a.memory[p].done:
                break
        b = a.memory[p]
        self.assertIn("Beeren",b.stats)
        self.assertEqual(b.stats["Beeren"].yield_total,.25)
        self.assertGreater(b.stats["Beeren"].seconds,0)
        self.assertIn("0,25",b.last)
        self.assertIn("0.25 Barren",prompt(w,p,b,available(w,p,b))[1]["content"])
        self.assertFalse(a.memory[w.people[1]].stats)

    def test_widerspruch_im_satz_zeigt_nur_die_aktion(self):
        self.a.tick(self.w,1)
        self.reply("Holz","Ich suche Holz in der Küche der Nachbarinsel.")
        self.a.tick(self.w,1)
        self.assertEqual(self.w.messages[0][3],"KI · Holz")
        self.assertNotIn("Küche",self.a.memory[self.p].plan)

    def test_erfahrungen_aendern_die_naechste_auswahl(self):
        b = Memory()
        now = DAY-NIGHT-200
        self.assertTrue(b.worthwhile("Beeren",now,3))
        b.learn("Beeren",.25,60,now)
        self.assertFalse(b.worthwhile("Beeren",now,3))
        self.assertTrue(b.worthwhile("Beeren",now,.25))
        self.assertTrue(b.worthwhile("Beeren",DAY+120,3))
        b.learn("Stein",0,10,120)
        self.assertFalse(b.worthwhile("Stein",130,0))
        self.assertTrue(b.worthwhile("Stein",330,0))

    def test_kein_alter_plan_nach_wechsel_oder_tod(self):
        for mode in ("Neu","Manuell","Tod","Zeit","Pause","Schnell"):
            with self.subTest(mode=mode):
                w=World(338)
                erweitern(w)
                a,p=IslandAI(w,self.worker),w.people[0]
                a.tick(w,1)
                self.reply(line="Nicht anzeigen")
                if mode=="Neu":
                    a=IslandAI(w,self.worker)
                elif mode=="Manuell":
                    p.manual=True
                elif mode=="Tod":
                    p.needs.hearts=0
                elif mode=="Zeit":
                    w.time+=490
                elif mode=="Pause":
                    a.toggle()
                a.tick(w,60 if mode=="Schnell" else 1)
                self.assertFalse(any("Nicht anzeigen" in row[3] for row in w.messages))
                self.assertFalse(a.memory[p].pending)
                if not self.worker.jobs.empty():
                    self.worker.jobs.get_nowait()

    def test_hohes_tempo_und_verbindungsfehler_blockieren_nicht(self):
        a,w = self.a,self.w
        a.tick(w,6000)
        self.assertTrue(self.worker.jobs.empty())
        a.tick(w,1)
        token,_,_=self.worker.jobs.get_nowait()
        self.worker.results.put((token,None,"",.1,"Kein Dienst"))
        a.tick(w,1)
        self.assertFalse(a.online)
        self.assertIn("Spielregeln",a.status)
        w.advance(10)
        self.assertTrue(all(p.distance>0 for p in w.people))

    def test_nur_zugelassene_aktionen_und_begrenzter_klartext(self):
        model=LocalModel()
        with patch.object(model,"request") as ask:
            ask.return_value={"message":{"content":'{"aktion":"Auto","satz":"Los!"}'}}
            with self.assertRaises(ValueError):
                model.ask([],("Holz",))
            ask.return_value={"message":{"content":'{"aktion":"Holz","satz":"'+'x'*500+'"}'}}
            self.assertEqual(model.ask([],("Holz",)),("Holz","x"*110))

    def test_echter_hintergrundthread_bremst_die_welt_nicht(self):
        started,release=Event(),Event()
        class Fake:
            def start(self):
                return [{"name":MODEL}]
            def ask(self,messages,choices):
                started.set()
                release.wait(5)
                return "Holz","Ich suche Holz."
            def close(self):
                release.set()
        worker=Worker(Fake())
        try:
            self.a.worker=worker
            self.a.tick(self.w,1)
            self.assertTrue(started.wait(2))
            self.w.advance(3)
            self.assertGreater(self.p.distance,0)
            self.assertEqual(self.a.busy,self.p.name)
            release.set()
            self.a.receive(self.w,*worker.results.get(timeout=2))
            self.assertEqual(self.a.memory[self.p].answers,1)
        finally:
            worker.close()
