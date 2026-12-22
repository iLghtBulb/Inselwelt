"""Getrennte Einwohner- und Zuschauerlisten, unabhängig vom persönlichen Wissen."""
from collections import Counter
import os
import unittest
from unittest.mock import patch

from fundstuecke import Body
from regeln import DAY, DAWN
from simulation import Explorer


class VerzeichnisTests(unittest.TestCase):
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

    def setUp(self):
        self.game=self.spiel.Game((1050,680),338)
        self.w=self.game.world
        self.game.draw()

    def button(self,action):
        return next(r for r,cmd in self.game.buttons if cmd==action)

    def click(self,action):
        pg=self.spiel.pg
        button=self.button(action)
        self.assertTrue(self.game.screen.get_rect().contains(button))
        self.game.handle(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=button.center))
        self.game.draw()

    def labels(self):
        with patch.object(self.spiel,"write",wraps=self.spiel.write) as draw:
            self.game.popup()
        return [call.args[1] for call in draw.call_args_list]

    def more(self,count):
        extra=[Explorer(f"Kaya{i}","fox","#ff8c71",(-220,75)) for i in range(count)]
        self.w.people.extend(extra)
        return extra

    def cards(self):
        return [cmd for _,cmd in self.game.buttons if isinstance(cmd,Explorer)]

    def test_nur_lebende_und_keine_leere_seite_nach_tod(self):
        g,w=self.game,self.w
        self.more(6)
        original=w.people[:]
        w.death(g.chosen,"Test")
        w.death(w.people[4],"Test")
        g.draw()
        active=[p for p in w.people if p.needs.alive]
        self.assertIs(g.chosen,active[0])
        self.assertEqual(g.roster(),active)
        self.assertEqual(w.people,original)
        visible=self.cards()
        self.click("Vor")
        visible+=self.cards()
        self.click("Vor")
        visible+=self.cards()
        self.assertEqual(visible,active)
        self.click(active[-1])
        w.death(active[-1],"Test")
        g.draw()
        self.assertEqual(self.cards(),active[3:6])
        self.assertIn(g.chosen,self.cards())
        self.click("Zurück")
        self.assertEqual(self.cards(),active[:3])

    def test_nur_zuschauer_kennen_die_echte_todeszeit(self):
        g,w=self.game,self.w
        p,q,r=w.people
        when=(3*365+365)*DAY+DAWN
        w.time=when
        w.death(q,"Absturz")
        body=w.bodies[0]
        self.assertEqual(body.died_at,when)
        w.time+=2*DAY
        before=list(w.messages),list(w.events)
        g.draw()
        self.assertGreater(self.button("Verstorbene").left,g.map.bounds.right)
        self.click("Verstorbene")
        lines=self.labels()
        for text in (q.name,"Jahr 4 · Tag 366","07:00 Uhr","Nicht gefunden"):
            self.assertIn(text,lines)
        self.click("Zu")
        self.assertEqual((list(w.messages),list(w.events)),before)
        self.assertFalse(w.pending_reports or p.mind.deaths or r.mind.deaths)
        self.click("Charakter")
        self.click("Wissen")
        self.click("Todesfälle")
        self.assertTrue(any("keinem Todesfall" in s for s in self.labels()))
        self.click("Zu")
        p.pos=body.pos
        self.assertTrue(w.discover(p,body))
        self.assertFalse(body.reported_by)
        self.click("Verstorbene")
        self.assertIn("Gefunden",self.labels())
        self.assertIn("von "+p.name,self.labels())
        self.click("Zu")
        p.bag["Schaufel"]=1
        w.finish_burial(p,body)
        self.assertFalse(w.bodies)
        self.click("Verstorbene")
        lines=self.labels()
        self.assertEqual(lines.count(q.name),1)
        self.assertIn("Begraben",lines)
        self.assertIn("Jahr 4 · Tag 366",lines)
        self.assertFalse(r.mind.deaths)
        self.assertEqual(body.died_at,when)

    def test_blaettern_und_unbekannter_zeitpunkt(self):
        g,w=self.game,self.w
        self.click("Verstorbene")
        self.assertIn("Bisher ist niemand gestorben.",self.labels())
        self.click("Zu")
        w.bodies.append(Body("Nika","sky",(0,0),False,Counter()))
        for person in self.more(6):
            w.time+=DAY
            w.death(person,"Test")
        w.time+=40
        w.guard_death(w.guards[0])
        self.assertEqual(w.bodies[-1].died_at,w.time)
        g.draw()
        self.click("Verstorbene")
        self.assertIn("Barbar",self.labels())
        self.assertNotIn("Nika",self.labels())
        self.click("Tote älter")
        self.assertIn("Nika",self.labels())
        self.assertIn("Unbekannt",self.labels())
        self.assertNotIn("Barbar",self.labels())
        self.click("Tote neuer")
        self.assertEqual(g.dead_page,0)

    def test_ohne_lebende_bleibt_die_liste_erreichbar(self):
        for p in self.w.people:
            self.w.death(p,"Test")
        self.game.draw()
        self.assertFalse(self.cards())
        self.click("Verstorbene")
        self.assertIn("Verstorbene · 3",self.labels())
        self.click("Zu")
        newcomer=self.more(1)[0]
        self.game.draw()
        self.assertIs(self.game.chosen,newcomer)
        self.assertEqual(self.cards(),[newcomer])


if __name__=="__main__":
    unittest.main()
