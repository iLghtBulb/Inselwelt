"""Wolfsklicks und Aufträge mit der echten pygame-Ereignisverarbeitung."""
import os
import unittest
from unittest.mock import patch

from regeln import DAY, NIGHT


class WolfsklickTests(unittest.TestCase):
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
        self.game = self.spiel.Game((1050,680),338)
        w = self.game.world
        for p in w.people:
            p.manual = True
        w.time = DAY-NIGHT-1
        w.advance(1)
        self.p = self.game.chosen
        self.p.bag.update({"Eisenschwert":1,"Eisenpanzer":1})
        self.cam = self.game.map
        self.wolf = w.wolves[1]
        self.cam.focus.update(self.wolf.pos)
        self.cam.zoom = 6
        self.game.draw()

    def click(self,pos,button=1):
        pg = self.spiel.pg
        self.game.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=button,pos=pos))
        self.game.draw()

    def button(self,action):
        rect = next(box for box,what in self.game.buttons if action==what)
        self.assertTrue(self.game.screen.get_rect().contains(rect))
        self.click(rect.center)

    def wolf_box(self):
        box = next(rect for rect,wolf in self.cam.wolf_boxes if wolf is self.wolf)
        self.assertTrue(self.cam.bounds.contains(box))
        self.assertIs(self.cam.wolf_at(box.center),self.wolf)
        return box

    def test_rechtsklick_trifft_den_gewaehlten_wolf_in_jeder_zoomstufe(self):
        self.p.pos = self.game.world.wolves[0].pos
        width = 0
        for zoom in (1,5,12,48):
            self.cam.zoom = zoom
            self.game.draw()
            box = self.wolf_box()
            self.assertGreater(box.width,width)
            width = box.width
            self.click(box.center,3)
            self.assertIs(self.p.target,self.wolf)
            self.assertEqual(self.p.task,"Wolf")
        self.assertEqual(self.wolf.hp,self.wolf.max_hp)
        self.assertEqual(self.p.wear["Eisenschwert"],0)

    def test_auftrag_waehlt_naechsten_wolf_und_endet_bei_tagesanbruch(self):
        self.p.pos = (self.wolf.pos[0]+50,self.wolf.pos[1])
        self.button("Charakter")
        self.button("Aufträge")
        self.button("Befehl Wolf")
        self.assertIsNone(self.game.dialog)
        self.assertIs(self.p.target,self.wolf)
        self.game.world.time = DAY-1
        self.game.tick(1)
        self.game.draw()
        self.assertIsNone(self.p.target)
        self.assertFalse(self.cam.wolf_boxes)
        self.assertIsNone(self.cam.wolf_at(self.cam.bounds.center))

    def test_zeitraffer_und_erneuter_klick_verdoppeln_keinen_treffer(self):
        g,p,wolf = self.game,self.p,self.wolf
        p.pos = (wolf.pos[0]+1,wolf.pos[1])
        self.button("Zeitraffer")
        pg=self.spiel.pg
        for key in (pg.K_6,pg.K_0,pg.K_0,pg.K_0,pg.K_RETURN):
            g.handle(pg.event.Event(pg.KEYDOWN,key=key))
        self.assertEqual(g.speed,6000)
        self.click(self.wolf_box().center,3)
        g.tick(1/g.speed)
        g.draw()
        self.assertEqual((wolf.hp,p.wear["Eisenschwert"],p.wear["Eisenpanzer"]),(.5,1,1))
        self.click(self.wolf_box().center,3)
        g.tick(1/g.speed)
        self.assertEqual((wolf.hp,p.wear["Eisenschwert"]),(.5,1))
        # Ein ganzes Bild bei 6000× umfasst 100 simulierte Sekunden.
        g.tick(1/60)
        g.draw()
        self.assertEqual((wolf.hp,p.wear["Eisenschwert"],p.wear["Eisenpanzer"]),(0,2,1))
        self.assertEqual(p.needs.hearts,2)
        self.assertIsNone(p.target)
        self.assertNotIn(wolf,g.world.wolves)
        self.assertFalse(any(w is wolf for _,w in self.cam.wolf_boxes))
        self.assertIsNone(self.cam.wolf_at(self.cam.pixel(wolf.pos)))


if __name__ == "__main__":
    unittest.main()
