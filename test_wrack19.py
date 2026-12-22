"""Hin- und Rückfahrt zum Klippenriff inklusive Versorgung an Land."""
import unittest

from boote import COVE, EAST
from regeln import DAY
from simulation import World
from test_boote import moor
from test_wrack import prepare


class WrackfahrtTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        p=self.p=prepare(w)
        w.time=DAY-250
        w.wreck_until=w.time+2*DAY
        w.chest_pos=(0,120)
        w.chest.food=30
        p.pos=EAST[0]
        self.east=moor(w,p,EAST)

    def test_vor_ablauf_des_wracks_nur_mit_handauftrag(self):
        w,p=self.w,self.p
        w.wreck_until=w.time+50
        p.manual=False
        self.assertFalse(w.salvage_plan(p))
        self.assertIsNone(w.salvager())
        self.assertTrue(w.command(p,"Wrack"))
        w.advance(25)
        self.assertEqual(p.task,"Wrack")
        self.assertIs(p.boat,self.east)

    def test_waehlt_kuerzere_gesamtreise_trotz_weiterem_fussweg(self):
        w,p=self.w,self.p
        cove=moor(w,p,COVE)
        w.time=DAY-700
        p.manual=False
        self.assertTrue(w.salvage_plan(p))
        self.assertIs(p.target.boat,cove)

    def test_verzoegerter_weg_erneut_am_steg_geprueft(self):
        w,p=self.w,self.p
        w.time=130
        p.manual=False
        self.assertTrue(w.salvage_plan(p))
        w.time=w.wreck_until-50
        w.advance(30)
        self.assertFalse(p.aboard)
        self.assertIsNone(w.salvager())
        self.assertTrue(w.wreck.cargo)
        self.assertTrue(any("Rückweg" in line for _,line in w.events))
