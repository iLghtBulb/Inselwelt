"""Reisehindernisse, Nachschub für die Werft und Nachweis der Rückkehr."""
import math
import unittest
from types import SimpleNamespace

import expedition
import fernreise
import inventar16
from regeln import DAY
from simulation import World, Animal
from werkstatt import House


class WerftversorgungTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        v=self.v=w.werft
        w.weather_until=math.inf
        w.chest_pos=(0,120)
        w.forge=(25,25)
        w.houses.append(House((200,140),"Mira",w.time))
        w.chest.food=41
        for p in w.people:
            p.wait=500
            p.needs.eat(3)
            p.needs.drink("Bach")

    def schiff(self):
        w,v=self.w,self.v
        v.site=fernreise.site(w)
        v.phase="Vorbereitung"
        v.next=0
        v.holz,v.stoff,v.proviant=100,400,expedition.VORRAT
        for p in w.people:
            p.pos=v.pos
        v.schiff=fernreise.build(w,w.people[0],v.site)
        self.assertIsNotNone(v.schiff)
        return v.schiff

    def test_neue_beratung_auch_ohne_drei_fertige_haeuser(self):
        w,v=self.w,self.v
        expedition.say(w,w.people[0],"Wir warten noch.")
        v.next=0
        w.advance(150)
        self.assertEqual(v.phase,"Vorbereitung")
        self.assertGreaterEqual(sum(v.stimmen.values()),2)

    def test_volle_herzen_bevorzugt_aber_nicht_erzwungen(self):
        w,v=self.w,self.v
        p,q,r=w.people
        b=self.schiff()
        p.needs.hurt()
        self.assertEqual(set(expedition._crew(w,v)[0]),{q,r})
        w.people.pop()
        q.needs.hurt()
        horse=Animal("Pferd",p.pos,0)
        horse.rider,p.horse=p,horse
        horse.saddled=True
        w.animals.append(horse)
        w.advance(150,stop_at_ship=True)
        self.assertEqual(v.phase,"Auf See")
        self.assertEqual(set(b.occupants),{p,q})
        self.assertIsNone(horse.rider)
        self.assertIsNone(p.horse)
        self.assertEqual([x.needs.hearts for x in w.people],[1,1])
        self.assertEqual(b.voyage.food,expedition.VORRAT)
        self.assertIsNotNone(v.abfahrt)
        for home in (False,True):
            if home:
                self.assertTrue(w.command(p,"Überfahrt"))
            for _ in b.voyage.route[1:]:
                captain=b.driver
                w.move(captain,math.dist(captain.pos,captain.goal)/fernreise.SPEED+.01)
            expedition.tick(w)
        from werftui import _status
        self.assertEqual(_status(w)[0],"Zurück aus Fjordland")
        self.assertIn("Abfahrt",_status(w)[1])
        self.assertIn("Rückkehr",_status(w)[1])

    def test_vor_abfahrt_bedarf_wetter_und_kinder_beachten(self):
        w,v=self.w,self.v
        self.schiff()
        p,q,r=w.people
        r.born=w.time
        expedition.tick(w)
        self.assertIn("Kinder",v.hinweis)
        r.born=-w.adult_age
        p.needs.water=q.needs.water=0
        expedition.tick(w)
        self.assertIn("getrunken",v.hinweis)
        p.needs.water=q.needs.water=1
        w.weather="Gewitter"
        expedition.tick(w)
        self.assertIn("Gewitter",v.hinweis)
        self.assertFalse(v.crew)
        self.assertEqual(v.proviant,expedition.VORRAT)

    def test_werft_holt_herrenlose_schere_und_eisen_zu_fuss(self):
        w=self.w
        p=w.people[0]
        w.nodes.clear()
        p.pos=(-200,90)
        for item in ("Schere","Eisen"):
            stack=inventar16._put(w,p,item,1,(p.pos[0]+74,p.pos[1]))
            self.assertTrue(expedition._shears(w,p,SimpleNamespace(bag=inventar16.inventory(w,p))))
            self.assertIs(p.target,stack)
            self.assertEqual(p.task,"Aufheben")
            self.assertEqual(p.bag[item],0)
            for _ in range(50):
                w.move(p,1)
                if p.task!="Aufheben":
                    break
            self.assertEqual(p.bag[item],1)
            self.assertNotIn(stack,w.ground)
            p.bag.clear()

    def test_notration_nur_fuer_fehlende_mahlzeiten(self):
        w,v=self.w,self.v
        v.phase="Vorbereitung"
        v.proviant=expedition.VORRAT
        w.chest.food=1
        p,q,r=w.people
        p.needs.eaten=0
        q.needs.eaten=1
        expedition.tick(w)
        self.assertEqual((v.proviant,w.chest.food),(expedition.VORRAT-4,5))
        expedition.tick(w)
        self.assertEqual((v.proviant,w.chest.food),(expedition.VORRAT-4,5))
        w.chest.food+=30
        expedition.tick(w)
        self.assertEqual((v.proviant,w.chest.food),(expedition.VORRAT,31))

    def test_kein_ausflug_ins_meer_fuer_lose_schere(self):
        w=self.w
        p=w.people[0]
        p.pos=(-850,0)
        inventar16._put(w,p,"Schere",1,(-1231,0))
        p.bag["Eisen"]=1
        self.assertTrue(expedition._shears(w,p,SimpleNamespace(bag=inventar16.inventory(w,p))))
        self.assertEqual(p.task,"Schere")

    def test_schere_auf_fremder_insel_blockiert_schmiede_nicht(self):
        w=self.w
        p,q,r=w.people
        q.forest=True
        q.bag["Schere"]=1
        p.bag["Eisen"]=1
        self.assertTrue(expedition._shears(w,p,SimpleNamespace(bag=inventar16.inventory(w,p))))
        self.assertEqual(p.task,"Schere")
        self.assertEqual(q.bag["Schere"],1)

    def test_nach_erschopfung_des_eingangs_weiter_erkunden(self):
        w=self.w
        w.time=6*DAY+130
        p=w.people[0]
        p.bag.update(Spitzhacke=1,Holz=1)
        for n in w.exposed(0):
            if n.kind=="Eisen":
                n.depleted=True
        self.assertTrue(expedition._shears(w,p,SimpleNamespace(bag=inventar16.inventory(w,p))))
        self.assertEqual(p.task,"Expedition")
        self.assertEqual(p.bag["Eisen"],0)
        self.assertEqual(p.bag["Schere"],0)
