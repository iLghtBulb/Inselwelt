"""Grabsteine auf den Inseln und in den beleuchteten Gängen der Mine."""
from collections import Counter
import os
import unittest
from unittest.mock import patch

import hoehle
from fundstuecke import Body
from natur import global_pos
from simulation import World


class GrabkartenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        cls.env.start()
        import karte
        cls.karte=karte
        karte.font.cache_clear()
        karte.pg.display.init()
        karte.pg.font.init()
        cls.screen=karte.pg.display.set_mode((970,760))

    @classmethod
    def tearDownClass(cls):
        cls.karte.font.cache_clear()
        cls.karte.pg.quit()
        cls.env.stop()

    def setUp(self):
        self.w=World(338)
        self.cam=self.karte.Map()

    def draw(self):
        self.cam.render(self.screen,self.w,0,self.w.people[0])

    def test_leiche_und_mehrere_graeber_bleiben_an_ihren_koordinaten(self):
        w,cam=self.w,self.cam
        ort=(-115,185)
        cam.focus.update(ort)
        w.bodies.append(Body("Nika","fox",ort,False,Counter()))
        w.graves.extend([Body("Levi","sky",(-143,165),False,Counter()),
                         Body("Sami","sun",(-87,165),False,Counter(Holz=2))])
        previous=0
        for zoom in (1,3,8,24,48):
            cam.zoom=zoom
            self.draw()
            self.assertEqual(len(cam.grave_boxes),2)
            self.assertEqual(len(cam.body_boxes),1)
            self.assertGreater(cam.grave_boxes[0][0].width,previous)
            previous=cam.grave_boxes[0][0].width
            for rect,grave in cam.grave_boxes:
                self.assertTrue(rect.collidepoint(cam.pixel(grave.pos)))
                self.assertIs(cam.grave_at(rect.center),grave)

    def test_kein_virtuelles_verschieben_auch_bei_gleicher_position(self):
        pos=(-115,185)
        self.cam.focus.update(pos)
        self.w.graves.extend(Body(name,"sky",pos,False,Counter()) for name in ("Levi","Sami"))
        self.draw()
        a,b=self.cam.grave_boxes
        self.assertEqual(a[0],b[0])
        self.assertTrue(a[0].collidepoint(self.cam.pixel(pos)))

    def test_grab_auf_der_waldinsel(self):
        cam=self.cam
        grave=Body("Barbar","barbar",(-162,62),True,Counter())
        self.w.graves.append(grave)
        cam.zoom=8
        cam.focus.update(grave.pos)
        self.draw()
        self.assertFalse(cam.grave_boxes)
        cam.focus.update(global_pos(grave.pos,True))
        self.draw()
        self.assertIs(cam.grave_at(cam.bounds.center),grave)

    def test_grab_in_der_mine_nur_bei_licht_und_auf_der_richtigen_ebene(self):
        w,cam=self.w,self.cam
        floor=w.mine.floors[0]
        grave=Body("Nika","fox",hoehle.ENTRY,False,Counter(),cave=True)
        w.graves.append(grave)
        self.draw()
        self.assertFalse(cam.grave_boxes)
        cam.look_below(0)
        self.draw()
        self.assertIs(cam.grave_boxes[0][1],grave)
        cam.look_below(1)
        self.draw()
        self.assertFalse(cam.grave_boxes)
        grave.pos=(0,-160)
        self.assertFalse(floor.lit(*grave.pos))
        cam.look_below(0,grave.pos)
        self.draw()
        self.assertFalse(cam.grave_boxes)


if __name__=="__main__":
    unittest.main()
