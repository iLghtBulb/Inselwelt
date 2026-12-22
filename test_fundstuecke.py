"""Leichen, stille Todesfälle und die Übergabe von Ausrüstung."""
import unittest
from test_boote import moor, pilot
from collections import Counter

import hoehle
import waldinsel
from ausruestung import left, use
from natur import Fire, global_pos
from regeln import DAY
from simulation import World


class FundeTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.a,self.b,self.c=self.w.people
        for p in self.w.people:
            p.manual=True

    def chats(self):
        return list(self.w.messages),list(self.w.council_messages),list(self.w.events)

    def test_leiche_ohne_meldung_mit_genau_einer_ausruestung(self):
        w,p,q=self.w,self.a,self.b
        p.bag.update(Holz=4,Eisenschwert=1,Gold=2)
        p.wear["Eisenschwert"]=13
        p.cargo="Schaf"
        held=+p.bag
        vorher=self.chats()
        w.death(p,"Test")
        w.death(p,"Test")
        self.assertEqual(self.chats(),vorher)
        body,=w.bodies
        self.assertEqual(body.pos,p.pos)
        self.assertFalse(p.cargo or p.wear or p.bag)
        self.assertEqual(body.bag,held)
        self.assertEqual(body.cargo,"Schaf")
        q.pos=p.pos[0]+12,p.pos[1]
        self.assertTrue(w.command(q,"Durchsuchen",body))
        w.advance(1)
        self.assertEqual(q.pos,body.pos)
        self.assertFalse(q.bag)
        self.assertEqual(q.work,4)
        w.advance(4)
        self.assertEqual(q.bag,held)
        self.assertEqual(q.cargo,"Schaf")
        self.assertEqual(left(q,"Eisenschwert"),41)
        self.assertFalse(body.stocked)
        self.assertIn(body,w.bodies)
        self.assertFalse(w.command(q,"Durchsuchen",body))
        self.assertEqual(q.bag,held)

    def test_verschleiss_bei_mehrmaliger_uebergabe(self):
        w,p,q,r=self.w,self.a,self.b,self.c
        # Der Rucksack für die Ersatzgeräte wird mit den Werkzeugen weitergegeben.
        q.bag["Rucksack"]=1
        for who,wear in ((p,2),(q,5),(r,3)):
            who.pos=p.pos
            who.bag["Spitzhacke"]=1
            who.wear["Spitzhacke"]=wear
        w.death(p,"Test")
        w.take_items(q,w.bodies[0])
        self.assertEqual(left(q,"Spitzhacke"),1)
        w.death(q,"Test")
        w.take_items(r,w.bodies[1])
        self.assertEqual(r.bag["Rucksack"],1)
        self.assertEqual(r.bag["Spitzhacke"],3)
        self.assertEqual(left(r,"Spitzhacke"),3)
        for _ in range(7):
            use(r,"Spitzhacke")
        self.assertEqual(left(r,"Spitzhacke"),1)
        self.assertTrue(use(r,"Spitzhacke"))
        self.assertFalse(r.bag["Spitzhacke"])

    def test_zwei_interessenten_nur_ein_fund(self):
        p,q,r=self.w.people
        p.bag["Eisen"]=8
        self.w.death(p,"Test")
        for who in (q,r):
            who.pos=p.pos
            self.assertTrue(self.w.command(who,"Durchsuchen",self.w.bodies[0]))
        self.w.advance(8)
        self.assertCountEqual([q.bag["Eisen"],r.bag["Eisen"]],[0,8])

    def test_keine_zweite_jagdbeute_und_nichts_aus_der_ferne(self):
        w,p,q,r=self.w,self.a,self.b,self.c
        p.cargo="Ente"
        q.cargo="Kuh"
        p.bag["Kohle"]=2
        w.death(p,"Test")
        body=w.bodies[0]
        w.take_items(q,body)
        self.assertFalse(q.bag)
        q.pos=p.pos
        w.take_items(q,body)
        self.assertEqual(q.bag,Counter(Kohle=2))
        self.assertEqual(q.cargo,"Kuh")
        self.assertEqual(body.cargo,"Ente")
        self.assertFalse(w.command(q,"Durchsuchen",body))
        r.pos=p.pos
        w.take_items(r,body)
        self.assertEqual(r.cargo,"Ente")
        self.assertFalse(body.stocked)

    def test_auto_nur_bei_begegnung(self):
        w,p,q=self.w,self.a,self.b
        p.bag["Stein"]=8
        w.death(p,"Test")
        q.manual=False
        q.needs.drink("Bach")
        q.needs.eat(3)
        self.assertFalse(w.search_nearby(q))
        q.pos=(p.pos[0]+20,p.pos[1])
        vorher=self.chats()
        w.advance(1)
        self.assertIs(q.target,w.bodies[0])
        self.assertFalse(q.bag)
        w.advance(13)
        self.assertEqual(q.bag["Stein"],8)
        self.assertEqual(self.chats(),vorher)

    def test_nur_auf_passender_ebene_bei_licht(self):
        w,p,q=self.w,self.a,self.b
        p.cave=True
        p.pos=hoehle.ENTRY
        p.bag["Gold"]=1
        w.death(p,"Test")
        body=w.bodies[0]
        q.pos=body.pos
        self.assertFalse(w.command(q,"Durchsuchen",body))
        q.cave=True
        q.depth=1
        self.assertFalse(w.command(q,"Durchsuchen",body))
        q.depth=0
        body.pos=(0,-160)
        self.assertFalse(w.command(q,"Durchsuchen",body))
        body.pos=hoehle.ENTRY
        self.assertTrue(w.command(q,"Durchsuchen",body))
        w.advance(6)
        self.assertEqual(q.bag["Gold"],1)

    def test_waffe_holz_und_samen_der_wache(self):
        w,p=self.w,self.a
        g=w.guards[1]
        g.bag.update(Holz=7,Samen=1)
        vorher=self.chats()
        w.guard_death(g)
        w.guard_death(g)
        self.assertEqual(self.chats(),vorher)
        body,=w.bodies
        p.pos=body.pos
        self.assertFalse(w.command(p,"Durchsuchen",body))
        p.forest=True
        self.assertTrue(w.command(p,"Durchsuchen",body))
        w.advance(6)
        self.assertEqual(p.bag,Counter(Holz=7,Samen=1,Steinschwert=1))
        self.assertFalse(body.stocked)

    def test_kein_todeshinweis_bei_geysir_oder_feuer(self):
        w,p,q=self.w,self.a,self.b
        p.forest=True
        p.pos=waldinsel.GEYSER
        p.needs.hearts=q.needs.hearts=1
        w.fires.append(Fire(q.pos,False,w.time+20))
        vorher=self.chats()
        w.advance(1)
        self.assertEqual(self.chats(),vorher)
        self.assertEqual(len(w.bodies),2)
        self.assertFalse(p.needs.alive or q.needs.alive)

    def test_inselrat_meldet_keinen_todesfall(self):
        w,p,q=self.w,self.a,self.b
        for who in (p,q):
            who.manual=False
            who.forest=True
            who.pos=waldinsel.DOCK
            moor(w,who)
            who.bag["Holz"]=3
        c=w.council
        c.crew=(p,q)
        c.stage="Angriff"
        c.deadline=w.time+850
        c.opponent=w.guards[0]
        vorher=self.chats()
        w.death(p,"Barbar")
        w.council_tick()
        self.assertEqual(c.stage,"Heimweg")
        self.assertEqual(self.chats(),vorher)
        w.council_tick()
        self.assertEqual(q.task,"Durchsuchen")
        w.advance(5)
        self.assertEqual(q.bag["Holz"],6)
        self.assertNotIn("Boot",q.bag)
        self.assertEqual(len(w.boats),2)
        self.assertEqual(self.chats(),vorher)
        w.advance(6)
        self.assertIn(q.task,("Auf See","Einsteigen"))

    def test_auf_see_bleibt_der_fund_an_der_richtigen_position(self):
        p,q=self.a,self.b
        p.bag.update(Holz=6)
        p.forest=True
        p.pos=(-604,26)
        pilot(self.w,p)
        q.pos=(1220,26)
        pilot(self.w,q)
        q.needs.drink("Bach")
        q.needs.eat(3)
        p.needs.water=1
        p.needs.hearts=1
        self.w.time=DAY-1
        self.w.advance(1)
        body=self.w.bodies[0]
        self.assertEqual(body.pos,global_pos(p.pos,True))
        self.assertFalse(body.forest)
        self.assertTrue(self.w.command(q,"Durchsuchen",body))
        self.w.advance(12)
        self.assertEqual(q.bag["Holz"],6)


if __name__=="__main__":
    unittest.main()
