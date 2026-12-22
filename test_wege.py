"""Kollisionen, erreichbar bleibende Arbeitsplätze und freie Bauflächen."""
from collections import Counter
import math
import unittest

from boote import PORTS
from friedhof import Cemetery
from fundstuecke import Body
from regeln import LAND_SPEED
from simulation import World
from werkstatt import House, Node
import wege


class WegeTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p=self.w.people[0]
        for p in self.w.people:
            p.manual=True
        self.w.nodes.clear()
        self.w.forest_nodes.clear()

    def laufen(self,start,ziel,auftrag="Ziel",dt=1):
        w,p=self.w,self.p
        p.pos=start
        self.assertTrue(w.command(p,auftrag,ziel))
        for _ in range(math.ceil(240/dt)):
            if p.goal is None:
                break
            vorher=p.pos
            w.move(p,dt)
            self.assertLessEqual(math.dist(vorher,p.pos),LAND_SPEED*dt+1e-8)
            self.assertTrue(wege.free_position(w,p.pos,p.forest),p.pos)
            self.assertFalse(any(box.crosses(vorher,p.pos) for box in wege.obstacles(w,p.forest)))
        self.assertIsNone(p.goal)
        self.assertNotEqual(p.job,"Weg versperrt")
        return p.pos

    def test_haus_umgehen_und_von_hinten_zur_tuer(self):
        h=House((0,0),"Mira",0,False)
        self.w.houses.append(h)
        for dt in (1,1/30,8):
            self.assertEqual(self.laufen((-85,-15),(74,-15),dt=dt),(74,-15))
        self.assertEqual(self.laufen((0,-80),None,"Wohnen"),h.pos)
        self.assertIs(self.p.inside,h)
        self.assertTrue(h.opened)
        self.assertEqual(self.laufen(h.pos,(0,-80)),(0,-80))
        self.assertIsNone(self.p.inside)
        self.assertEqual(self.laufen((-80,-14),None,"Tür"),h.pos)
        self.assertFalse(h.opened)

    def test_blockiertes_ziel_neben_dem_neuen_grab(self):
        w=self.w
        self.assertTrue(wege.free_position(w,(0,0)))
        w.graves.append(Body("Nika","sun",(0,0),False,Counter()))
        self.assertFalse(wege.free_position(w,(0,0)))
        self.assertTrue(wege.free_position(w,(0,0),True))
        stand=self.laufen((-50,0),(0,0))
        self.assertLessEqual(math.dist(stand,(0,0)),5)
        self.assertEqual(self.laufen((-50,0),(50,0)),(50,0))
        self.assertLessEqual(math.dist(wege.near_free(w,(0,0)),(0,0)),4)

    def test_fund_hinter_einem_grab_bleibt_erreichbar(self):
        w,p=self.w,self.p
        w.graves.append(Body("Nika","sun",(0,0),False,Counter()))
        body=Body("Sami","sun",(30,0),False,Counter(Holz=4))
        w.leave_body(body)
        self.assertEqual(self.laufen((-30,0),body,"Durchsuchen"),body.pos)
        w.advance(4)
        self.assertEqual(p.bag["Holz"],4)

    def test_dicht_stehende_baeume_und_faellen_am_stammfuss(self):
        w,p=self.w,self.p
        w.nodes.extend([Node((0,0),"tree1",1),Node((5,2),"tree2",1)])
        self.assertEqual(self.laufen((-80,-4),(80,-4)),(80,-4))
        w.nodes.pop()
        self.assertEqual(self.laufen((0,-60),None,"Holz"),(0,0))
        self.assertFalse(wege.free_position(w,(0,-3)))
        w.advance(16)
        self.assertTrue(w.nodes[0].depleted)
        self.assertTrue(wege.free_position(w,(0,-3)))
        self.assertIn(p.bag["Holz"],range(4,8))

    def test_zelte_und_waldinselbaeume_auch_fuer_wachen(self):
        w,p=self.w,self.p
        p.forest=True
        w.forest_nodes.append(Node((-75,46),"tree1",1))
        self.assertEqual(self.laufen((-160,42),(-50,42)),(-50,42))
        guard=w.guards[0]
        guard.pos,guard.goal=(-160,42),(-50,42)
        for _ in range(120):
            if guard.goal is None:
                break
            guard.walk(1,w)
            self.assertTrue(wege.free_position(w,guard.pos,True))
        self.assertEqual(guard.pos,(-50,42))

    def test_hausbau_haelt_stege_friedhof_und_andere_bauten_frei(self):
        w,p=self.w,self.p
        p.bag.update(Holz=20,Stein=30,Schilf=2)
        w.cemeteries.append(Cemetery((0,0)))
        w.wells.append((-200,0))
        for ort in [*(shore for shore,_ in PORTS[False]),(0,0),(-200,0)]:
            p.pos=ort
            self.assertFalse(w.command(p,"Haus"),ort)
            self.assertEqual(p.bag["Holz"],20)
        self.assertTrue(wege.free_position(w,(0,0)))  # Die Wege bleiben begehbar.
        p.pos=(-300,0)
        self.assertTrue(w.command(p,"Haus"))
        w.move(p,0)
        self.assertEqual(w.houses[0].pos,p.pos)
