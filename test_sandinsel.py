"""Reisen zur Sandinsel laufen über dieselbe Weltkarte und dieselben Boote."""
import math
import unittest

import sandinsel as sand
from boote import EAST, WEST_DOCK, open_water, sea_path
from insel import beach, offshore, terrain, water
from simulation import World
from test_boote import moor


class SandinselTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p,self.q,self.r=self.w.people
        for person in self.w.people:
            person.manual=True
            person.needs.eat(3)
            person.needs.drink("Bach")

    def test_strand_flachwasser_haigrenze_und_schiffbare_umfahrung(self):
        self.assertEqual(terrain(*sand.CENTER),"Sandinsel")
        self.assertTrue(beach(*sand.CENTER))
        self.assertFalse(water(*sand.CENTER) or open_water(sand.CENTER))
        self.assertFalse(sea_path(EAST[1],sand.CENTER))
        for shore,at in sand.BERTHS:
            self.assertTrue(sand.land(*shore))
            self.assertTrue(open_water(at))
            self.assertTrue(0<offshore(*at)<30)
        a,b=sand.BUOYS[0],sand.BUOYS[6]
        lane=sea_path(a,b)
        self.assertGreater(len(lane),1)
        for start,end in zip((a,*lane),lane):
            n=math.ceil(math.dist(start,end))
            for i in range(n):
                point=tuple(x+(y-x)*i/n for x,y in zip(start,end))
                self.assertTrue(open_water(point))
        self.assertGreater(offshore(*sand.edge(0,60)),30)

    def test_zu_zweit_mit_rechtsklick_und_zurueck_zum_selben_anleger(self):
        w,p,q,r=self.w,self.p,self.q,self.r
        p.pos=q.pos=EAST[0]
        self.assertFalse(w.command(p,"Ziel",sand.CENTER))
        boat=moor(w,p,EAST)
        other=(1180,-1002)
        self.assertTrue(w.command(p,"Ziel",sand.CENTER))
        self.assertTrue(w.command(q,"Ziel",other))
        w.advance(160)
        self.assertIs(boat.driver,p)
        self.assertIs(boat.passenger,q)
        self.assertEqual(p.pos,q.pos)
        self.assertTrue(open_water(boat.pos))
        w.advance(260)
        self.assertEqual((p.pos,q.pos),(sand.CENTER,other))
        self.assertTrue(w.on_sand(p) and w.on_sand(q))
        self.assertFalse(boat.occupants)
        self.assertFalse(w.command(r,"Einsteigen",boat))
        self.assertFalse(w.command(p,"Holz"))
        self.assertTrue(w.command(p,"Ziel",EAST[0]))
        self.assertTrue(w.command(q,"Heimfahrt"))
        w.advance(430)
        self.assertEqual((p.pos,q.pos),(EAST[0],EAST[0]))
        self.assertEqual(boat.pos,EAST[1])
        self.assertFalse(boat.occupants)

    def test_manuell_anlegen_und_auto_bringen_die_figur_nach_hause(self):
        w,p=self.w,self.p
        p.pos=EAST[0]
        boat=moor(w,p,EAST)
        self.assertTrue(w.command(p,"Einsteigen",boat))
        w.advance(20)
        anchor=sand.BERTHS[4][1]
        self.assertTrue(w.command(p,"Ziel",anchor))
        w.advance(380)
        self.assertEqual(boat.pos,anchor)
        self.assertTrue(w.command(p,"Aussteigen"))
        w.advance(20)
        self.assertTrue(w.on_sand(p))
        self.assertTrue(w.command(p,"Auto"))
        for _ in range(500):
            w.advance(1)
            if p.pos==EAST[0]:
                break
        self.assertEqual(p.pos,EAST[0])
        self.assertFalse(p.aboard or p.forest)
        self.assertEqual(boat.pos,EAST[1])

    def test_fahrt_von_der_waldinsel_und_fussweg_um_die_bucht(self):
        w,p=self.w,self.p
        p.forest=True
        p.pos=WEST_DOCK[0]
        boat=moor(w,p,WEST_DOCK)
        a,b=sand.BERTHS[0][0],sand.BERTHS[3][0]
        self.assertTrue(w.command(p,"Heimfahrt",a))
        w.advance(620)
        self.assertFalse(boat.forest or p.forest or p.aboard)
        self.assertEqual(p.pos,a)
        self.assertTrue(w.command(p,"Ziel",b))
        for _ in range(130):
            w.advance(1)
            self.assertTrue(w.on_sand(p))
        self.assertEqual(p.pos,b)
        self.assertTrue(w.command(p,"Waldinsel"))
        w.advance(680)
        self.assertTrue(p.forest and boat.forest)
        self.assertFalse(p.aboard)


if __name__=="__main__":
    unittest.main()
