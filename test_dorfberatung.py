"""Realer Spielablauf mit kontrollierten, zeitversetzten Antworten."""
import queue
from types import SimpleNamespace
import unittest

from fuenfergruppe import erweitern
from insel_ki import IslandAI, available
from inventar16 import limit, inventory
from simulation import World
from werkstatt import House


class Beratungen(unittest.TestCase):
    def setUp(self):
        self.worker=SimpleNamespace(jobs=queue.Queue(1),results=queue.SimpleQueue())
        self.w=w=World(338)
        erweitern(w)
        self.a=w.ki=IslandAI(w,self.worker)
        w.chest_pos=(0,120)
        w.chest.food=300
        self.p=p=w.people[0]
        for q in w.people:
            q.needs.drink("Bach")
            q.needs.eat(3)
        p.bag.update(Holz=20,Stein=30,Schilf=2)
        limit(w,p)

    def start(self):
        w=self.w
        self.assertFalse(w.command(self.p,"Haus",auto=True))
        self.assertEqual(len(set(w.bauwahl.values())),3)
        self.assertIsNone(w.bauplatz)
        self.assertFalse(w.houses)
        self.a.tick(w,600)
        return w.bauwahl["Trinkwasser"]

    def waehle(self,*stimmen):
        a,w=self.a,self.w
        for i,wahl in enumerate(stimmen):
            token,msg,opts=self.worker.jobs.get_nowait()
            self.assertIn(wahl,opts)
            if i:
                self.assertIn("Argument "+str(i),msg[-1]["content"])
            self.worker.results.put((token,wahl,"Argument "+str(i+1),1,""))
            a.tick(w,600)
        w.time+=3
        w.baurat()

    def test_wunschstandort_bis_zum_baubeginn_kein_doppelbau(self):
        w,p=self.w,self.p
        platz=self.start()
        self.waehle(*(["Trinkwasser"]*5))
        self.assertEqual(platz,w.bauplatz)
        self.assertTrue(w.command(p,"Haus",auto=True))
        self.assertEqual(p.goal,platz)
        q=w.people[1]
        q.bag.update(Holz=20,Stein=30,Schilf=2)
        self.assertFalse(w.command(q,"Haus",auto=True))
        for _ in range(500):
            w.advance(1)
            if w.houses:
                break
        self.assertEqual([h.pos for h in w.houses],[platz])
        self.assertIsNone(w.bauplatz)
        self.assertEqual(inventory(w,p)["Holz"],0)

    def test_keine_stimmen_bei_fehler_und_verspaeteten_antworten(self):
        a,w=self.a,self.w
        self.start()
        token,_,options=self.worker.jobs.get_nowait()
        a.receive(w,token,None,"",1,"Fehler")
        self.assertFalse(w.council_messages)
        self.assertFalse(w.command(self.p,"Haus",auto=True))
        a.retry_at=0
        a.tick(w,600)
        token,_,_=self.worker.jobs.get_nowait()
        a.rat.abbruch("bau")
        a.receive(w,token,options[0],"zu spät",1,"")
        self.assertFalse(w.council_messages)
        self.assertFalse(w.bauplatz)

    def test_freie_entscheidung_und_schlusswort_zaehlt_nur_einmal(self):
        w=self.w
        self.start()
        self.waehle("Kurzer Weg","Kurzer Weg","Kurzer Weg","Abwarten","Abwarten","Abwarten")
        self.assertFalse(w.bauplatz)
        self.assertEqual(len(w.council_messages),6)
        self.assertFalse(w.command(self.p,"Haus",auto=True))
        self.assertGreater(w.baurat_ab,w.time)
        self.assertFalse(w.bauwahl)
        self.assertEqual(inventory(w,self.p)["Holz"],20)

    def test_kein_ausweichen_bei_belegtem_bauplatz(self):
        w,p=self.w,self.p
        platz=self.start()
        self.waehle(*(["Trinkwasser"]*5))
        w.houses.append(House(platz,"Finn",0))
        self.assertFalse(w.command(p,"Haus",auto=True))
        self.assertNotIn(platz,w.bauwahl.values())
        self.assertIsNone(w.bauplatz)
        self.assertEqual(inventory(w,p)["Holz"],20)

    def test_mehr_als_sammeln_und_tatsaechlicher_auftrag(self):
        w,a,p=self.w,self.a,self.p
        self.assertIn("Haus",available(w,p,a.memory[p]))
        a.tick(w,1)
        token,_,opts=self.worker.jobs.get_nowait()
        self.assertIn("Hacke",opts)
        a.receive(w,token,"Hacke","Ich baue eine Hacke.",1,"")
        w.decide(p)
        self.assertEqual(p.task,"Hacke")

    def test_bei_neuer_runde_oder_pause_keine_fremde_stimme(self):
        a,w=self.a,self.w
        self.start()
        token,_,opts=self.worker.jobs.get_nowait()
        a.toggle()
        a.receive(w,token,opts[0],"alt",1,"")
        self.assertFalse(w.council_messages)
        a.toggle()
        a.tick(w,600)
        token,_,opts=self.worker.jobs.get_nowait()
        w.ki=IslandAI(w,self.worker)
        w.ki.receive(w,token,opts[0],"alt",1,"")
        self.assertFalse(w.council_messages)

    def test_nachfolge_erst_nach_meldung_und_mit_eigenem_gedaechtnis(self):
        from simulation import Explorer
        w,p,a=self.w,self.p,self.a
        q=Explorer("Neue",p.sprite,p.color,p.pos,p.role)
        w.people.append(q)
        a.memory[p].last="Gold"
        p.needs.hearts=0
        a.tick(w,600)
        self.assertNotIn(q,a.founders)
        w.reported_deaths.add(p.name)
        a.tick(w,600)
        self.assertEqual(len(a.memory),5)
        self.assertNotIn(p,a.memory)
        self.assertIn(q,a.founders)
        self.assertNotEqual(a.memory[q].last,"Gold")

    def test_lager_als_echte_modellaktionen(self):
        import lager24
        w,p,a=self.w,self.p,self.a
        h=House(p.pos,p.name,w.time,resident=p.name)
        w.houses.append(h)
        w.chest_pos=p.pos
        p.bag["Gold"]=1
        limit(w,p)
        for aktion,privat in (("Haus lagern Gold",True),("Kiste lagern Holz",False)):
            a.cursor=0
            a.memory[p].next_at=0
            a.tick(w,1)
            tok,_,opts=self.worker.jobs.get_nowait()
            self.assertIn(aktion,opts)
            a.receive(w,tok,aktion,"Vorrat",1,"")
            w.decide(p)
            self.assertIn(aktion.split()[-1],[s.name for s in lager24.ablage(w,p,privat)])
        self.assertEqual(a.memory[p].executed,2)
        self.assertEqual(p.bag["Gold"],0)
        self.assertEqual(p.bag["Holz"],19)

    def test_automatisches_aufraeumen_beim_heimkommen(self):
        import lager24
        w,p=self.w,self.p
        h=House(p.pos,p.name,w.time,resident=p.name)
        w.houses.append(h)
        p.bag["Gold"]=1
        limit(w,p)
        self.assertTrue(w.command(p,"Wohnen",auto=True))
        w.arrive(p)
        self.assertIn("Gold",[s.name for s in lager24.ablage(w,p,True)])
        self.assertIsNone(lager24.ablage(w,w.people[1],True))

    def test_6000_fach_bremst_vor_der_terminabstimmung(self):
        import fernreise, expedition
        w,a=self.w,self.a
        v=w.werft
        v.phase="Vorbereitung"
        v.site=fernreise.site(w)
        v.holz,v.stoff,v.proviant=100,400,expedition.VORRAT
        for p in w.people:
            p.pos=v.pos
        expedition.done(w,w.people[0],"Großschiff")
        v.next=w.time
        a.tick(w,6000)
        w.advance(1500,stop_at_vote=True)
        self.assertLess(w.time,800)
        self.assertTrue(a.beraet)
        a.tick(w,6000)
        for _ in range(5):
            token,_,options=self.worker.jobs.get_nowait()
            self.assertIn("Heute mitfahren",options)
            self.worker.results.put((token,"Heute mitfahren","Ich bin bereit.",.1,""))
            a.tick(w,6000)
        self.assertFalse(a.beraet)
        w.advance(6,stop_at_vote=True)
        self.assertTrue(v.crew)
        self.assertEqual(v.fahrtag,0)
