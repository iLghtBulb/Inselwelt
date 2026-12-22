"""Gemeinsame Fußwege, Wassergrenzen und die Darstellung der Spuren."""
from types import SimpleNamespace
import unittest

import pygame as pg

import hoehle
from pfadgrafik import TrailLayer
import sandinsel
from simulation import World
from trampelpfade import EDGE, MAX_WEAR, REGROW_DAYS, Trails, surface
import waldinsel
import wildnis


class TrailTests(unittest.TestCase):
    def setUp(self):
        self.trails = Trails()
        self.layer = TrailLayer()

    def cross(self, n):
        for _ in range(n):
            self.trails.walk(object(), (-54,31.5), (54,31.5), 108)

    def draw(self, season="spring", scale=1):
        # Die Bildmitte liegt genau zwischen zwei Kacheln.
        screen = pg.Surface((2*EDGE,EDGE), pg.SRCALPHA)
        cam = SimpleNamespace(bounds=screen.get_rect(), scale=scale,
                              pixel=lambda p: (EDGE+p[0]*scale, 31+(p[1]-31)*scale))
        self.layer.draw(screen, cam, SimpleNamespace(trails=self.trails), "Mutterinsel", season)
        return screen

    def test_wiederholte_wege_mehrerer_personen(self):
        self.cross(1)
        self.assertFalse(self.draw().get_bounding_rect())
        self.cross(6)
        first = self.draw().get_at((EDGE,31))
        self.assertGreater(first.a, 0)
        self.cross(18)
        strong = self.draw()
        self.assertGreater(strong.get_at((EDGE,31)).a, first.a)
        self.assertTrue(all(strong.get_at((x,31)).a for x in range(EDGE-50,EDGE+50)))
        self.assertFalse(strong.get_at((EDGE,46)).a)

    def test_zeitraffer_und_kleine_schritte_gleicher_weg(self):
        self.cross(1)
        other = Trails()
        person = object()
        for x in range(-54,54):
            other.walk(person, (x,31.5), (x+1,31.5), 1)
        for key,tile in self.trails.areas["Mutterinsel"].items():
            self.assertEqual(tile.hits, other.areas["Mutterinsel"][key].hits)

    def test_ohne_verkehr_waechst_gras_nach(self):
        self.cross(MAX_WEAR+10)
        self.assertTrue(self.draw().get_bounding_rect())
        for day in range(1, REGROW_DAYS*MAX_WEAR+1):
            self.trails.dawn(day)
        self.assertFalse(self.trails.areas["Mutterinsel"])
        self.assertFalse(self.draw().get_bounding_rect())

    def test_schnee_und_hoher_zoom_am_kachelrand(self):
        self.cross(16)
        summer = self.draw("summer").get_at((EDGE,31))
        winter = self.draw("winter").get_at((EDGE,31))
        self.assertGreater(summer.r, summer.b)
        self.assertLess(winter.r, winter.b)
        close = self.draw("winter", 16)
        self.assertEqual(close.get_at((EDGE,31)), winter)
        self.assertTrue(close.get_at((EDGE-1,31)).a)

    def test_verschiedene_inseln_und_wasser(self):
        self.assertEqual(surface(*waldinsel.VILLAGE, True), "Waldinsel")
        self.assertEqual(surface(*waldinsel.VILLAGE, False), "Mutterinsel")
        self.assertEqual(surface(*sandinsel.CENTER, False), "Sandinsel")
        self.assertEqual(surface(*wildnis.PORT, False), "Fjordland")
        for x,y in ((510,241),(3000,0)):
            self.trails.walk(object(), (x,y), (x+12,y), 12)
        self.assertFalse(self.trails.areas)

    def test_nur_echte_schritte_an_der_oberflaeche(self):
        w = World(338)
        p = w.people[0]
        p.manual = True
        p.cave = True
        p.pos = hoehle.ENTRY
        p.go("Gehen", (0,120), "Ziel")
        w.move(p,1)
        self.assertNotEqual(p.pos, hoehle.ENTRY)
        self.assertFalse(w.trails.areas)
        p.cave = False
        p.pos = (-100,100)
        p.go("Gehen", (-50,100), "Ziel")
        w.move(p,0)
        self.assertFalse(w.trails.areas)
        w.move(p,1)
        self.assertTrue(w.trails.areas["Mutterinsel"])
        self.assertFalse(World(338).trails.areas)
