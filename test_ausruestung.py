"""Die Regeln für Schmiede und Verschleiß ohne Spielwelt testen."""
from collections import Counter
from types import SimpleNamespace
import unittest

from ausruestung import DURABILITY, IRON, best, left, use


class AusruestungsTests(unittest.TestCase):
    def setUp(self):
        self.figur = SimpleNamespace(bag=Counter(), wear=Counter())

    def test_schmiederezepte(self):
        self.assertEqual(IRON, {
            "Schere": ({"Eisen": 1}, 25, "shears"),
            "Eisenschwert": ({"Holz": 1, "Eisen": 3, "Kohle": 1}, 40, "ironsword"),
            "Eisenschaufel": ({"Holz": 1, "Eisen": 2, "Kohle": 1}, 30, "ironshovel"),
            "Eisenaxt": ({"Holz": 1, "Eisen": 2, "Kohle": 1}, 30, "ironaxe"),
            "Eisenhacke": ({"Holz": 1, "Eisen": 2, "Kohle": 1}, 30, "ironhoe"),
            "Eisenspitzhacke": ({"Holz": 1, "Eisen": 3, "Kohle": 1}, 45, "ironpick"),
            "Eisenspeer": ({"Holz": 1, "Eisen": 2, "Kohle": 1}, 30, "ironspear"),
            "Eisenpanzer": ({"Eisen": 5, "Kohle": 1}, 60, "armor"),
        })

    def test_haltbarkeit_und_ersatzgeraete(self):
        p = self.figur
        werte = {
            "Schere": 30,
            "Axt": 18, "Hacke": 18, "Spitzhacke": 6, "Speer": 18,
            "Steinschwert": 18, "Schaufel": 18, "Eisenschwert": 54, "Eisenschaufel": 54,
            "Bogen": 24, "Angel": 20, "Eisenaxt": 54, "Eisenhacke": 54,
            "Eisenspitzhacke": 50, "Eisenspeer": 54, "Eisenpanzer": 6,
        }
        self.assertEqual(DURABILITY, werte)
        for name, dauer in werte.items():
            with self.subTest(geraet=name):
                p.bag[name] = 2
                for anzahl in (2, 1):
                    for rest in range(dauer, 0, -1):
                        self.assertEqual(p.bag[name], anzahl)
                        self.assertEqual(left(p, name), rest)
                        self.assertEqual(use(p, name), rest == 1)
                    self.assertEqual(p.wear[name], 0)
                    self.assertEqual(p.bag[name], anzahl - 1)
                self.assertEqual(left(p, name), 0)
                self.assertFalse(use(p, name))
                self.assertIsNone(best(p, name))

    def test_eisen_hat_vorrang_bis_zum_bruch(self):
        p = self.figur
        for basis in ("Axt", "Spitzhacke", "Hacke", "Speer", "Schaufel"):
            with self.subTest(basis=basis):
                eisen = "Eisen" + basis.lower()
                p.bag[basis] = 1
                self.assertFalse(use(p, basis))
                p.bag[eisen] = 1
                p.wear[eisen] = DURABILITY[eisen] - 1
                self.assertEqual(best(p, basis), eisen)
                self.assertEqual(left(p, basis), DURABILITY[basis] - 1)
                self.assertEqual(left(p, eisen), 1)
                self.assertTrue(use(p, best(p, basis)))
                self.assertEqual(best(p, basis), basis)
                self.assertEqual(left(p, basis), DURABILITY[basis] - 1)

    def test_kein_verschleiss_an_rohstoffen_oder_fehlenden_geraeten(self):
        p = self.figur
        p.bag.update(Holz=4, Eisenpanzer=1)
        for name in ("Holz", "Angel", "Speer", None):
            self.assertIsNone(best(p, name))
            self.assertEqual(left(p, name), 0)
            self.assertFalse(use(p, name))
        self.assertEqual(p.bag, Counter(Holz=4, Eisenpanzer=1))
        self.assertFalse(p.wear)


if __name__ == "__main__":
    unittest.main()
