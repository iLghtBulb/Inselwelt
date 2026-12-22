"""Todesursache, letzte Tätigkeit, Funde und Bedienung der Kartenansicht."""
import os
import unittest
from unittest.mock import patch

from ausruestung import held
import inventar16 as inv
from regeln import DAY
from simulation import World
from werkstatt import Fence


class AlltagTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p,self.q,self.r=self.w.people
        for p in self.w.people:
            p.manual=True

    def test_tageswechsel_bewahrt_ursache_und_letztes_ziel(self):
        p,q,r=self.w.people
        p.needs.hearts=q.needs.hearts=1
        p.needs.drink("Bach")
        q.needs.eat(3)
        p.go("Holt Holz",(25,41),"Holz")
        q.go("Schläft")
        r.go("Sucht Wasser")
        self.w.time=DAY
        self.w.next_day()
        self.assertEqual([(b.reason,b.last_job) for b in self.w.bodies],[
            ("Hunger","Holt Holz"),("Durst","Schläft"),("Hunger und Durst","Sucht Wasser")])
        self.assertFalse(any(person.mind.deaths for person in self.w.people))

    def test_ursache_wird_nicht_bei_bestattung_ueberschrieben(self):
        w,p,q=self.w,self.p,self.q
        p.go("Sucht Beeren")
        w.death(p,"Wolf")
        w.death(p,"Feuer")
        b,=w.bodies
        q.pos=b.pos
        q.bag["Schaufel"]=1
        w.finish_burial(q,b)
        self.assertEqual((w.graves[0].reason,b.last_job),("Wolf","Sucht Beeren"))
        guard=w.guards[0]
        guard.task="Zum Baum"
        w.guard_death(guard,q)
        self.assertEqual(w.bodies[0].last_job,guard.task)
        self.assertIn(q.name,w.bodies[0].reason)

    def test_fund_bei_automatischer_entscheidung(self):
        w,p,q=self.w,self.p,self.q
        q.pos=p.pos
        q.bag.update(Rucksack=1,Holz=1)
        inv.drop(w,q,"Rucksack")
        inv.limit(w,q)
        q.bag["Eisen"]=1
        inv.limit(w,q,"Holz")
        p.manual=False
        w.decide(p)
        self.assertTrue(held(p,"Rucksack"))
        self.assertEqual(q.staged["Eisen"],1)
        self.assertFalse(p.bag["Eisen"])

    def test_futter_im_gehege_liegen_lassen(self):
        w,p=self.w,self.p
        w.fences.append(Fence(p.pos,8))
        inv._put(w,p,"Futter",1,p.pos)
        inv.scavenge(w,p)
        self.assertEqual(len(w.ground),1)
        w.fences.clear()
        p.bag["Axt"]=1
        inv.scavenge(w,p)
        self.assertTrue(held(p,"Futter"))
        self.assertEqual(p.staged["Axt"],1)

    def test_holen_braucht_weg_und_platz(self):
        w,p=self.w,self.p
        p.pos=(-200,90)
        s=inv._put(w,p,"Spitzhacke",1,(-300,90),3)
        p.bag["Holz"]=1
        self.assertFalse(w.command(p,"Aufheben",s))
        p.bag.clear()
        self.assertTrue(w.command(p,"Aufheben",s))
        self.assertEqual(p.task,"Aufheben")
        self.assertFalse(held(p,"Spitzhacke"))
        w.advance(85)
        self.assertTrue(held(p,"Spitzhacke"))
        self.assertEqual(p.wear["Spitzhacke"],3)
        self.assertFalse(w.ground)

    def test_kein_doppeltes_aufheben(self):
        w,p,q=self.w,self.p,self.q
        p.pos=(-200,90)
        q.pos=(-300,90)
        s=inv._put(w,p,"Gold",1,q.pos)
        self.assertTrue(w.command(p,"Aufheben",s))
        self.assertTrue(w.command(q,"Aufheben",s))
        w.advance(80)
        self.assertEqual((p.bag["Gold"],q.bag["Gold"]),(0,1))
        self.assertFalse(w.ground)


class KartenleistenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env=patch.dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
        env.start()
        cls.addClassCleanup(env.stop)
        import spiel
        cls.spiel=spiel
        spiel.font.cache_clear()
        cls.addClassCleanup(spiel.pg.quit)
        cls.addClassCleanup(spiel.font.cache_clear)

    def test_schiff_vor_bau_geschwindigkeit_und_auswahl(self):
        pg=self.spiel.pg
        for size in ((1050,680),(1360,820),(1920,1080)):
            g=self.spiel.Game(size,338)
            g.draw()
            buttons={a:r for r,a in g.buttons if a is not None}
            self.assertTrue({"Erde","Orte","Haie","Ton","Werkstatt","Schmiede","Wissen",
                             "Aufträge","Dorf & Feld"}.isdisjoint(buttons))
            self.assertEqual(buttons["Schiff"].top,buttons["Werft"].top)
            self.assertGreater(buttons["Schiff"].left,buttons["Werft"].right)
            self.assertGreater(buttons["Inventar"].top,g.screen.height-80)
            for key,rect in buttons.items():
                self.assertTrue(g.screen.get_rect().contains(rect),key)
                self.assertFalse([other for other,r in buttons.items() if key!=other and r.colliderect(rect)],key)
            self.assertFalse(any(isinstance(key,int) for key in buttons))
            field=buttons["Zeitraffer"]
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=field.center))
            g.handle(pg.event.Event(pg.MOUSEMOTION,pos=(field.right,30),buttons=(1,0,0)))
            g.handle(pg.event.Event(pg.MOUSEBUTTONUP,button=1,pos=(field.right,30)))
            self.assertEqual(g.speed,1)
            for key in (pg.K_6,pg.K_0,pg.K_7,pg.K_RETURN):
                g.handle(pg.event.Event(pg.KEYDOWN,key=key))
            self.assertEqual(g.speed,607)
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=buttons["Schiff"].center))
            self.assertEqual(g.dialog,"Schiff")

    def test_vorratsanzeige_laeuft_live_und_laesst_sich_pausieren(self):
        pg=self.spiel.pg
        g=self.spiel.Game((1050,680),338)
        g.world.hausvorrat.update(Holz=20,Stein=30,Schilf=2)
        g.draw()
        g.action("Dorfleben")
        for key in ("Vorräte","Pause","Weiter","Dorf & Feld"):
            g.draw()
            buttons={a:r for r,a in g.buttons if a is not None}
            action="Pause" if key=="Weiter" else key
            rect=buttons[action]
            self.assertTrue(g.screen.get_rect().contains(rect))
            self.assertFalse([other for other,r in buttons.items()
                              if action!=other and r.colliderect(rect)])
            g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=rect.center))
            if key in ("Pause","Weiter"):
                self.assertEqual(g.dialog,"Vorräte")
                start=g.world.time
                g.tick(.1)
                self.assertEqual(g.world.time==start,key=="Pause")
        self.assertEqual(g.dialog,"Dorf & Feld")

    def test_fund_durch_rechtsklick(self):
        pg=self.spiel.pg
        g=self.spiel.Game((1050,680),338)
        p=g.chosen
        p.pos=(-200,90)
        s=inv._put(g.world,p,"Gold",1,(-300,90))
        g.map.zoom=4
        g.map.focus.update(s.pos)
        g.draw()
        g.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=3,pos=g.map.pixel(s.pos)))
        self.assertIs(p.target,s)
        g.world.advance(90)
        self.assertTrue(held(p,"Gold"))

    def test_zuschauerliste_zeigt_ursache_ohne_meldung(self):
        g=self.spiel.Game((1050,680),338)
        w=g.world
        p=g.chosen
        p.go("Bringt Wolle zur Werft")
        w.death(p,"Kälte")
        before=list(w.events),list(w.messages)
        g.draw()
        g.action("Verstorbene")
        with patch.object(self.spiel,"write",wraps=self.spiel.write) as draw:
            g.draw()
        labels=[c.args[1] for c in draw.call_args_list]
        self.assertIn("Kälte",labels)
        self.assertIn("Bringt Wolle zur Werft",labels)
        self.assertEqual(before,(list(w.events),list(w.messages)))
        self.assertFalse(w.pending_reports)

