"""Bedienung des Zeitraffers mit Tastatur und Maus."""
import os
import unittest
from unittest.mock import patch


class SpeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        env.start()
        cls.addClassCleanup(env.stop)
        import spiel
        cls.spiel=spiel
        cls.pg=spiel.pg
        spiel.font.cache_clear()
        cls.addClassCleanup(spiel.pg.quit)
        cls.addClassCleanup(spiel.font.cache_clear)

    def setUp(self):
        self.g=self.spiel.Game((1050,680),338)

    def keys(self,*keys):
        for key in keys:
            self.g.handle(self.pg.event.Event(self.pg.KEYDOWN,key=key))

    def click(self,name):
        self.g.draw()
        rect=next(r for r,a in self.g.buttons if a==name)
        self.g.handle(self.pg.event.Event(self.pg.MOUSEBUTTONDOWN,button=1,pos=rect.center))

    def test_sieben_stufen_und_groesseres_dorf(self):
        level=self.spiel.speed_level
        self.assertEqual(len(set(self.spiel.SPEED_COLORS)),7)
        self.assertEqual([level(n,3) for n in (1,2,10,30,100,600,2000)],list(range(7)))
        self.assertGreater(level(20,9),level(20,3))
        self.assertEqual(level(6000,100),6)

    def test_nummernblock_eintraege_und_zeitverlauf(self):
        g,pg=self.g,self.pg
        g.speed=6000
        start=g.world.time
        self.keys(pg.K_t,pg.K_KP3,pg.K_KP8,pg.K_BACKSPACE,pg.K_KP7)
        g.tick(.2)
        self.assertEqual(g.world.time,start)
        self.assertEqual(g.speed,6000)
        self.assertEqual(g.speed_edit,"37")
        self.keys(pg.K_KP_ENTER)
        g.tick(.1)
        self.assertAlmostEqual(g.world.time-start,3.7)

    def test_falsche_eingabe_und_korrektur(self):
        g,pg=self.g,self.pg
        self.keys(pg.K_t)
        for keys in [(pg.K_DELETE,), (pg.K_0,), (pg.K_MINUS,pg.K_2),
                     (pg.K_1,pg.K_COMMA,pg.K_5), (pg.K_6,pg.K_0,pg.K_0,pg.K_1)]:
            self.keys(*keys,pg.K_RETURN)
            self.assertEqual(g.speed,1)
            self.assertIsNotNone(g.speed_edit)
        self.keys(pg.K_4,pg.K_2)
        self.click("Tempo OK")
        self.assertEqual(g.speed,42)
        self.assertIsNone(g.speed_edit)

    def test_mine_pause_und_abbrechen(self):
        g,pg=self.g,self.pg
        g.action("Pause")
        g.map.cave=True
        g.map.depth=0
        self.click("Zeitraffer")
        self.keys(pg.K_2,pg.K_3,pg.K_ESCAPE)
        self.assertEqual(g.map.depth,0)
        self.assertEqual(g.speed,1)
        self.keys(pg.K_t,pg.K_3,pg.K_RETURN)
        self.assertEqual(g.speed,3)
        self.assertTrue(g.paused)
        self.keys(pg.K_t,pg.K_2)
        g.handle(pg.event.Event(pg.WINDOWFOCUSLOST))
        self.assertIsNone(g.speed_edit)
        self.assertEqual(g.speed,3)
