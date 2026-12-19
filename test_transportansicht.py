"""Mausbedienung von Booten, Bestattungen und Tragen ohne sichtbares Fenster."""
from collections import Counter
import os
import unittest
from unittest.mock import patch

from boote import Boat, EAST, WEST_DOCK
from friedhof import Cemetery
from fundstuecke import Body
from natur import global_pos


class Transportansicht(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        cls.env.start()
        import spiel
        spiel.font.cache_clear()
        cls.spiel=spiel

    @classmethod
    def tearDownClass(cls):
        cls.spiel.font.cache_clear()
        cls.spiel.pg.quit()
        cls.env.stop()

    def setUp(self):
        self.g=self.spiel.Game((1050,680),338)
        self.w,self.cam,self.p=self.g.world,self.g.map,self.g.chosen
        self.cam.zoom=8
        for person in self.w.people:
            person.manual=True

    def click(self,point,button=1):
        pg=self.spiel.pg
        self.g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=button,pos=point))
        self.g.draw()

    def choose(self,action):
        self.click(next(rect.center for rect,key in self.g.buttons if key==action))

    def test_ein_boot_auch_waehrend_fahrt_und_nach_aussteigen(self):
        boat=Boat(EAST[1],False,EAST[0],self.p.name)
        self.w.boats.append(boat)
        self.p.pos=boat.shore
        self.cam.focus.update(boat.pos)
        self.g.draw()
        self.assertIs(self.cam.boat_at(self.cam.pixel(boat.pos)),boat)
        self.click(self.cam.pixel(boat.pos),3)
        self.w.advance(18)
        self.g.draw()
        self.assertIs(boat.driver,self.p)
        self.assertEqual(len(self.cam.boat_boxes),1)
        self.assertIs(self.cam.boat_at(self.cam.pixel(self.p.pos)),boat)
        self.choose("Befehl Aussteigen")
        self.w.advance(18)
        self.g.draw()
        self.assertIsNone(boat.driver)
        self.assertEqual(len(self.cam.boat_boxes),1)
        self.assertEqual(boat.pos,EAST[1])
        self.assertNotIn("Boot",self.p.bag)

    def test_kein_virtuelles_boot_auf_der_waldinsel(self):
        self.p.forest=True
        self.p.pos=WEST_DOCK[0]
        pt=global_pos(WEST_DOCK[1],True)
        self.cam.focus.update(pt)
        self.g.draw()
        self.assertIsNone(self.cam.boat_at(self.cam.pixel(pt)))
        boat=Boat(WEST_DOCK[1],True,self.p.pos,self.p.name)
        self.w.boats.append(boat)
        self.g.draw()
        self.assertIs(self.cam.boat_at(self.cam.pixel(pt)),boat)
        self.cam.look_below(0)
        self.g.draw()
        self.assertEqual(self.cam.boat_boxes,[])

    def test_zusteigen_ueber_fahrer_und_steuerwechsel_am_ufer(self):
        p,q,r=self.w.people
        boat=Boat(EAST[1],False,EAST[0],p.name)
        p.pos=q.pos=boat.shore
        self.w.boats.append(boat)
        self.cam.focus.update(boat.pos)
        self.g.draw()
        self.click(self.cam.pixel(boat.pos),3)
        self.w.advance(18)
        self.g.chosen=q
        self.g.draw()
        self.assertIs(boat.driver,p)
        hint=self.spiel.boat_hint(boat,q,self.w)
        self.assertIn("1/2",hint)
        self.assertIn("Mitfahren",hint)
        self.click(next((x,y) for x,y,who in self.cam.pick_points if who is p),3)
        self.assertIn(q.name+" steigt ein",self.spiel.boat_hint(boat,r,self.w))
        self.w.advance(18)
        self.g.draw()
        self.assertIs(boat.passenger,q)
        hint=self.spiel.boat_hint(boat,r,self.w)
        self.assertIn("2/2",hint)
        self.assertIn(p.name+" am Steuer",hint)
        self.assertIn(q.name+" fährt mit",hint)
        self.assertNotIn("Rechtsklick",hint)
        self.choose("Sitz 0")
        self.assertIs(self.g.chosen,p)
        self.choose("Befehl Aussteigen")
        self.w.advance(18)
        self.g.draw()
        self.assertIs(boat.driver,q)
        self.assertIsNone(boat.passenger)
        self.assertEqual(len(self.cam.boat_boxes),1)
        self.assertIsNone(p.boat)

    def test_eigener_liegeplatz_erst_wimpel_dann_anklickbares_boot(self):
        p=self.p
        p.bag["Holz"]=30
        self.assertTrue(self.w.command(p,"Boot",auto=True))
        shore,anchor=p.target[1]
        self.cam.focus.update(anchor)
        p.pos=p.goal=shore
        p.waypoints.clear()
        self.w.advance(2)
        self.assertTrue(p.work)
        self.g.draw()
        at=self.cam.pixel(anchor)
        self.assertIn("Bootsbau · "+p.name,[text for text,*_ in self.cam.labels])
        self.assertIsNone(self.cam.boat_at(at))
        p.manual=True
        self.w.advance(56)
        self.g.draw()
        self.assertNotIn("Bootsbau · "+p.name,[text for text,*_ in self.cam.labels])
        self.assertIs(self.cam.boat_at(at),self.w.boats[0])
        self.assertEqual(self.w.boats[0].pos,anchor)

    def test_zwei_sitzplaetze_in_beiden_richtungen_bei_jedem_zoom(self):
        p,q,_=self.w.people
        for forest,pt in ((False,(1121,18)),(True,(-416,32))):
            boat=Boat(pt,forest,None,p.name,p,passenger=q)
            self.w.boats[:]=[boat]
            for who in p,q:
                who.boat=boat
                who.pos=pt
                who.forest=forest
            center=global_pos(pt,forest)
            self.cam.focus.update(center)
            for zoom in (1,4,8,16,48):
                self.cam.zoom=zoom
                for left in (False,True):
                    boat.facing_left=left
                    self.g.draw()
                    self.assertEqual(len(self.cam.boat_boxes),1)
                    self.assertIs(self.cam.boat_at(self.cam.pixel(center)),boat)
                    points=[(x,y) for x,y,who in self.cam.pick_points if who.boat is boat]
                    self.assertEqual(len(points),2)
                    self.assertEqual(points[0][0]>points[1][0],left)
                    for seat,who in zip(points,(p,q)):
                        self.assertIs(self.cam.person_at(seat),who)
                        self.assertIs(self.cam.boat_at(seat),boat)
                    self.assertNotIn("Befehl Aussteigen",[action for _,action in self.g.buttons])
            self.click(points[1])
            self.assertIs(self.g.chosen,q)
            self.choose("Sitz 0")
            self.assertIs(self.g.chosen,p)
            self.choose("Sitz 1")
            self.assertIs(self.g.chosen,q)

    def test_tragen_per_linksklick_und_ablegen_am_neuen_ort(self):
        self.p.pos=(-180,70)
        q=self.w.people[1]
        q.pos=self.p.pos
        q.bag["Eisen"]=3
        self.w.death(q,"Test")
        body=self.w.bodies[0]
        self.cam.focus.update(q.pos)
        self.g.draw()
        self.click(self.cam.body_boxes[0][0].center)
        self.assertEqual(self.g.dialog,"Leiche")
        self.choose("Leiche Tragen")
        self.w.advance(5)
        self.g.draw()
        self.assertIs(self.p.carrying,body)
        self.assertEqual(self.cam.body_boxes,[])
        self.click(self.cam.pixel((-153,70)),3)
        self.w.advance(42)
        self.assertGreater(self.p.pos[0],-160)
        self.g.draw()
        self.choose("Befehl Ablegen")
        self.assertIsNone(self.p.carrying)
        self.assertEqual(self.p.pos,body.pos)
        self.assertEqual(body.bag["Eisen"],3)
        self.assertEqual(len(self.cam.body_boxes),1)

    def test_friedhof_hat_feste_positionen_und_wege_bei_jedem_zoom(self):
        site=Cemetery((-160,66))
        self.w.cemeteries.append(site)
        self.cam.focus.update(site.center)
        for i,plot in enumerate(site.plots):
            self.w.graves.append(Body(str(i),"fox",plot,False,Counter(),buried_by=self.p.name))
        for zoom in (1,3,7,12,24):
            self.cam.zoom=zoom
            self.g.draw()
            self.assertEqual(len(self.cam.grave_boxes),len(site.plots))
            for rect,body in self.cam.grave_boxes:
                self.assertIs(self.cam.grave_at(self.cam.pixel(body.pos)),body)
            rectangles=[rect for rect,_ in self.cam.grave_boxes]
            for i,rect in enumerate(rectangles):
                self.assertEqual(rect.collidelist(rectangles[i+1:]),-1)
            self.assertIsNone(self.cam.grave_at(self.cam.pixel(site.center)))


if __name__ == "__main__":
    unittest.main()
