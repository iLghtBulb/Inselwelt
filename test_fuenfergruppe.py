"""Start der fünf Gründer und Namensvergabe in ihrer Runde."""
import unittest

from fuenfergruppe import erweitern
from regeln import DAY, NIGHT
from simulation import COLORS, World
from wege import free_area, land
from werkstatt import House


class GruppenstartTests(unittest.TestCase):
    def test_optionaler_start_mit_fuenf_eigenstaendigen_erwachsenen(self):
        w = World(338)
        trio = w.people.copy()
        self.assertEqual(len(trio), 3)
        erweitern(w)
        erweitern(w)
        self.assertEqual(w.people[:3], trio)
        self.assertEqual([p.name for p in w.people], ["Mira", "Finn", "Lio", "Nika", "Sami"])
        self.assertEqual(len({p.personality.title for p in w.people}), 5)
        self.assertEqual(len({p.pos for p in w.people}), 5)
        self.assertEqual(len({p.color for p in w.people}), 5)
        self.assertEqual(len({id(p.mind) for p in w.people}), 5)
        self.assertFalse(any("Alle drei" in msg for _, msg in w.events))
        for p in w.people:
            self.assertGreaterEqual(w.time - p.born, w.adult_age)
            self.assertFalse(p.manual or p.parents or p.arrived or p.bag or p.mind.learned)
            self.assertEqual((p.needs.hearts, p.needs.water, p.needs.eaten), (2, 0, 0))
            self.assertIn(p.role, range(3))
            self.assertIn(p.sprite, {sprite for sprite, _ in COLORS})
            self.assertTrue(land(p.pos, False) and free_area(w, p.pos, 2, 2))
        w.advance(10)
        self.assertTrue(all(p.distance > 0 for p in w.people))

    def test_neue_namen_fuer_kinder_und_schiffbruechige(self):
        w = World(338)
        erweitern(w)
        w.time = DAY - NIGHT
        w.chest.food = 36
        w.houses = [House((-220 + i*60, 120), "", 0) for i in range(6)]
        for p in w.people[-2:]:
            p.urge = 1
            p.needs.eat(3)
            p.needs.drink("Bach")
            p.inside = w.houses[3]
        w.family(w.houses[3])
        self.assertEqual(w.people[-1].parents, ("Nika", "Sami"))
        names = {p.name for p in w.people}
        self.assertEqual(len(names), 6)
        self.assertNotIn(w.new_sailor((0, 0)).name, names)

    def test_keine_neuen_gruender_in_laufender_runde(self):
        w = World(338)
        w.advance(1)
        erweitern(w)
        self.assertEqual(len(w.people), 3)
