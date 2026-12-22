"""Bewegung, Holzvorräte und Kampf der vier Wachen am Vulkan."""
import math
import unittest

import waldinsel
from regeln import DAY, GUARD_SPEED
from simulation import World


class BarbarenTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        for p in self.w.people:
            p.manual=True

    def test_patrouille_und_ernte_vor_ort(self):
        w=self.w
        unterwegs=set()
        for _ in range(1200):
            vorher=[g.pos for g in w.guards]
            w.advance(1)
            for g,start in zip(w.guards,vorher):
                self.assertLessEqual(math.dist(start,g.pos),GUARD_SPEED+1e-8)
                self.assertTrue(waldinsel.land(*g.pos))
                if g.job=="Patrouille" and g.pos!=start:
                    unterwegs.add(g)
                if g.job=="Fällt Baum":
                    self.assertEqual(g.pos,g.tree.pos)
                    self.assertFalse(g.tree.depleted)
        self.assertEqual(unterwegs,set(w.guards))
        self.assertEqual(sum(n.depleted for n in w.forest_nodes),4)
        self.assertFalse(any(n.depleted for n in w.nodes))
        for g in w.guards:
            self.assertEqual(g.bag["Samen"],1)
            self.assertIn(g.bag["Holz"],range(4,8))

    def test_keine_entwicklung_und_begrenzte_vorraete(self):
        w=self.w
        start=w.random.getstate()
        for _ in range(8*DAY):
            w.time+=1
            w.guard_tick(1)
        self.assertEqual(start,w.random.getstate())
        self.assertEqual(sum(n.depleted for n in w.forest_nodes),8)
        self.assertEqual([g.home for g in w.guards],waldinsel.TENTS)
        self.assertFalse(w.houses or w.forge)
        for g in w.guards:
            self.assertEqual(set(g.bag),{"Holz","Samen"})
            self.assertEqual(g.bag["Samen"],2)
            self.assertIn(g.bag["Holz"],range(8,15))
            self.assertIn(g.weapon,("Axt","Schwert"))

    def test_kein_holz_aus_bereits_gefaelltem_baum(self):
        w=self.w
        g=w.guards[0]
        for _ in range(1000):
            w.advance(1)
            if g.job=="Fällt Baum":
                break
        self.assertEqual(g.job,"Fällt Baum")
        g.tree.depleted=True
        w.advance(6)
        self.assertFalse(g.bag)
        self.assertEqual(g.job,"Zum Zelt")

    def test_angriff_folgt_dem_barbaren_bis_zum_nahkampf(self):
        w=self.w
        p=w.people[0]
        p.pos=waldinsel.DOCK
        p.forest=True
        p.bag["Eisenschwert"]=1
        self.assertTrue(w.command(p,"Angreifen"))
        g=p.target
        start=g.pos
        w.advance(3)
        self.assertNotEqual(g.pos,start)
        self.assertEqual(g.pos,p.goal)
        for _ in range(250):
            w.advance(1)
            if g.hp<=0:
                break
        self.assertEqual(g.hp,0)
        self.assertLessEqual(math.dist(g.pos,p.pos),4)
        ort=g.pos
        w.advance(200)
        self.assertEqual(ort,g.pos)
        self.assertTrue(p.manual)

    def test_beide_angreifer_finden_nur_einmal_den_echten_vorrat(self):
        w=self.w
        w.advance(1200)
        g=w.guards[1]
        beute=g.bag.copy()
        self.assertIn(beute["Holz"],range(4,8))
        beute["Steinschwert"]+=1
        for p in w.people[:2]:
            p.forest=True
            p.pos=g.pos
            p.bag["Eisenschwert"]=1
            self.assertTrue(w.command(p,"Angreifen"))
        w.advance(5)
        body,=w.bodies
        self.assertEqual(body.pos,g.pos)
        self.assertEqual(body.bag,beute)
        self.assertFalse(g.bag)
        self.assertFalse(any("besiegt" in line for _,line in w.events))


if __name__=="__main__":
    unittest.main()
