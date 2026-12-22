"""Nachtruhe, Bekleidung und Gefahren im Freien in kontrollierten Spielrunden."""
import unittest
from regeln import DAY, DAWN, NIGHT
from simulation import World
from jahreszeiten import MIN_SLEEP, COAT, EXPOSURE
from werkstatt import House
from insel import terrain


class JahreszeitenTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p=self.w.people[0]
        for q in self.w.people:
            q.manual=True
        self.satt()

    def satt(self):
        self.p.needs.eat(3)
        self.p.needs.drink("Bach")

    def test_schlafmangel_bremst_arbeit_nicht_schritte(self):
        w,p=self.w,self.p
        w.time=DAY-NIGHT
        w.advance(NIGHT)
        self.assertEqual(p.missed_nights,1)
        self.assertAlmostEqual(p.work_rate,.8)
        x,y=p.pos
        self.assertTrue(w.command(p,"Ziel",(x-100,y)))
        w.advance(1)
        self.assertEqual(p.pos,(x-20,y))
        p.bag["Wolle"]=2
        w.command(p,COAT)
        w.move(p,0)
        self.assertIn("150 s",p.status)
        w.advance(149)
        self.assertEqual(p.bag[COAT],0)
        w.advance(1)
        self.assertEqual(p.bag[COAT],1)
        self.satt()
        w.advance(2*DAY-w.time)
        self.assertEqual(p.missed_nights,2)
        self.assertAlmostEqual(p.work_rate,2/3)
        self.assertFalse(w.command(p,"Schlafen"))
        self.satt()
        w.time=3*DAY-MIN_SLEEP
        self.assertTrue(w.command(p,"Schlafen"))
        w.advance(MIN_SLEEP)
        self.assertEqual(p.work_rate,1)
        self.assertEqual(p.missed_nights,0)

    def test_schlaf_im_haus_und_unterbrechung(self):
        w,p=self.w,self.p
        w.time=DAY-NIGHT
        h=House(p.pos,p.name,0)
        w.houses.append(h)
        self.assertTrue(w.command(p,"Wohnen"))
        w.advance(MIN_SLEEP-1)
        self.assertIs(p.inside,h)
        self.assertTrue(w.command(p,"Ziel",(-80,80)))
        w.advance(DAY-w.time)
        self.assertEqual(p.missed_nights,1)
        self.satt()
        w.time=2*DAY-NIGHT
        self.assertTrue(w.command(p,"Wohnen"))
        w.advance(NIGHT)
        self.assertEqual(p.missed_nights,0)

    def test_schmieden_scheren_und_naehen(self):
        w,p=self.w,self.p
        p.bag["Eisen"]=1
        self.assertFalse(w.command(p,"Schere"))
        w.forge=p.pos
        self.assertTrue(w.command(p,"Schere"))
        w.move(p,0)
        w.advance(25)
        self.assertEqual((p.bag["Schere"],p.bag["Eisen"]),(1,0))
        shorn=[]
        for i in range(2):
            self.assertTrue(w.command(p,"Wolle"))
            a=p.target
            self.assertNotIn(a,shorn)
            shorn.append(a)
            p.pos=a.position(w.time)
            p.waypoints.clear()
            w.move(p,0)
            w.advance(10)
            self.assertTrue(a.alive)
            self.assertEqual(a.wool_at,w.time+2*DAY)
        self.assertEqual(p.wear["Schere"],2)
        self.assertTrue(w.command(p,COAT))
        w.move(p,0)
        w.advance(120)
        self.assertEqual((p.bag["Wolle"],p.bag[COAT]),(0,1))
        self.assertTrue(w.command(p,"Anziehen"))
        self.assertTrue(p.warm)
        self.assertTrue(w.command(p,"Ausziehen"))
        self.assertFalse(p.warm)

    def test_unpassende_kleidung_kann_toedlich_sein(self):
        for day,warm in ((280,False),(99,True)):
            with self.subTest(tag=day):
                w=World(338)
                p=w.people[0]
                for q in w.people:
                    q.manual=True
                p.bag[COAT]=1
                p.warm=warm
                w.time=day*DAY+DAWN
                w.advance(EXPOSURE-1)
                self.assertEqual(p.needs.hearts,2)
                w.advance(1)
                self.assertEqual(p.needs.hearts,1)
                w.advance(EXPOSURE)
                self.assertFalse(p.needs.alive)
                self.assertEqual(w.bodies[0].bag[COAT],1)
                self.assertFalse(any(q.mind.knows_death(p.name) for q in w.people))

    def test_warme_kleidung_und_schutzorte(self):
        w,p=self.w,self.p
        w.time=281*DAY+DAWN
        self.assertLess(w.temperature,0)
        p.bag[COAT]=1
        w.command(p,"Anziehen")
        w.advance(EXPOSURE*2)
        w.command(p,"Ausziehen")
        p.inside=House(p.pos,p.name,0)
        w.advance(EXPOSURE)
        p.inside=None
        w.igloos.append(p.pos)
        w.advance(EXPOSURE)
        self.assertEqual((p.needs.hearts,p.exposure),(2,0))

    def test_automatischer_kleiderwechsel_und_lager(self):
        w,p=self.w,self.p
        w.time=281*DAY+DAWN
        w.chest_pos=p.pos
        p.bag[COAT]=2
        self.assertTrue(w.command(p,"Kleider abgeben",auto=True))
        w.move(p,0)
        q=w.people[1]
        q.manual=False
        q.pos=p.pos
        p.wait=q.wait=90
        w.advance(1)
        self.assertTrue(p.warm and q.warm)
        self.assertEqual((p.bag[COAT],q.bag[COAT],w.coats),(1,1,0))
        w.time=(365+110)*DAY+DAWN
        w.advance(1)
        self.assertGreater(w.temperature,20)
        self.assertFalse(p.warm or q.warm)
        self.assertEqual((q.exposure,p.exposure),(0,0))

    def test_woelfe_nur_nachts_im_wald_panzer_schuetzt(self):
        w,p=self.w,self.p
        w.animals.clear()
        w.time=DAY-NIGHT-1
        w.advance(1)
        self.assertEqual(len(w.wolves),3)
        self.assertTrue(all(terrain(*wolf.pos)=="Wald" for wolf in w.wolves))
        p.pos=w.wolves[0].pos
        p.bag["Eisenpanzer"]=1
        w.advance(1)
        self.assertEqual((p.needs.hearts,p.wear["Eisenpanzer"]),(2,1))
        p.bag.clear()
        p.pos=w.wolves[1].pos
        w.advance(1)
        self.assertEqual(p.needs.hearts,1)
        p.inside=House(p.pos,p.name,0)
        w.advance(DAY-w.time)
        self.assertTrue(p.needs.alive)
        self.assertFalse(w.wolves)
