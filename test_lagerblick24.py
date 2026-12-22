"""Bedienung der beiden Lager aus dem Inventar, ohne sichtbares Spielfenster."""
import os
import unittest
from unittest.mock import patch

from inventar16 import REACH, carried, limit
from werkstatt import House


class LagerblickTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        env.start()
        cls.addClassCleanup(env.stop)
        import spiel
        cls.spiel = spiel
        spiel.font.cache_clear()
        cls.addClassCleanup(spiel.pg.quit)
        cls.addClassCleanup(spiel.font.cache_clear)

    def setUp(self):
        game = self.game = self.spiel.Game((1050, 680), 338)
        self.w = game.world
        self.p = game.chosen
        self.w.chest_pos = self.p.pos
        game.action("Inventar")

    def buttons(self):
        self.game.popup()
        buttons = dict((cmd, rect) for rect, cmd in self.game.buttons if cmd is not None)
        for cmd, rect in buttons.items():
            self.assertTrue(self.game.screen.get_rect().contains(rect), cmd)
            self.assertFalse(any(rect.colliderect(other) for key, other in buttons.items()
                                 if key != cmd), cmd)
        return buttons

    def click(self, cmd):
        pg = self.spiel.pg
        pos = self.buttons()[cmd].center
        self.game.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos))

    def test_kiste_eigene_ablagen_platzgrenze_und_anderer_bewohner(self):
        self.p.bag["Holz"] = 4
        limit(self.w, self.p)
        self.assertIn("Inventar Nähen", self.buttons())
        self.click("Inventar Lager")
        self.click("Inventar Einlagern Holz 4")
        self.assertFalse(self.p.bag["Holz"])
        self.click("Inventar Entnehmen 0 4")
        self.assertEqual(carried(self.p)["Holz"], 1)
        self.click("Inventar Entnehmen 0 1")
        self.assertIn("Platz", self.game.inventory_note)
        self.click("Inventar")
        self.assertIn("Inventar Nähen", self.buttons())
        other = self.game.chosen = self.w.people[1]
        other.pos = self.p.pos
        self.click("Inventar Lager")
        self.click("Inventar Entnehmen 0 1")
        self.assertEqual(carried(other)["Holz"], 1)

    def test_volle_seite_futter_und_maximale_samenmenge(self):
        self.p.bag.update(Holz=1, Eisen=1, Stein=1, Leder=1, Kohle=2, Gold=1, Mais=3, Weizensamen=1500)
        limit(self.w, self.p, "Holz")
        self.w.chest.food = 2.5
        self.click("Inventar Lager")
        self.click("Inventar Seite 0 1")
        self.click("Inventar Einlagern Weizensamen 1500")
        self.click("Inventar Einlagern Holz 1")
        self.click("Inventar Entnehmen 0 1")
        self.assertEqual(self.w.chest.food, 1.5)
        self.click("Inventar Einlagern Futter 1")
        self.assertEqual(self.w.chest.food, 2.5)
        self.click("Inventar Entnehmen 2 1500")
        self.assertEqual(carried(self.p)["Weizensamen"], 1000)
        self.assertIn("1000", self.game.inventory_note)

    def test_privates_haus_bleibt_fuer_andere_gesperrt(self):
        p, w = self.p, self.w
        w.houses.append(House(p.pos, "Finn", 0, resident=p.name))
        p.bag["Axt"] = 1
        p.wear["Axt"] = 2
        self.click("Inventar Lager")
        self.click("Inventar Haus")
        self.click("Inventar Einlagern Axt 1")
        self.click("Inventar Kiste")
        self.assertNotIn("Inventar Entnehmen 0 1", self.buttons())
        self.game.chosen = w.people[1]
        self.game.chosen.pos = p.pos
        self.click("Inventar Haus")
        self.assertNotIn("Inventar Entnehmen 0 1", self.buttons())
        self.game.chosen = p
        self.click("Inventar Entnehmen 0 1")
        self.assertEqual((carried(p)["Axt"], p.wear["Axt"]), (1, 2))

    def test_ausser_reichweite_erst_zur_kiste_gehen(self):
        x, y = self.p.pos
        self.w.chest_pos = (x + REACH + 20, y)
        self.p.bag["Holz"] = 1
        self.click("Inventar Lager")
        self.assertNotIn("Inventar Einlagern Holz 1", self.buttons())
        self.click("Inventar Lagerweg")
        self.assertIsNone(self.game.dialog)
        self.assertEqual(self.p.task, "Ziel")
        self.w.advance(45)
        self.game.action("Inventar")
        self.click("Inventar Lager")
        self.assertIn("Inventar Einlagern Holz 1", self.buttons())
        self.p.cave = True
        buttons = self.buttons()
        self.assertNotIn("Inventar Lagerweg", buttons)
        self.assertNotIn("Inventar Einlagern Holz 1", buttons)
