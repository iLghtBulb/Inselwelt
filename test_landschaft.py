"""Standorte, nächtliche Streifzüge und die Ansicht über Wasser."""
import math
import os
import unittest
from unittest.mock import patch

from friedhof import _open
from insel import RADIUS, terrain
from regeln import DAY, NIGHT
from simulation import World, Animal
from tierwege import between
import waldinsel
import wege
from werkstatt import House, Node


class LandschaftTests(unittest.TestCase):
    def test_geysir_auf_eigener_lichtung_und_friedhof_auf_ebenem_boden(self):
        w=World(338)
        self.assertTrue(waldinsel.land(*waldinsel.GEYSER))
        self.assertGreater(math.dist(waldinsel.GEYSER,waldinsel.VOLCANO),700)
        self.assertFalse(waldinsel.mountainside(*waldinsel.GEYSER,60))
        self.assertEqual(len(w.forest_nodes),225)
        self.assertFalse(_open(w,(-36,-115),True))
        self.assertTrue(_open(w,waldinsel.GLADE,True))

    def test_schmiede_und_haus_lassen_die_tuer_frei(self):
        w=World(338)
        w.nodes.clear()
        w.houses.append(House((-300,0),"Mira",0))
        self.assertFalse(wege.buildable(w,(-300,35),"Schmiede"))
        self.assertFalse(wege.buildable(w,(-300,-43),"Schmiede"))
        pt=wege.building_site(w,(-300,35),"Schmiede",True)
        self.assertIsNotNone(pt)
        self.assertGreater(math.dist(pt,(-300,0)),57)

    def test_ausgewachsener_baum_veraendert_nur_die_eigene_herde(self):
        w=World(338)
        old=w.animals[0].trail
        pt=between(old.points[0],old.points[1],.5)
        tree=Node(pt,"sapling",.85,matures=w.time)
        w.growing.append(tree)
        w.nodes.append(tree)
        w.nature_tick()
        trunk,=w.new_trunks
        self.assertTrue(trunk.crosses(old.points[0],old.points[1]))
        route=w.animals[0].trail
        self.assertFalse(any(trunk.crosses(a,b) for a,b in zip(route.points,route.points[1:])))
        self.assertIs(World(338).animals[0].trail,old)

    def test_woelfe_verlassen_gelegentlich_den_wald_und_kehren_zurueck(self):
        w=World(338)
        w.people=[]
        w.animals=[]
        nights=[]
        for d in range(5):
            w.time=(d+1)*DAY-NIGHT
            scouts=set()
            for _ in range(NIGHT):
                w.wolf_tick(1,True)
                for wolf in w.wolves:
                    self.assertTrue(wege.free_position(w,wolf.pos))
                    if terrain(*wolf.pos)!="Wald":
                        self.assertIn(terrain(*wolf.pos),("Grasland","Wiese"))
                        scouts.add(wolf)
                w.time+=1
            self.assertTrue(all(terrain(*wolf.pos)=="Wald" for wolf in w.wolves))
            self.assertLessEqual(len(scouts),1)
            nights.append(bool(scouts))
        self.assertIn(True,nights)
        self.assertIn(False,nights)


class KartenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        env.start()
        cls.addClassCleanup(env.stop)
        import spiel
        cls.gfx=spiel
        spiel.font.cache_clear()
        cls.addClassCleanup(spiel.pg.quit)
        cls.addClassCleanup(spiel.font.cache_clear)

    def setUp(self):
        self.game=self.gfx.Game((1050,680),338)
        self.w=self.game.world
        self.cam=self.game.map

    def test_verdeckung_am_stamm_haengt_vom_bodenpunkt_ab(self):
        g,cam=self.game,self.cam
        pg=self.gfx.pg
        trunk=pg.Surface((12,12))
        trunk.fill("green")
        cow=pg.Surface((12,12))
        cow.fill("brown")
        rect=trunk.get_rect(center=(340,300))
        for y,expected in [(100,"green"),(130,"brown")]:
            cam._place(120,trunk,rect,True)
            cam._place(y,cow,rect)
            cam._paint_scene(g.screen,None)
            self.assertEqual(g.screen.get_at(rect.center),pg.Color(expected))

    def test_nur_bei_sprung_oder_angriff_sichtbar(self):
        g,cam,w=self.game,self.cam,self.w
        with patch.object(cam,"breach",wraps=cam.breach) as visible:
            g.draw()
            visible.assert_not_called()
            g.anim=3.1
            g.draw()
            self.assertEqual(visible.call_args.args[3],"fish")
            visible.reset_mock()
            g.anim=5
            p=g.chosen
            p.pos=RADIUS+29,0
            cam.focus.update(p.pos)
            w.command(p,"Ziel",(RADIUS+35,0))
            with patch.object(w.random,"random",return_value=.1):
                w.move(p,2)
            g.draw()
            self.assertEqual(visible.call_args.args[3],"shark")
            g.anim+=2
            visible.reset_mock()
            g.draw()
            visible.assert_not_called()

    def test_pferd_anzeigen_reiten_und_absteigen(self):
        g,cam,w=self.game,self.cam,self.w
        for p in w.people:
            p.manual=True
        p=g.chosen
        horse=Animal("Pferd",p.pos,1)
        w.animals=[horse]
        p.bag["Sattel"]=1
        g.draw()
        pg=self.gfx.pg
        def button(name):
            r=next(r for r,action in g.buttons if action==name)
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=r.center))
            g.draw()
        button("Tier Pferd")
        self.assertGreater(cam.zoom,1)
        box,a=cam.horse_boxes[0]
        self.assertIs(a,horse)
        g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=3,pos=box.center))
        g.tick(1)
        g.draw()
        self.assertIs(p.horse,horse)
        self.assertFalse(cam.horse_boxes)
        button("Befehl Absteigen")
        self.assertIsNone(p.horse)
        self.assertTrue(horse.saddled)
        button("Charakter")
        button("Aufträge")
        for action in ("Befehl Aufsteigen","Befehl Sattel","Befehl Pferd","Befehl Wolf"):
            rect=next(r for r,key in g.buttons if key==action)
            self.assertTrue(g.screen.get_rect().contains(rect))
            self.assertEqual([key for r,key in g.buttons if r.collidepoint(rect.center)],[action])
