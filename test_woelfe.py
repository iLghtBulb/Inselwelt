"""Nächtliche Jagd, Waffen und räumlicher Schutz der Herde."""
import math
import unittest

from ausruestung import DURABILITY
from insel import terrain
from regeln import DAY, NIGHT
from simulation import World, Animal
from werkstatt import Fence
from woelfe import BITE_DELAY, DENS, RETURN_AFTER, blocked


class WolfsTests(unittest.TestCase):
    def setUp(self):
        self.w = World(338)
        self.p = self.w.people[0]
        self.w.time = DAY-NIGHT-1
        self.w.animals = []
        for p in self.w.people:
            p.manual = True

    def add(self,pos,species="Schaf"):
        animal = Animal(species,pos,0)
        self.w.animals.append(animal)
        return animal

    def test_jagd_zu_fuss_und_nur_ein_schaf_pro_rudel(self):
        w = self.w
        sheep = [self.add((x+30,y)) for x,y in DENS]
        cow = self.add(DENS[0],"Kuh")
        previous = DENS
        for _ in range(13):
            w.advance(1)
            for wolf,pos in zip(w.wolves,previous):
                self.assertLessEqual(math.dist(pos,wolf.pos),2.500001)
                self.assertEqual(terrain(*wolf.pos),"Wald")
            previous = [wolf.pos for wolf in w.wolves]
        self.assertIn(w.wolves[0].prey,sheep)
        self.assertEqual(w.count("Schaf"),3)
        w.advance(BITE_DELAY+60)
        self.assertEqual(w.count("Schaf"),2)
        self.assertTrue(cow.alive)
        self.assertTrue(all(not wolf.prey for wolf in w.wolves))
        self.assertTrue(all(a.alive == (a.hp>0) for a in sheep))

    def test_gehege_schuetzt_mit_und_ohne_zuweisung(self):
        w = self.w
        a = self.add((404,-595))
        b = self.add((640,-462))
        a.pen = Fence(a.home,4)
        w.fences.append(Fence(b.home,8))
        w.advance(80)
        self.assertTrue(a.alive and b.alive)
        self.assertTrue(all(not wolf.prey for wolf in w.wolves))
        self.assertTrue(blocked((638,-462),(642,-462),w.fences))
        self.assertFalse(blocked((638,-464),(642,-464),w.fences))

    def test_kurz_vor_dem_biss_ins_gehege(self):
        w = self.w
        a = self.add((399,-595))
        w.advance(2)
        self.assertIs(w.wolves[0].prey,a)
        w.fences.append(Fence(a.home,8))
        w.advance(BITE_DELAY+5)
        self.assertTrue(a.alive)
        self.assertIsNone(w.wolves[0].prey)

    def test_waechter_beschuetzt_schaf_und_schlaegt_zurueck(self):
        w,p = self.w,self.p
        a = self.add((433,-595))
        p.manual = False
        p.pos = (451,-595)
        p.bag["Speer"] = 1
        w.advance(1)
        wolf = w.wolves[0]
        self.assertIs(p.target,wolf)
        self.assertEqual(p.job,"Schützt die Schafe")
        w.advance(20)
        self.assertTrue(a.alive and p.needs.alive)
        self.assertEqual((wolf.hp,p.wear["Speer"]),(0,4))
        self.assertNotIn(wolf,w.wolves)

    def test_manuell_nur_nachts_mit_waffe_und_lebendem_ziel(self):
        w,p = self.w,self.p
        p.pos = DENS[0]
        p.bag["Eisenschwert"] = 1
        self.assertFalse(w.command(p,"Wolf"))
        w.advance(1)
        wolf = w.wolves[0]
        p.bag.clear()
        self.assertFalse(w.command(p,"Wolf",wolf))
        p.bag["Eisenschwert"] = 1
        self.assertTrue(w.command(p,"Wolf"))
        self.assertIs(p.target,wolf)
        w.advance(1)
        self.assertEqual(wolf.hp,.5)
        w.advance(2)
        self.assertEqual(p.wear["Eisenschwert"],2)
        self.assertEqual(wolf.hp,0)
        self.assertFalse(w.command(p,"Wolf",wolf))
        self.assertIsNone(p.target)

    def test_bewaffnete_gegenwehr_bei_verschiedenen_zeitschritten(self):
        for dt in (1,1/30):
            w = World(338)
            w.time = DAY-NIGHT-1
            p = w.people[0]
            p.pos = DENS[0]
            p.bag.update({"Eisenpanzer":1,"Eisenaxt":1})
            w.advance(1)
            wolf = w.wolves[0]
            self.assertEqual(p.task,"Wolf")
            for _ in range(round(3/dt)):
                w.advance(dt)
            self.assertEqual((wolf.hp,p.needs.hearts),(0,2))
            self.assertEqual((p.wear["Eisenpanzer"],p.wear["Eisenaxt"]),(1,2))

    def test_beide_jaeger_stoppen_nach_dem_letzten_treffer(self):
        w = self.w
        w.advance(1)
        wolf = w.wolves[0]
        for i,hunter in enumerate(w.people[:2]):
            hunter.pos = (410+i,-595)
            hunter.bag["Bogen"] = 1
            self.assertTrue(w.command(hunter,"Wolf",wolf))
        w.advance(1)
        self.assertNotIn(wolf,w.wolves)
        for hunter in w.people[:2]:
            self.assertIsNone(hunter.target)
            self.assertEqual(hunter.wear["Bogen"],1)

    def test_verfolgung_endet_am_morgen_und_bei_waffenbruch(self):
        w,p = self.w,self.p
        p.pos = DENS[0]
        w.advance(1)
        p.bag["Axt"] = 1
        p.wear["Axt"] = DURABILITY["Axt"]-1
        self.assertTrue(w.command(p,"Wolf",w.wolves[0]))
        w.advance(1)
        self.assertFalse(p.weapon)
        self.assertIsNone(p.target)
        p.bag["Bogen"] = 1
        w.time = DAY-1
        self.assertTrue(w.command(p,"Wolf",w.wolves[1]))
        w.advance(1)
        self.assertIsNone(p.target)
        self.assertFalse(w.wolves)

    def test_keine_neuen_woelfe_direkt_nach_dem_letzten_treffer(self):
        w,p = self.w,self.p
        w.advance(1)
        p.bag.update({"Eisenpanzer":1,"Eisenschwert":1})
        for wolf in w.wolves[:]:
            p.pos = wolf.pos
            self.assertTrue(w.command(p,"Wolf",wolf))
            w.advance(4)
        w.advance(90)
        self.assertFalse(w.wolves)
        for day in range(1,RETURN_AFTER+1):
            w.time = (day+1)*DAY-NIGHT
            w.wolf_tick(1,True)
            self.assertEqual(len(w.wolves),3 if day==RETURN_AFTER else 0)


if __name__ == "__main__":
    unittest.main()
