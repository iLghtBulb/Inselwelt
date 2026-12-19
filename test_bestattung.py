"""Persönliches Wissen, Weitererzählen und Bestattungen."""
import unittest
from test_boote import moor, pilot

import hoehle
import waldinsel
from fundstuecke import REPORT_DELAY
from insel import water
from simulation import World


class BestattungTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.a,self.b,self.c=self.w.people
        for p in self.w.people:
            p.manual=True
            p.needs.eat(3)
            p.needs.drink("Bach")

    def test_erst_entdecken_dann_erzaehlen(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        w.chest.food=18
        vorher=list(w.messages)
        w.death(a,"Test")
        w.advance(90)
        body,=w.bodies
        self.assertFalse(b.mind.deaths or c.mind.deaths)
        self.assertEqual(list(w.messages),vorher)
        b.pos=a.pos
        w.advance(1)
        self.assertTrue(b.mind.knows_death(a.name))
        self.assertNotIn(body,c.mind.deaths)
        self.assertEqual(w.stock_days(b),3)
        self.assertEqual(w.stock_days(c),2)
        w.advance(REPORT_DELAY-1)
        self.assertEqual(list(w.messages),vorher)
        w.advance(1)
        self.assertEqual(w.messages[0][1],b.name)
        self.assertIn(a.name,w.messages[0][3])
        self.assertEqual(c.mind.deaths[body][0],b.name)
        self.assertEqual(w.stock_days(c),3)
        c.pos=a.pos
        w.advance(60)
        self.assertEqual(len(w.messages),len(vorher)+1)

    def test_weder_entfernte_wache_noch_fremde_ebene(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        w.guard_death(w.guards[0])
        b.pos=w.guards[0].pos
        a.cave=True
        a.pos=hoehle.ENTRY
        c.cave=True
        c.depth=1
        c.pos=a.pos
        w.death(a,"Test")
        w.advance(20)
        self.assertFalse(b.mind.deaths or c.mind.deaths)
        c.depth=0
        w.advance(1)
        self.assertEqual(len(c.mind.deaths),1)
        self.assertTrue(c.mind.knows_death(a.name))
        self.assertFalse(b.mind.deaths)

    def test_im_dunkeln_wird_nichts_erkannt(self):
        w,a,b=self.w,self.a,self.b
        a.cave=b.cave=True
        a.pos=b.pos=(0,-160)
        self.assertFalse(w.mine.floors[0].lit(*b.pos))
        w.death(a,"Test")
        w.advance(30)
        self.assertFalse(b.mind.deaths)
        b.bag["Schaufel"]=1
        self.assertFalse(w.command(b,"Begraben",w.bodies[0]))

    def test_toter_finder_schreibt_nicht(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        b.pos=a.pos
        w.death(a,"Test")
        w.advance(2)
        w.death(b,"Test")
        n=len(w.messages)
        w.advance(30)
        self.assertEqual(len(w.messages),n)
        self.assertFalse(c.mind.deaths)
        c.pos=a.pos
        w.advance(REPORT_DELAY+2)
        self.assertEqual(len(c.mind.deaths),2)
        self.assertEqual(len(w.messages),n+2)
        self.assertEqual({line[1] for line in list(w.messages)[:2]},{c.name})

    def test_ausfall_am_anderen_ende_der_insel_ist_unbekannt(self):
        w,a,b=self.w,self.a,self.b
        a.manual=b.manual=False
        c=w.council
        c.stage="Vorbereitung"
        c.crew=(a,b)
        c.deadline=w.time+700
        w.death(a,"Test")
        w.advance(2)
        self.assertEqual(c.stage,"Vorbereitung")
        self.assertFalse(b.mind.deaths)
        b.pos=a.pos
        w.advance(1)
        self.assertTrue(b.mind.knows_death(a.name))
        self.assertEqual(c.stage,"abwarten")

    def test_keine_schaufel_abbruch_und_zweite_person(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        b.pos=c.pos=a.pos
        a.bag["Holz"]=4
        w.death(a,"Test")
        body=w.bodies[0]
        self.assertFalse(w.command(b,"Begraben",body))
        b.bag["Schaufel"]=1
        c.bag["Eisenschaufel"]=1
        self.assertTrue(w.command(b,"Begraben",body))
        self.assertFalse(w.command(c,"Begraben",body))
        w.advance(1)
        self.assertEqual(b.work,30)
        w.advance(5)
        w.command(b,"Ziel",b.pos)
        self.assertFalse(w.graves or b.wear)
        self.assertTrue(w.command(c,"Begraben",body))
        w.advance(1)
        self.assertEqual(c.work,15)
        w.advance(15)
        self.assertEqual(w.graves,[body])
        self.assertEqual(body.buried_by,c.name)
        self.assertNotIn(body,w.bodies)
        self.assertEqual(c.bag["Holz"],4)
        self.assertFalse(w.unclaimed)
        self.assertEqual(c.wear["Eisenschaufel"],1)
        self.assertFalse(w.command(b,"Begraben",body))

    def test_automatisch_schaufel_bauen_und_bestatten(self):
        w,a,b=self.w,self.a,self.b
        a.bag.update(Stein=1,Holz=1)
        b.pos=a.pos
        b.manual=False
        w.death(a,"Test")
        w.advance(12)
        self.assertEqual(b.task,"Schaufel")
        w.advance(44)
        self.assertFalse(w.bodies)
        self.assertEqual(w.graves[0].buried_by,b.name)
        self.assertEqual(b.wear["Schaufel"],1)

    def test_fund_auf_see_wird_an_land_gebracht(self):
        w,a,b=self.w,self.a,self.b
        a.pos=(1060,0)
        b.pos=(985,0)
        moor(w,b)
        b.bag["Schaufel"]=1
        w.death(a,"Test")
        body=w.bodies[0]
        self.assertTrue(w.command(b,"Begraben",body))
        self.assertFalse(b.mind.deaths)
        w.advance(37)
        self.assertEqual(b.task,"Ans Ufer")
        self.assertEqual(b.pos,body.pos)
        w.advance(75)
        self.assertIn(body,w.graves)
        self.assertFalse(water(*body.pos))
        self.assertFalse(b.aboard)
        self.assertEqual(b.mind.deaths[body][2],"im Meer")

    def test_waldinsel_und_mine_mit_verschleiss(self):
        w,a,b,c=self.w,self.a,self.b,self.c
        a.cave=b.cave=True
        a.pos=b.pos=hoehle.ENTRY
        w.death(a,"Test")
        b.bag["Schaufel"]=1
        b.wear["Schaufel"]=17
        self.assertTrue(w.command(b,"Begraben",w.bodies[0]))
        w.advance(31)
        self.assertTrue(w.graves[0].cave)
        self.assertFalse(b.bag["Schaufel"])
        c.forest=True
        g=w.guards[1]
        c.pos=g.pos
        c.bag["Schaufel"]=1
        w.guard_death(g)
        self.assertTrue(w.command(c,"Begraben",w.bodies[0]))
        w.advance(31)
        self.assertTrue(w.graves[1].forest)
        self.assertTrue(waldinsel.land(*w.graves[1].pos))
        self.assertEqual(c.bag["Steinschwert"],1)


if __name__=="__main__":
    unittest.main()
