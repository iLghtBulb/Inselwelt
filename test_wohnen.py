"""Kleidung und Hausansicht ohne sichtbares Spielfenster prüfen."""
import os
import unittest
from unittest.mock import patch

from regeln import DAY
from werkstatt import House


class WohnenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = patch.dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        cls.env.start()
        import karte
        import spiel
        import hausblick
        cls.karte, cls.pg, cls.spiel, cls.view = karte, karte.pg, spiel, hausblick
        karte.font.cache_clear()

    @classmethod
    def tearDownClass(cls):
        cls.karte.font.cache_clear()
        cls.pg.quit()
        cls.env.stop()

    def setUp(self):
        self.g = self.spiel.Game((1050,680),338)
        self.w = self.g.world
        self.house = House((-115,185),"Mira",0,False)
        self.site = House((110,185),"Finn",3*DAY)
        self.ruin = House((-115,-115),"Lio",0,roof="")
        self.w.houses.extend((self.house,self.site,self.ruin))

    def test_panzerschutz_und_kleidung_in_beiden_schrittphasen(self):
        for person in self.w.people:
            for frame in (0,1):
                original = self.karte.sprite(person.sprite+str(frame))
                plain = self.pg.image.tobytes(original,"RGBA")
                variants = set()
                for iron in (0,1):
                    for warm in (False,True):
                        person.bag["Eisenpanzer"] = iron
                        person.warm = warm
                        pic = self.karte.dressed(person,32,frame)
                        variants.add(self.pg.image.tobytes(pic,"RGBA"))
                        self.assertEqual(pic.size,original.size)
                        self.assertEqual(pic.get_at((19,15-frame)),original.get_at((19,15-frame)))
                        self.assertEqual(self.karte.dressed(person,89,frame).size,(89,89))
                self.assertEqual(len(variants),4)
                self.assertEqual(self.pg.image.tobytes(original,"RGBA"),plain)
        for name in ("shears","coat"):
            self.assertTrue(self.karte.sprite(name,28).get_bounding_rect().width)

    def test_haus_baustelle_und_ruine_anklickbar_auch_nach_zoom(self):
        cam = self.g.map
        for zoom in (1,4,12,24):
            cam.zoom = zoom
            cam.focus.update(self.house.pos)
            cam.render(self.g.screen,self.w,0,self.g.chosen)
            self.assertEqual(len(cam.house_boxes),3)
            for rect,house in cam.house_boxes:
                self.assertIs(cam.house_at(rect.center),house)
                self.assertIs(cam.house_at(cam.pixel(house.pos)),house)
        cam.look_below(0)
        cam.render(self.g.screen,self.w,0,self.g.chosen)
        self.assertFalse(cam.house_boxes)

    def test_bewohner_tuer_bauzustand_und_nacht_sind_live(self):
        game, house = self.g, self.house
        panel = self.pg.Rect(0,0,730,598)
        def image(h):
            game.buttons.clear()
            game.screen.fill("#112b34")
            self.view.draw_house(game,h,panel)
            interior = game.screen.subsurface((29,70,672,348))
            return self.pg.image.tobytes(interior,"RGB")

        empty = image(house)
        self.assertFalse(house.opened)
        actions = {action for _,action in game.buttons}
        self.assertEqual(actions,{"Haus zurück","Haus weiter","Pause"})
        self.assertNotEqual(image(self.site),empty)
        self.assertNotEqual(image(self.ruin),empty)
        house.opened = True
        opened = image(house)
        self.assertNotEqual(opened,empty)
        guest, absent, dead = self.w.people
        for p in (guest,dead):
            p.inside = house
            house.inside.add(p.name)
        dead.needs.hearts = 0
        self.assertEqual(self.view.residents(self.w,house),[guest])
        self.assertNotEqual(image(house),opened)
        self.w.time = DAY-200
        self.w.weather = "Schnee"
        night = image(house)
        self.w.leave(guest)
        self.assertNotEqual(night,image(house))
        self.assertIsNone(absent.inside)

    def test_mausklick_blick_ins_haus_auch_bei_geschlossener_tuer(self):
        game, house, pg = self.g, self.house, self.pg
        guest = self.w.people[1]
        guest.pos, guest.inside, guest.wait = house.pos, house, 40
        house.inside.add(guest.name)
        game.map.zoom = 7
        game.map.focus.update(house.pos)
        game.draw()

        def click(point):
            game.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=point))
            game.draw()

        def button(action):
            click(next(rect.center for rect,key in game.buttons if key==action))

        click(game.map.house_boxes[0][0].center)
        self.assertEqual(game.dialog,"Hausblick")
        self.assertIs(game.house_view,house)
        self.assertIs(game.chosen,self.w.people[0])
        self.assertFalse(game.chosen.manual)
        button("Haus weiter")
        self.assertIs(game.house_view,self.site)
        button("Haus zurück")
        self.assertIs(game.house_view,house)
        before = self.w.time
        button("Pause")
        game.tick(.1)
        self.assertEqual(self.w.time,before)
        button("Pause")
        game.tick(.1)
        self.assertGreater(self.w.time,before)
        button("Zu")
        self.assertIsNone(game.dialog)
        self.assertIs(guest.inside,house)
        self.assertFalse(house.opened)


if __name__ == "__main__":
    unittest.main()
