"""Ein Rumpf, zwei Personen. Nur der Fahrer bestimmt den Kurs."""
import math
import unittest

from boote import COVE, EAST, WEST_DOCK
from natur import global_pos
from regeln import DAY
from schiffbruch import DRIFT_TIME, SAIL_SPEED
from simulation import World
from test_boote import moor
from test_schiffbruch import shipwreck


class MitfahrenTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p,self.q,self.r=self.w.people
        for person in self.w.people:
            person.manual=True
            person.needs.eat(3)
            person.needs.drink("Bach")

    def besteigen(self,site=EAST):
        w,p,q=self.w,self.p,self.q
        p.pos=q.pos=self.r.pos=site[0]
        boat=moor(w,p,site)
        self.assertTrue(w.command(p,"Einsteigen",boat))
        w.advance(20)
        self.assertIs(boat.driver,p)
        self.assertTrue(w.command(q,"Einsteigen",boat))
        w.advance(20)
        self.beide_an_bord(boat)
        return boat

    def beide_an_bord(self,boat):
        self.assertIs(boat.driver,self.p)
        self.assertIs(boat.passenger,self.q)
        for person in (self.p,self.q):
            self.assertIs(person.boat,boat)
            self.assertEqual((person.pos,person.forest),(boat.pos,boat.forest))
            self.assertFalse(person.swimming)

    def test_zwei_plaetze_und_einzelner_ausstieg_am_ufer(self):
        w,p,q,r=self.w,self.p,self.q,self.r
        boat=self.besteigen()
        self.assertFalse(w.command(r,"Einsteigen",boat))
        self.assertFalse(w.command(q,"Einsteigen",boat))
        self.assertTrue(w.command(q,"Aussteigen"))
        w.advance(20)
        self.assertFalse(q.aboard or q.swimming)
        self.assertIsNone(boat.passenger)
        self.assertIs(boat.driver,p)
        self.assertEqual(boat.pos,EAST[1])
        self.assertTrue(w.command(r,"Einsteigen",boat))
        w.advance(20)
        self.assertIs(boat.passenger,r)

    def test_gleiches_reiseziel_wartet_auf_den_zweiten_am_steg(self):
        w,p,q,r=self.w,self.p,self.q,self.r
        p.pos=r.pos=EAST[0]
        q.pos=(920,0)
        boat=moor(w,p,EAST)
        self.assertTrue(w.command(p,"Waldinsel"))
        self.assertTrue(w.command(q,"Waldinsel"))
        self.assertFalse(w.command(r,"Einsteigen",boat))
        w.advance(20)
        self.assertIs(boat.driver,p)
        self.assertFalse(q.aboard)
        self.assertEqual(boat.pos,EAST[1])
        w.advance(50)
        self.beide_an_bord(boat)
        self.assertNotEqual(boat.pos,EAST[1])
        self.assertFalse(r.aboard)
        w.advance(220)
        self.assertTrue(p.forest and q.forest)
        self.assertFalse(p.aboard or q.aboard)

    def test_rueckfahrt_wartet_auch_zwischen_zwei_arbeiten(self):
        w,p,q=self.w,self.p,self.q
        for person in (p,q):
            person.forest=True
            person.manual=False
            person.pos=WEST_DOCK[0]
            person.bag["Holz"]=person.trip_wood+1
        boat=moor(w,p,WEST_DOCK)
        boat.visitors=(p,q)
        q.go("Überlegt")
        w.forest_decision(p)
        self.assertEqual(p.task,"Heimweg bereit")
        self.assertFalse(w.boarding(boat))
        w.forest_decision(q)
        self.assertEqual(set(w.boarding(boat)),{p,q})
        w.advance(35)
        self.assertEqual(set(boat.occupants),{p,q})
        w.advance(205)
        self.assertFalse(p.forest or q.forest or p.aboard or q.aboard)

    def test_ausfall_am_steg_blockiert_die_fahrt_nicht(self):
        w,p,q=self.w,self.p,self.q
        p.pos=EAST[0]
        q.pos=(920,0)
        boat=moor(w,p,EAST)
        self.assertTrue(w.command(p,"Waldinsel"))
        self.assertTrue(w.command(q,"Waldinsel"))
        w.advance(20)
        self.assertIs(boat.driver,p)
        w.death(q,"Test")
        w.advance(250)
        self.assertTrue(p.forest)
        self.assertFalse(p.aboard or q.aboard)
        self.assertIsNone(boat.passenger)

    def test_nur_einer_steuert_auch_nach_auto_und_tageswechsel(self):
        w,p,q=self.w,self.p,self.q
        boat=self.besteigen()
        w.time=DAY-15
        q.needs.eaten=0
        target=(1130,0)
        self.assertTrue(w.command(p,"Ziel",target))
        self.assertTrue(w.command(q,"Auto"))
        self.assertFalse(q.manual)
        w.advance(20)
        self.beide_an_bord(boat)
        self.assertEqual(q.needs.hearts,1)
        self.assertEqual(p.needs.hearts,2)
        self.assertEqual(boat.pos,(EAST[1][0]+20*SAIL_SPEED,0))
        for action,point in (("Ziel",(1140,-10)),("Waldinsel",None),("Holz",None),("Aussteigen",None)):
            self.assertFalse(w.command(q,action,point),action)
        self.assertEqual(p.goal,target)
        w.advance(40)
        self.beide_an_bord(boat)
        self.assertEqual(boat.pos,target)

    def test_ueberfahrt_beide_richtungen_auch_wenn_der_mitfahrer_zuerst_dran_ist(self):
        w,p,q=self.w,self.p,self.q
        boat=self.besteigen()
        for task,forest in (("Waldinsel",True),("Heimfahrt",False)):
            if not forest:
                w.people.reverse()
                for person in (p,q):
                    self.assertTrue(w.command(person,"Einsteigen",boat))
                    w.advance(20)
                self.beide_an_bord(boat)
            self.assertTrue(w.command(p,task))
            for _ in range(250):
                before=global_pos(boat.pos,boat.forest)
                w.advance(1)
                after=global_pos(boat.pos,boat.forest)
                self.assertLessEqual(math.dist(before,after),SAIL_SPEED+1e-8)
                if not p.aboard:
                    break
                self.beide_an_bord(boat)
            self.assertIsNone(boat.driver)
            self.assertIsNone(boat.passenger)
            w.advance(20)
            self.assertEqual(boat.forest,forest)
            for person in (p,q):
                self.assertFalse(person.aboard or person.swimming)
                self.assertEqual(person.forest,forest)
                self.assertTrue(person.mind.knows("Waldinsel"))

    def test_tod_des_fahrers_uebergibt_das_steuer_auf_see(self):
        w,p,q=self.w,self.p,self.q
        boat=self.besteigen()
        self.assertTrue(w.command(p,"Ziel",(1130,0)))
        w.advance(20)
        here=boat.pos
        w.death(p,"Test")
        self.assertIsNone(p.boat)
        self.assertIs(boat.driver,q)
        self.assertIsNone(boat.passenger)
        self.assertIs(q.boat,boat)
        self.assertEqual(boat.pos,here)
        self.assertTrue(w.command(q,"Ziel",EAST[1]))
        w.advance(30)
        self.assertEqual(boat.pos,EAST[1])
        self.assertEqual(w.bodies[0].pos,here)
        self.assertNotIn("Boot",w.bodies[0].bag)

    def test_tod_des_mitfahrers_unterbricht_den_kurs_nicht(self):
        w,p,q=self.w,self.p,self.q
        boat=self.besteigen()
        self.assertTrue(w.command(p,"Ziel",(1130,0)))
        w.time=DAY-20
        q.needs.eaten=q.needs.water=0
        w.advance(20)
        self.assertFalse(q.needs.alive)
        self.assertIsNone(q.boat)
        self.assertIsNone(boat.passenger)
        self.assertIs(boat.driver,p)
        self.assertIs(p.boat,boat)
        here=w.bodies[0].pos
        self.assertEqual(here,boat.pos)
        w.advance(30)
        self.assertEqual(boat.pos,(1130,0))
        self.assertEqual(w.bodies[0].pos,here)

    def test_wrackfahrt_mit_zwei_personen_birgt_die_ladung_einmal(self):
        w,p,q=self.w,self.p,self.q
        shipwreck(w)
        w.advance(DRIFT_TIME)
        w.change_weather("Sonnig")
        w.people[-1].manual=True
        loot=w.wreck.cargo.copy()
        boat=self.besteigen(COVE)
        self.assertTrue(w.command(p,"Wrack"))
        w.advance(600)
        self.assertEqual(p.bag+q.bag,loot)
        self.assertEqual(w.wreck.recovered_by,p.name)
        self.assertEqual(boat.pos,COVE[1])
        self.assertIsNone(boat.driver)
        self.assertIsNone(boat.passenger)
        self.assertFalse(p.aboard or q.aboard)
        self.assertFalse(p.swimming or q.swimming)


if __name__=="__main__":
    unittest.main()
