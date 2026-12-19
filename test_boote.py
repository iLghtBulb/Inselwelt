"""Fest verankerte Boote, Steuerung und physische Wege bis zum Meer."""
import math
import unittest

from boote import Boat, COVE, EAST, PORTS, WEST_DOCK, open_water, sea_path
from natur import LANDING, global_pos
from riffweg import ROUTE, collision
from simulation import World


def moor(w,p,site=None):
    if site is None:
        site=w.free_berth(p.forest)
    shore,anchor=site
    boat=Boat(anchor,p.forest,shore,p.name)
    w.boats.append(boat)
    return boat


def pilot(w,p):
    boat=moor(w,p,(None,p.pos))
    boat.driver=p
    boat.home=p.pos
    p.boat=boat
    return boat


class BoatTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        for q in self.w.people:
            q.manual=True
        self.p=self.w.people[0]

    def test_bau_am_ufer_verbraucht_holz_erst_vor_ort(self):
        w,p=self.w,self.p
        p.bag["Holz"]=30
        self.assertTrue(w.command(p,"Boot"))
        self.assertGreater(math.dist(p.pos,LANDING),400)
        w.advance(100)
        self.assertEqual(p.bag["Holz"],30)
        self.assertFalse(w.boats)
        w.advance(850)
        self.assertEqual(p.pos,LANDING)
        boat,=w.boats
        self.assertTrue(open_water(boat.pos))
        self.assertEqual(p.bag["Holz"],0)
        self.assertNotIn("Boot",p.bag)
        self.assertTrue(p.mind.knows("Boot"))
        self.assertFalse(p.aboard)
        w.command(p,"Ziel",(850,0))
        w.advance(100)
        self.assertEqual(boat.pos,EAST[1])
        self.assertIsNone(boat.driver)

    def test_einsteigen_fahrt_und_anlegen(self):
        w,p=self.w,self.p
        p.pos=LANDING
        boat=moor(w,p)
        q=w.people[1]
        q.pos=p.pos
        self.assertTrue(w.command(p,"Einsteigen",boat))
        self.assertFalse(w.command(p,"Einsteigen",boat))
        w.advance(18)
        self.assertIs(p.boat,boat)
        self.assertIs(boat.driver,p)
        self.assertFalse(w.command(p,"Boot"))
        w.command(p,"Ziel",(1130,0))
        w.advance(50)
        self.assertFalse(w.command(q,"Einsteigen",boat))
        self.assertEqual(p.pos,(1130,0))
        self.assertEqual(p.pos,boat.pos)
        self.assertFalse(w.command(p,"Aussteigen"))
        self.assertFalse(w.command(p,"Holz"))
        w.command(p,"Ziel",(0,0))
        w.advance(100)
        self.assertTrue(open_water(boat.pos))
        parked=boat.pos
        self.assertTrue(w.command(p,"Aussteigen"))
        w.advance(20)
        self.assertFalse(p.aboard)
        self.assertIsNone(boat.driver)
        self.assertEqual(parked,boat.pos)
        self.assertNotIn("Boot",p.bag)
        self.assertTrue(w.command(q,"Einsteigen",boat))
        w.advance(26)
        self.assertIs(boat.driver,q)

    def test_tod_laesst_boot_auf_see_zurueck(self):
        w,p=self.w,self.p
        p.pos=(1100,0)
        boat=pilot(w,p)
        w.death(p,"Test")
        self.assertIsNone(boat.driver)
        self.assertEqual(boat.pos,(1100,0))
        self.assertIsNone(p.boat)
        self.assertNotIn("Boot",w.bodies[0].bag)
        self.assertFalse(w.command(w.people[1],"Einsteigen",boat))

    def test_seeboot_bleibt_im_see(self):
        from boote import LAKE_PORTS
        w,p=self.w,self.p
        p.pos,anchor=LAKE_PORTS[0]
        p.bag["Holz"]=30
        self.assertTrue(w.command(p,"Boot"))
        w.advance(56)
        self.assertEqual(w.boats[0].pos,anchor)
        self.assertFalse(w.command(p,"Waldinsel"))
        self.assertTrue(w.command(p,"Einsteigen"))
        w.advance(15)
        self.assertTrue(p.boat.lake)
        self.assertFalse(w.command(p,"Waldinsel"))
        self.assertTrue(w.command(p,"Ziel",(0,0)))
        w.advance(200)
        self.assertTrue(p.boat.lake)

    def test_alle_bauplaetze_und_fahrt_um_das_kap(self):
        for forest,ports in enumerate(PORTS):
            for shore,at in ports:
                self.assertFalse(open_water(global_pos(shore,forest)))
                self.assertTrue(open_water(global_pos(at,forest)))
                self.assertLess(math.dist(shore,at),30)
        lane=sea_path(EAST[1],ROUTE[1])
        self.assertGreater(len(lane),2)
        for a,b in zip((EAST[1],*lane),lane):
            self.assertFalse(collision(a,b))
            steps=math.ceil(math.dist(a,b))
            for i in range(steps):
                self.assertTrue(open_water(tuple(x+(y-x)*i/steps for x,y in zip(a,b))))

    def test_zwei_am_ufer_gebaute_boote_bleiben_getrennt(self):
        w,p=self.w,self.p
        q=w.people[1]
        for x in (p,q):
            x.pos=LANDING
            x.bag["Holz"]=30
            self.assertTrue(w.command(x,"Boot"))
        w.advance(120)
        self.assertEqual(len(w.boats),2)
        a,b=w.boats
        self.assertGreater(math.dist(a.pos,b.pos),30)
        self.assertTrue(w.command(p,"Waldinsel"))
        self.assertTrue(w.command(q,"Waldinsel"))
        w.advance(270)
        self.assertTrue(p.forest and q.forest)
        self.assertGreater(math.dist(a.pos,b.pos),30)
        self.assertTrue(a.forest and b.forest)
        self.assertFalse(a.driver or b.driver)
