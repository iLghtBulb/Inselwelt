"""Unterirdische Gräber sperren nur den sichtbaren Boden der eigenen Ebene."""
from collections import Counter
import unittest

from fundstuecke import Body
from simulation import World
from hoehle import ENTRY, _feld


class MinengrabTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.floor=self.w.mine.floors[0]
        self.p=self.w.people[0]
        self.p.cave=True
        self.p.manual=True
        self.p.pos=(-10,123)
        self.grave=Body("Nika","sky",(0,123),False,Counter(),cave=True,buried_by="Lio")

    def test_umweg_ohne_licht_oder_erz_zu_veraendern(self):
        f=self.floor
        before=f.light,f.cells
        self.w.graves.append(self.grave)
        self.assertFalse(self.w.command(self.p,"Ziel",self.grave.pos))
        end=(10,123)
        self.assertTrue(self.w.command(self.p,"Ziel",end))
        self.assertTrue(self.p.waypoints)
        self.walk(end)
        self.assertEqual((f.light,f.cells),before)

    def walk(self,end):
        for _ in range(50):
            old=self.p.pos
            self.w.move(self.p,.5)
            self.assertFalse(self.floor.grave_blocks(old,self.p.pos))
            if self.p.pos==end:
                break
        self.assertEqual(self.p.pos,end)

    def test_grab_entsteht_erst_waehrend_des_laufens(self):
        end=(10,123)
        self.assertTrue(self.w.command(self.p,"Ziel",end))
        self.assertFalse(self.p.waypoints)
        self.w.graves.append(self.grave)
        self.walk(end)

    def test_andere_ebene_oberflaeche_und_dunkelheit(self):
        grave=self.grave
        self.w.graves.append(grave)
        self.assertTrue(self.w.mine.sink(0,(6,123)))
        below=self.w.mine.floors[1]
        self.assertTrue(below.route((6,123),grave.pos))
        self.assertFalse(self.floor.route((6,123),grave.pos))
        grave.depth=1
        self.assertTrue(self.floor.route((6,123),grave.pos))
        self.assertFalse(below.route((6,123),grave.pos))
        grave.depth=0
        grave.cave=False
        self.assertTrue(self.floor.route((6,123),grave.pos))
        grave.cave=True
        grave.pos=(0,-120)
        self.assertFalse(self.floor.lit(*grave.pos))
        self.assertIs(self.floor._paths(),self.floor._wege)

    def test_zugang_und_ruecktritt_bleiben_frei(self):
        f=self.floor
        self.assertFalse(f.can_bury(ENTRY))
        self.assertTrue(f.can_bury((4,137)))
        self.assertTrue(self.w.mine.sink(0,(6,123)))
        self.assertFalse(f.can_bury((6,123)))
        self.assertFalse(self.w.mine.floors[1].can_bury((6,123)))
        self.w.graves.append(self.grave)
        start=self.grave.pos
        step=f.gravestep(start)
        self.assertIsNotNone(step)
        self.assertEqual(f.route(start,step),[step])
        self.assertTrue(f.route(step,ENTRY))
        self.assertFalse(f.route(step,start))

    def test_engstelle_darf_nicht_zugemauert_werden(self):
        f=self.floor
        gang=bytearray(len(f.cells))
        for x in range(-10,11):
            gang[_feld(x,123)]=1
        f.cells=f._wege=bytes(gang)
        self.assertTrue(f.route((-10,123),(10,123)))
        self.assertFalse(f.can_bury((0,123)))


if __name__=="__main__":
    unittest.main()
