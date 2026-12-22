"""Die Kartendarstellung darf weder Besitz noch Fundorte von Bodenstapeln ändern."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from inventar16 import drop, drop_food, limit, nearby, pickup
import inventargrafik as inv
from simulation import World


class BodenTests(unittest.TestCase):
    def setUp(self):
        self.w=w=World(338)
        self.p,self.q,_=w.people
        self.q.pos=self.p.pos=(61,61)
        self.screen=inv.pg.Surface((210,210))
        self.cam=SimpleNamespace(pixel=lambda pt:pt,bounds=self.screen.get_rect(),
                                 orbit=False,cave=False,icon_scale=.8,depth=0)

    def malen(self):
        with patch.object(inv,"_icon") as draw:
            inv.draw_ground(self.screen,self.cam,self.w)
        return [call.args[1] for call in draw.call_args_list]

    def test_uebersicht_zeigt_koeder_und_manuelles(self):
        p,w=self.p,self.w
        p.bag.update(Axt=1,Holz=6,Samen=1,Leder=1)
        limit(w,p)
        self.assertEqual(self.malen(),[])
        self.assertEqual(len(list(nearby(w,p))),3)
        w.chest.food=1
        self.assertTrue(drop_food(w,p,(110,61)))
        self.assertTrue(drop(w,p,"Axt"))
        self.assertCountEqual(self.malen(),["Axt","Futter"])
        self.assertIn("Axt",inv.ground_hint(self.cam,p.pos))
        self.assertNotIn("Holz",inv.ground_hint(self.cam,p.pos))

    def test_nahansicht_und_taste_erhalten_stapel_und_verschleiss(self):
        p,w=self.p,self.w
        p.bag.update(Axt=1,Holz=6,Samen=1,Leder=1)
        p.wear["Axt"]=4
        limit(w,p)
        self.assertTrue(drop(w,p,"Axt"))
        prev=[(s.name,s.count,s.pos,s.owner,s.wear) for s in w.ground]
        game=SimpleNamespace(world=w,chosen=p,map=self.cam)
        self.assertTrue(inv.action(game,"Inventar Ablagen"))
        self.assertTrue(self.cam.show_ground)
        self.assertEqual(self.malen(),["Axt"])
        self.assertIn("Axt",inv.ground_hint(self.cam,p.pos))
        self.assertIn("6 × Holz",inv.ground_hint(self.cam,p.pos))
        inv.action(game,"Inventar Ablagen")
        self.cam.icon_scale=1.5
        self.assertEqual(self.malen(),["Axt"])
        self.assertIn("6 × Holz",inv.ground_hint(self.cam,p.pos))
        self.assertEqual(prev,[(s.name,s.count,s.pos,s.owner,s.wear) for s in w.ground])
        self.assertTrue(pickup(w,p,w.unowned[0]))
        self.assertEqual(p.wear["Axt"],4)

    def test_verlassene_vorraete_bleiben_beim_tod_ausgeblendet(self):
        p,q,w=self.p,self.q,self.w
        p.bag["Leder"]=6
        limit(w,p)
        w.death(p,"Test")
        self.assertEqual(self.malen(),[])
        self.assertEqual(w.unowned[0].count,5)
        self.assertTrue(pickup(w,q,w.unowned[0]))
        self.assertTrue(drop(w,q,"Leder"))
        self.assertEqual(self.malen(),["Leder"])
        self.assertIn("5 × Leder",inv.ground_hint(self.cam,q.pos))

    def test_gruppen_ueber_zellgrenzen_und_entfernte_fundorte(self):
        p,w=self.p,self.w
        self.cam.show_ground=True
        for x in (65,67,140):
            p.pos=x,61
            p.bag["Stein"]+=3
            limit(w,p)
        self.assertEqual(len(self.malen()),2)
        self.assertIn("5 × Stein",inv.ground_hint(self.cam,(65,61)))
        self.assertIn("3 × Stein",inv.ground_hint(self.cam,(140,61)))
        self.assertIsNone(inv.ground_hint(self.cam,(104,61)))
        self.assertEqual(len(list(nearby(w,p))),1)
        self.cam.orbit=True
        self.assertIsNone(inv.ground_hint(self.cam,(140,61)))

    def test_mine_nur_beleuchtet_und_auf_richtiger_ebene(self):
        p,w=self.p,self.w
        p.cave=True
        p.bag["Stein"]=4
        limit(w,p)
        self.assertEqual(self.malen(),[])
        self.cam.cave=True
        with patch.object(w.mine.floors[0],"lit",return_value=False):
            self.assertEqual(self.malen(),[])
        with patch.object(w.mine.floors[0],"lit",return_value=True):
            self.assertEqual(self.malen(),["Stein"])
            self.cam.depth=1
            self.assertEqual(self.malen(),[])


if __name__=="__main__":
    unittest.main()
