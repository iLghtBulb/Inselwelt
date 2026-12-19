"""Entennachwuchs bleibt bei der Familie und hat einen eigenen Platz im See."""
import math
import unittest
from itertools import combinations

from insel import LAKES, terrain
from regeln import DAY
from simulation import World


class EntenTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        for p in self.w.people:
            p.manual=True

    def gruppe(self,see=0):
        return [a for a in self.w.animals if a.species=="Ente" and a.alive
                and math.dist(a.home,LAKES[see][:2])<110]

    def morgen(self):
        for p in self.w.people:
            p.needs.eat(3)
            p.needs.drink("Bach")
        self.w.advance(DAY-self.w.time%DAY)

    def test_zwei_kueken_schwimmen_getrennt_im_selben_see(self):
        for see in range(2):
            self.gruppe(see)[0].alive=False
        self.morgen()
        self.morgen()
        for see in range(2):
            gruppe=self.gruppe(see)
            eltern=[a for a in gruppe if not a.young]
            junge=[a for a in gruppe if a.young]
            self.assertEqual(len(eltern),2)
            self.assertEqual(len(junge),2)
            for kind in junge:
                self.assertCountEqual(kind.parents,eltern)
            for dt in range(0,DAY,30):
                orte=[a.position(self.w.time+dt) for a in gruppe]
                self.assertTrue(all(terrain(*ort)=="See" for ort in orte))
                for a,b in combinations(orte,2):
                    self.assertGreater(math.dist(a,b),27)
        self.morgen()
        self.morgen()
        self.assertEqual(self.w.count("Ente"),8)
        for see in range(2):
            self.assertTrue(all(not a.young and not a.parents for a in self.gruppe(see)))

    def test_kueken_folgt_dem_verbleibenden_elternteil(self):
        self.morgen()
        kind=next(a for a in self.gruppe() if a.young)
        erstes,zweites=kind.parents
        erstes.alive=False
        t=self.w.time
        self.assertLess(math.dist(kind.position(t),zweites.position(t)),math.dist(kind.home,zweites.home))
        zweites.alive=False
        self.assertEqual(terrain(*kind.position(t)),"See")
        self.morgen()
        self.assertEqual(len(self.gruppe()),2)  # Ein erwachsenes Tier und ein Küken.
        self.morgen()
        self.assertEqual(len(self.gruppe()),3)
        self.assertTrue(any(kind in a.parents for a in self.gruppe() if a.young))
