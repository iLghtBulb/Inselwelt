"""Lio kann mit belegter Hand Leder direkt vom Boden vernähen."""
from types import SimpleNamespace
import unittest

from ausruestung import held
from inventar16 import PACK, REACH, capacity, drop, inventory, slots
from inventargrafik import action
from simulation import World


class RucksackTests(unittest.TestCase):
    def setUp(self):
        self.w = World(338)
        self.lio = self.w.people[2]
        self.lio.bag["Spitzhacke"] = 1
        self.lio.wear["Spitzhacke"] = 2
        self.game = SimpleNamespace(world=self.w, chosen=self.lio)
        self.assertEqual((slots(self.lio), capacity(self.lio)), (1, 1))

    def frei_ablegen(self, n, entfernung):
        x, y = self.lio.pos
        mira = self.w.people[0]
        mira.pos = x + entfernung, y
        for _ in range(n):
            mira.bag["Leder"] += 1
            self.assertTrue(drop(self.w, mira, "Leder"))

    def pruefe_rucksack(self):
        p = self.lio
        self.assertEqual(held(p, PACK), 1)
        self.assertEqual((slots(p), capacity(p)), (1, 9))
        self.assertEqual((held(p, "Spitzhacke"), p.wear["Spitzhacke"]), (1, 2))
        self.assertEqual(inventory(self.w, p)["Leder"], 0)
        self.assertFalse(any(s.name == "Leder" for s in self.w.ground))

    def test_eigene_ablage_und_freies_leder_beim_manuellen_naehen(self):
        self.w.collect(self.lio, "Leder", 1)
        self.frei_ablegen(2, REACH)
        self.assertEqual(held(self.lio, "Leder"), 0)
        self.assertEqual(inventory(self.w, self.lio)["Leder"], 3)
        action(self.game, "Inventar Nähen")
        self.pruefe_rucksack()

    def test_auto_naeht_mit_drei_freien_stuecken_am_boden(self):
        self.frei_ablegen(3, 10)
        self.assertFalse(self.lio.bag["Leder"])
        self.w.decide(self.lio)
        self.pruefe_rucksack()

    def test_ein_stueck_reicht_nicht_fremdes_und_fernes_leder_bleiben_liegen(self):
        finn = self.w.people[1]
        finn.pos = self.lio.pos
        finn.bag["Axt"] = 1
        self.w.collect(finn, "Leder", 3)
        self.frei_ablegen(3, REACH + 1)
        self.w.collect(self.lio, "Leder", 1)
        self.assertEqual(inventory(self.w, self.lio)["Leder"], 1)
        action(self.game, "Inventar Nähen")
        self.assertIn("fehlen noch 2", self.game.inventory_note)
        self.w.decide(self.lio)
        self.assertFalse(held(self.lio, PACK))
        self.assertEqual(self.lio.staged["Leder"], 1)
        self.assertEqual(finn.staged["Leder"], 3)
        self.assertEqual(sum(s.count for s in self.w.unowned if s.name == "Leder"), 3)
