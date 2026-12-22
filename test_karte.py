"""Gemeinsame Karte, Fahrt, Kampf und Spielmenüs ohne sichtbares Fenster."""
import math
import os
import unittest
from test_boote import moor, pilot
from unittest.mock import patch

from natur import LANDING, global_pos
from regeln import LAND_SPEED
from schiffbruch import SAIL_SPEED
from simulation import World
from waldinsel import DOCK, VILLAGE, VOLCANO


class WegeTests(unittest.TestCase):
    def test_kampf_mit_verschiedenen_zeitschritten(self):
        for schritt in (1, 1/60):
            w=World(338)
            p=w.people[0]
            p.forest=True
            p.pos=DOCK
            p.bag["Eisenschwert"]=1
            self.assertTrue(w.command(p,"Angreifen"))
            gegner=p.target
            while p.task and w.time<500:
                w.advance(schritt)
            self.assertEqual((gegner.hp,p.needs.hearts),(0,1))

    def test_bootsfahrt_ohne_positionssprung_bis_zum_vulkan(self):
        w=World(338)
        p=w.people[0]
        p.pos=LANDING
        ziel=global_pos(VOLCANO,True)
        self.assertFalse(w.command(p,"Ziel",ziel))
        moor(w,p)
        self.assertTrue(w.command(p,"Ziel",ziel))
        vorher=LANDING
        for _ in range(650):
            tempo=SAIL_SPEED if p.aboard else LAND_SPEED
            w.advance(1)
            ort=global_pos(p.pos,p.forest)
            self.assertLessEqual(math.dist(ort,vorher),tempo+1e-5)
            vorher=ort
            if not p.task:
                break
        self.assertEqual(p.pos,VOLCANO)
        self.assertTrue(p.forest)
        self.assertEqual(p.needs.hearts,2)
        self.assertTrue(w.command(p,"Heimfahrt",LANDING))
        w.advance(650)
        self.assertEqual(p.pos,LANDING)
        self.assertFalse(p.forest or p.aboard)

    def test_tiere_fuer_nachwuchs_nicht_doppelt_einplanen(self):
        w=World(338)
        kuehe=[a for a in w.animals if a.species=="Kuh"]
        for a in kuehe[3:]:
            a.alive=False
        a,b,_=w.people
        a.bag["Steinschwert"]=b.bag["Steinschwert"]=1
        self.assertTrue(w.command(a,"Kuh",auto=True))
        self.assertFalse(w.command(b,"Kuh",auto=True))
        self.assertTrue(w.command(b,"Kuh"))


class GrafikTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        cls.env.start()
        import spiel
        cls.spiel=spiel

    @classmethod
    def tearDownClass(cls):
        cls.spiel.pg.quit()
        cls.env.stop()

    def klick(self,g,aktion):
        pg=self.spiel.pg
        ziel=next(r for r,a in g.buttons if a==aktion)
        g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=ziel.center))
        g.draw()

    def test_leiche_per_rechtsklick_auf_beiden_karten(self):
        pg=self.spiel.pg
        for cave in (False,True):
            g=self.spiel.Game((1050,680),338)
            w,cam=g.world,g.map
            p,q=w.people[:2]
            p.pos=q.pos=self.spiel.hoehle.ENTRY if cave else (-210,75)
            p.cave=q.cave=cave
            q.bag["Kohle"]=3
            w.death(q,"Test")
            if cave:
                g.action("Höhlenblick")
            cam.focus.update(p.pos)
            last=0
            for zoom in (1,4,10):
                cam.zoom=zoom
                g.draw()
                (rect,body),=cam.body_boxes
                self.assertGreater(rect.width,last)
                self.assertIs(cam.body_at(rect.center),body)
                last=rect.width
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=3,pos=rect.center))
            self.assertIs(p.target,body)
            g.draw()
            w.advance(6)
            self.assertEqual(p.bag["Kohle"],3)
            self.assertFalse(body.stocked)
            g.draw()
            if cave:
                cam.depth=1
                g.draw()
                self.assertFalse(cam.body_boxes)

    def test_begraben_und_persoenliches_wissen(self):
        pg=self.spiel.pg
        g=self.spiel.Game((1050,680),338)
        w=g.world
        p,q,r=w.people
        for person in w.people:
            person.manual=True
        q.pos=p.pos
        p.bag["Schaufel"]=1
        w.death(q,"Test")
        g.map.focus.update(q.pos)
        g.map.zoom=6
        g.draw()
        pos=g.map.body_boxes[0][0].center
        g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=3,pos=pos))
        self.assertEqual(p.task,"Begraben")
        w.advance(2)
        g.draw()
        self.assertFalse(r.mind.deaths)
        self.klick(g,"Charakter")
        self.klick(g,"Wissen")
        self.klick(g,"Todesfälle")
        self.assertEqual(g.dialog,"Todesfälle")
        self.klick(g,"Wissen")
        self.klick(g,"Zu")
        w.advance(30)
        g.draw()
        self.assertFalse(g.map.body_boxes)
        grave=w.graves[0]
        self.assertEqual(grave.buried_by,p.name)
        self.assertEqual(r.mind.deaths[grave][0],p.name)
        g.mouse=g.map.grave_boxes[0][0].center
        self.assertIs(g.map.grave_at(g.mouse),grave)
        g.draw()

    def test_stilles_rundenende(self):
        g=self.spiel.Game((1050,680),338)
        for p in g.world.people:
            p.manual=True
        g.world.time=self.spiel.DAY-1
        g.tick(1)
        g.draw()
        self.assertTrue(g.world.over)
        self.assertEqual(len(g.world.bodies),3)
        self.assertIsNone(g.dialog)
        self.klick(g,"Neu")
        self.klick(g,"Neustart")
        self.assertFalse(g.world.over or g.world.bodies)

    def test_rucksack_erlaeutert_vier_werte_der_auswahl(self):
        g=self.spiel.Game((1050,680),338)
        g.action("Höhlenblick")
        g.chosen=g.world.people[1]
        # Vier Rohstoffarten belegen zusammen die neun Plätze mit Rucksack.
        g.chosen.bag.update(Rucksack=1,Kohle=2,Eisen=3,Gold=1,Fackel=3)
        for i,label in enumerate(("Kohle","Eisen","Gold","Fackeln")):
            g.mouse=(321+i*63,102)
            with patch.object(self.spiel,"write",wraps=self.spiel.write) as render:
                g.draw()
                texts=[call.args[1] for call in render.call_args_list]
                self.assertIn("Rucksack von Finn",texts)
                self.assertIn(label,texts)
                self.assertIn(str([2,3,1,3][i]),texts)

    def test_licht_am_schacht_ohne_fackel_im_gepaeck(self):
        g=self.spiel.Game((1050,680),338)
        for depth in (0,1):
            g.world.mine.sink(depth,self.spiel.hoehle.ENTRY)
        g.show_floor(2)
        g.mouse=(510,102)
        with patch.object(self.spiel,"write",wraps=self.spiel.write) as render:
            g.draw()
            self.assertIn("Auf Ebene 3 aufgestellt · 1 Fackel",[c.args[1] for c in render.call_args_list])
        self.assertEqual(g.chosen.bag["Fackel"],0)
        g.mouse=g.map.ladders[0][0].center
        with patch.object(self.spiel,"badge",wraps=self.spiel.badge) as hint:
            g.draw()
            self.assertTrue(any("Fackel am Schacht" in c.args[1] for c in hint.call_args_list))

    def test_profil_und_inselrat_beim_nachlesen(self):
        g=self.spiel.Game((1050,680),338)
        w=g.world
        g.draw()
        self.klick(g,"Charakter")
        self.assertEqual(g.dialog,"Charakter")
        self.klick(g,"Inselrat")
        self.assertEqual(g.dialog,"Chat")
        self.assertTrue(g.council_only)
        self.assertFalse(g.chat_messages())
        for i in range(12):
            w.council_say(w.people[i%3],f"Beitrag {i}")
        w.say(w.people[0],"Ein anderes Thema")
        g.draw()
        self.assertEqual(len(g.chat_messages()),12)
        self.klick(g,"Älter")
        message=g.chat_messages()[g.chat_offset]
        w.council_say(w.people[1],"Ein weiterer Beitrag")
        g.draw()
        self.assertIs(g.chat_messages()[g.chat_offset],message)
        self.klick(g,"Neueste")
        self.assertIs(g.council_seen,w.council_messages[0])
        self.klick(g,"Chat")
        self.assertIs(g.chat_messages(),w.messages)

    def test_rechtsklick_auf_ader_und_ihre_beschriftung(self):
        pg=self.spiel.pg
        g=self.spiel.Game((1050,680),338)
        p=g.chosen
        p.cave=p.manual=True
        p.pos=self.spiel.hoehle.ENTRY
        p.bag["Spitzhacke"]=1
        g.action("Höhlenblick")
        g.draw()
        self.klick(g,"Befehl Wand")
        g.world.advance(80)
        g.draw()
        ader=next(n for n in g.world.exposed(0) if n.vein)
        for i in range(3):
            rects=[rect for rect,n in g.map.ore_boxes if n is ader]
            self.assertEqual(len(rects),2)
            box=rects[i%2]
            self.assertTrue(g.map.bounds.contains(box))
            self.assertIs(g.map.ore_at(box.center),ader)
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=3,pos=box.center))
            self.assertIs(p.target,ader)
            g.world.advance(60)
            g.draw()
            self.assertGreater(p.work,0)
            self.assertEqual(p.bag["Kohle"],i)
            g.world.advance(p.work)
            g.draw()
            self.assertEqual((p.bag["Kohle"],ader.remaining),(i+1,2-i))
        self.assertFalse(any(n is ader for _,n in g.map.ore_boxes))

    def test_ebenenwechsel_als_zuschauer_auch_in_pause(self):
        pg=self.spiel.pg
        g=self.spiel.Game((1050,680),338)
        p=g.chosen
        g.paused=True
        g.follow=True
        g.draw()
        start=p.pos,p.cave,p.depth,p.manual,p.task,g.world.time
        self.klick(g,"Höhlenblick")
        for nr in (3,1,2):
            self.klick(g,f"Ebene {nr}")
            self.assertEqual(g.map.depth,nr-1)
            self.assertEqual(g.waiting_for_shaft,nr!=1)
        schacht=(16,103)
        self.assertEqual(g.world.mine.sink(0,schacht),schacht)
        g.draw()
        self.assertFalse(g.waiting_for_shaft)
        self.assertEqual(tuple(g.map.focus),schacht)
        g.world.mine.sink(1,schacht)
        for key,depth in ((pg.K_3,2),(pg.K_KP1,0),(pg.K_2,1)):
            g.handle(pg.event.Event(pg.KEYDOWN,key=key))
            g.tick(.1)
            g.draw()
            self.assertEqual(g.map.depth,depth)
            self.assertTrue(g.map.bounds.collidepoint(g.map.pixel(schacht)))
            self.assertFalse(g.follow)
            self.assertEqual((p.pos,p.cave,p.depth,p.manual,p.task,g.world.time),start)

    def test_leitern_und_schachtbau_mit_maus(self):
        pg=self.spiel.pg
        g=self.spiel.Game((1050,680),338)
        p=g.chosen
        p.cave=p.manual=True
        p.pos=self.spiel.hoehle.ENTRY
        p.bag.update(Spitzhacke=1,Fackel=2)
        g.draw()
        self.klick(g,"Höhlenblick")
        for depth in (1,2):
            self.klick(g,"Befehl Schacht")
            g.world.advance(32)
            g.draw()
            self.assertEqual((p.depth,g.map.depth),(depth,depth))
        self.assertEqual(p.bag["Fackel"],0)
        del p.bag["Spitzhacke"]
        self.klick(g,"Ebene 2")
        self.assertFalse(g.follow)
        self.assertEqual((p.depth,g.map.depth),(2,1))
        self.klick(g,"Befehl Hinauf")
        g.world.advance(1)
        g.draw()
        self.assertEqual((p.depth,g.map.depth),(1,1))
        rects=[rect for rect,_,_ in g.map.ladders]
        self.assertEqual(len(rects),2)
        self.assertFalse(rects[0].colliderect(rects[1]))
        for aktion,depth in (("Hinab",2),("Hinauf",1),("Hinauf",0),("Hinab",1)):
            rect=next(r for r,a,_ in g.map.ladders if a==aktion)
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=3,pos=rect.center))
            g.world.advance(1)
            g.draw()
            self.assertEqual((p.depth,g.map.depth),(depth,depth))
            self.assertTrue(g.follow)

    def test_rechtsklick_waehlt_die_gewollte_leiter(self):
        pg=self.spiel.pg
        g=self.spiel.Game((1050,680),338)
        p=g.chosen
        p.cave=p.manual=True
        p.pos=self.spiel.hoehle.ENTRY
        ziel=(16,103)
        g.world.mine.sink(0,p.pos)
        g.world.mine.sink(0,ziel)
        g.action("Höhlenblick")
        g.draw()
        rect=next(r for r,a,pos in g.map.ladders if pos==ziel)
        self.assertTrue(g.map.bounds.contains(rect))
        g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=3,pos=rect.center))
        g.world.advance(30)
        g.draw()
        self.assertEqual((p.depth,g.map.depth,p.pos),(1,1,ziel))

    def test_beide_inseln_und_menue_im_selben_fenster(self):
        g=self.spiel.Game((1050,680),338)
        p=g.chosen
        p.forest=True
        p.pos=VILLAGE
        p.manual=True
        g.draw()
        self.assertFalse(g.map.cave)
        self.assertEqual({q for x,y,q in g.map.pick_points if g.map.bounds.collidepoint(x,y)},set(g.world.people))
        for ort in (LANDING,global_pos(DOCK,True),global_pos(VOLCANO,True)):
            pixel=g.map.pixel(ort)
            self.assertTrue(g.map.bounds.collidepoint(pixel))
            self.assertLess(math.dist(ort,g.map.meters(pixel)),4)
        g.action("Folgen")
        g.draw()
        self.assertEqual(tuple(g.map.focus),global_pos(VILLAGE,True))
        for dialog in (*self.spiel.TABS, "Hilfe", "Chronik", "Chat"):
            g.action(dialog)
            g.draw()
            self.assertEqual(g.dialog,dialog)
            for box,action in g.buttons:
                self.assertTrue(g.screen.get_rect().contains(box),action)
            if dialog=="Dorf & Feld":
                self.assertTrue({"Befehl "+k for k in self.spiel.HINTS}.issubset({a for r,a in g.buttons}))
        start=g.world.time
        g.tick(.2)
        self.assertGreater(g.world.time,start)
        g.action("Zu")
        g.action("Höhlenblick")
        g.draw()
        self.assertTrue(g.map.cave)
        g.action("Insel")
        g.draw()
        self.assertFalse(g.map.cave)
        self.assertEqual(g.map.zoom,1)


if __name__=="__main__":
    unittest.main()
