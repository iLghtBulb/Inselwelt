"""Stümpfe verschwinden sieben Spieltage nach dem Fällen oder beim Nachpflanzen."""
import math
import unittest
from unittest.mock import call, patch

from regeln import DAY
from simulation import World
from waldinsel import DOCK
from werkstatt import Node


class BaumstumpfTests(unittest.TestCase):
    def einzelbaum(self,waldinsel=False):
        w=World(338)
        w.guards.clear()
        w.weather_until=math.inf
        for person in w.people:
            person.manual=True
        p=w.people[0]
        p.forest=waldinsel
        p.pos=DOCK if waldinsel else (-510,100)
        baum=Node(p.pos,"tree1",1)
        w.nodes[:]=[] if waldinsel else [baum]
        w.forest_nodes[:]=[baum] if waldinsel else []
        return w,p,baum

    def faellen(self,w,p,baum,dauer=16):
        self.assertTrue(w.command(p,"Holz"))
        self.assertIs(p.target,baum)
        w.move(p,0)
        self.assertEqual(p.work,dauer)
        w.advance(dauer-.25)
        self.assertFalse(baum.depleted or baum.stump_until)
        w.advance(.25)
        self.assertTrue(baum.depleted)
        self.assertEqual(baum.stump_until,w.time+7*DAY)

    def test_sieben_tage_ab_faellzeit_auf_beiden_inseln(self):
        for insel in (False,True):
            for werkzeug,dauer in ((None,16),("Axt",5),("Eisenaxt",2)):
                with self.subTest(waldinsel=insel,werkzeug=werkzeug):
                    w,p,baum=self.einzelbaum(insel)
                    if werkzeug:
                        p.bag[werkzeug]=1
                    self.faellen(w,p,baum,dauer)
                    bestand=p.bag.copy()
                    revision=w.revision
                    w.time+=7*DAY-.5
                    w.advance(.25)
                    self.assertGreater(baum.stump_until,w.time)
                    self.assertEqual(w.revision,revision)
                    w.advance(.25)
                    self.assertFalse(baum.stump_until or w.stumps)
                    self.assertTrue(baum.depleted)
                    self.assertFalse(w.command(p,"Holz"))
                    self.assertEqual(p.bag,bestand)
                    self.assertTrue(w.can_plant(p))
                    self.assertEqual(w.revision,revision+1)

    def test_nachpflanzen_vor_und_nach_ablauf_und_erneutes_faellen(self):
        for insel in (False,True):
            for warten in (False,True):
                with self.subTest(waldinsel=insel,warten=warten):
                    w,p,baum=self.einzelbaum(insel)
                    self.faellen(w,p,baum)
                    frist=baum.stump_until
                    if warten:
                        w.time=frist-1
                        w.advance(1)
                    self.assertTrue(w.command(p,"Pflanzen"))
                    w.move(p,0)
                    w.advance(15)
                    neu,=w.growing
                    self.assertEqual(neu.pos,baum.pos)
                    self.assertFalse(baum.stump_until)
                    revision=w.revision
                    w.time=max(w.time,frist)
                    w.advance(1)
                    self.assertEqual(w.revision,revision)
                    self.assertFalse(w.stumps)
                    self.assertEqual(neu.kind,"Setzling")
                    self.assertFalse(w.command(p,"Holz"))
                    w.time=neu.matures-1
                    w.advance(1)
                    self.assertEqual(neu.kind,"Holz")
                    self.faellen(w,p,neu)
                    self.assertEqual(p.bag["Samen"],1)

    def test_barbaren_hinterlassen_nur_voruebergehend_einen_stumpf(self):
        w=World(338)
        for p in w.people:
            p.manual=True
        for _ in range(1200):
            w.advance(1)
            if w.stumps:
                break
        baum=w.stumps[0]
        self.assertIn(baum,w.forest_nodes)
        self.assertEqual(baum.stump_until,w.time+7*DAY)
        w.time=baum.stump_until
        w.nature_tick()
        self.assertTrue(baum.depleted)
        self.assertFalse(baum.stump_until)

    def test_blitzschlag_hinterlaesst_keine_neuen_rohstoffe(self):
        for insel in (False,True):
            w,p,baum=self.einzelbaum(insel)
            with patch.object(w.random,"random",return_value=0):
                w.lightning()
            self.assertTrue(w.fires)
            self.assertEqual(baum.stump_until,w.time+7*DAY)
            w.advance(75)
            self.assertFalse(w.fires)
            self.assertTrue(baum.stump_until)
            w.time=baum.stump_until-1
            w.advance(1)
            self.assertFalse(baum.stump_until or p.bag["Samen"] or p.bag["Holz"])

    def test_karte_zeichnet_nur_bis_zum_ablauf_und_nutzt_zwischenspeicher(self):
        import karte
        for insel in (False,True):
            w,p,baum=self.einzelbaum(insel)
            self.faellen(w,p,baum)
            karte_ausgabe=karte.Map()
            karte_ausgabe.forest=insel
            screen=karte.pg.Surface(karte_ausgabe.bounds.size)
            bild=karte.pg.Surface((32,32))
            with patch.object(karte,"sprite",return_value=bild) as zeichnen:
                karte_ausgabe.draw_base(screen,w)
                self.assertIn(call("stump"),zeichnen.call_args_list)
                zeichnen.reset_mock()
                with patch.object(w,"nature_tick",wraps=w.nature_tick) as tick:
                    w.advance(60)
                    tick.assert_not_called()
                karte_ausgabe.draw_base(screen,w)
                zeichnen.assert_not_called()
                w.time=baum.stump_until-1
                w.advance(1)
                karte_ausgabe.draw_base(screen,w)
                zeichnen.assert_called()
                self.assertNotIn(call("stump"),zeichnen.call_args_list)
