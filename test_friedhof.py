"""Leichentransport, persönliche Grabwahl und reservierte Friedhofswege."""
import math
import unittest

import hoehle
import wege
from friedhof import choose_plot
from fundstuecke import REPORT_DELAY
from insel import water
from regeln import DAY, LAND_SPEED
from simulation import World, Explorer
from werkstatt import House


class FriedhofTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.a,self.p,self.q=self.w.people
        for p in self.w.people:
            p.needs.eat(3)
            p.needs.drink("Bach")
            p.manual=True
        self.p.pos=self.a.pos
        self.p.bag["Schaufel"]=1

    def kill(self):
        self.w.death(self.a,"Test")
        return self.w.bodies[-1]

    def test_tragen_keine_ferne_oder_doppelte_aufnahme_kein_beuteverlust(self):
        w,p,q=self.w,self.p,self.q
        self.a.bag.update(Gold=4,Eisenaxt=1)
        self.a.wear["Eisenaxt"]=7
        self.a.cargo="Fisch"
        body=self.kill()
        p.pos=(-198,75)
        self.assertTrue(w.command(p,"Tragen",body))
        self.assertFalse(w.command(q,"Tragen",body))
        w.advance(.75)
        self.assertIsNone(p.carrying)
        self.assertEqual(body.pos,(-218,75))
        w.advance(.25)
        self.assertIs(p.carrying,body)
        self.assertIs(body.carrier,p)
        self.assertFalse(w.command(q,"Durchsuchen",body))
        self.assertFalse(w.command(q,"Begraben",body))
        self.assertTrue(w.command(p,"Ziel",(-188,75)))
        for _ in range(16):
            before=body.pos
            w.advance(1)
            self.assertEqual(body.pos,p.pos)
            self.assertLessEqual(math.dist(before,body.pos),LAND_SPEED+1e-5)
        self.assertEqual(body.pos,(-188,75))
        self.assertEqual(body.bag["Gold"],4)
        self.assertTrue(w.command(p,"Ablegen"))
        self.assertIsNone(body.carrier)
        self.assertIsNone(p.carrying)
        self.assertTrue(w.command(p,"Begraben",body))
        w.advance(32)
        self.assertIn(body,w.graves)
        self.assertNotIn(body,w.unclaimed)
        self.assertEqual((p.bag["Gold"],p.wear["Eisenaxt"],p.cargo),(4,7,"Fisch"))

    def test_zwei_tote_nach_tod_des_traegers(self):
        w,p,q=self.w,self.p,self.q
        self.a.bag["Eisen"]=3
        body=self.kill()
        p.bag.clear()
        self.assertTrue(w.command(p,"Tragen",body))
        w.advance(1)
        self.assertFalse(w.command(p,"Begraben"))
        self.assertTrue(w.command(p,"Ziel",(-168,75)))
        w.advance(5)
        self.assertNotEqual(body.pos,self.a.pos)
        w.death(p,"Test")
        self.assertEqual(len(w.bodies),2)
        self.assertIsNone(body.carrier)
        self.assertIsNone(p.carrying)
        self.assertEqual(w.bodies[0].pos,w.bodies[1].pos)
        self.assertEqual(body.pos,p.pos)
        self.assertFalse(q.mind.deaths)
        q.pos=p.pos
        self.assertTrue(w.command(q,"Durchsuchen",body))
        w.advance(6)
        self.assertEqual(q.bag["Eisen"],3)

    def test_wahl_neben_dorf_keine_meldung_vor_dem_fundbericht(self):
        w,p=self.w,self.p
        w.houses.extend((House(self.a.pos,self.a.name,0),House((-340,75),p.name,0)))
        self.a.inside=w.houses[0]
        body=self.kill()
        before=list(w.messages)
        self.assertFalse(w.command(p,"Begraben",body))
        p.manual=False
        w.advance(1)
        self.assertIs(p.carrying,body)
        site,=w.cemeteries
        self.assertNotEqual(body.plot,body.pos)
        self.assertIn(body.plot,site.plots)
        self.assertEqual(len(site.plots),12)
        self.assertEqual(len(site.paths),4)
        self.assertTrue(all(wege.free_position(w,pt,clearance=6) for pt in site.plots))
        self.assertTrue(all(math.dist(h.pos,pt)>35 for pt in site.plots for h in w.houses))
        w.advance(REPORT_DELAY-1)
        self.assertEqual(before,list(w.messages))
        self.assertFalse(self.q.mind.deaths)
        w.advance(1)
        self.assertEqual(body.reported_by,p.name)
        self.assertIn("Friedhof",w.messages[0][-1])
        self.assertIn("gefunden",w.messages[1][-1])
        self.assertEqual(self.q.mind.deaths[body][2],"auf der Wiese")
        for _ in range(300):
            w.advance(1)
            if body.buried_by:
                break
            self.assertEqual(body.pos,p.pos)
        self.assertIn(body,w.graves)
        self.assertEqual(body.pos,body.plot)
        w.advance(8)
        self.assertTrue(wege.free_position(w,p.pos))
        self.assertNotEqual(body.pos,p.pos)

    def test_zwei_gleichzeitige_bestattungen_keine_doppelte_belegung(self):
        w,p,q=self.w,self.p,self.q
        q.pos=p.pos
        q.bag["Schaufel"]=1
        self.kill()
        w.death(Explorer("Levi","sky","#72cafa",p.pos),"Test")
        for person,body in zip((p,q),w.bodies):
            self.assertTrue(w.command(person,"Friedhof",body))
        w.advance(1)
        self.assertEqual(len(w.cemeteries),1)
        self.assertNotEqual(w.bodies[0].plot,w.bodies[1].plot)
        w.advance(180)
        self.assertEqual(len(w.graves),2)
        a,b=w.graves
        self.assertGreater(math.dist(a.pos,b.pos),15)
        self.assertTrue(all(body.pos in w.cemeteries[0].plots for body in w.graves))
        self.assertFalse(wege.free_position(w,a.pos))
        self.assertTrue(wege.free_position(w,w.cemeteries[0].center))

    def test_persoenlichkeit_beeinflusst_den_ort(self):
        w=self.w
        locations=[]
        # Am westlichen Bachufer gibt es zwei ähnlich nahe Lichtungen.
        for person in (self.p,self.q):
            person.pos=(100,170)
            w.cemeteries.clear()
            site,plot,_=choose_plot(w,person)
            self.assertIn(plot,site.plots)
            locations.append(plot)
        def wet(plot):
            return any(water(100+(plot[0]-100)*i/20,170+(plot[1]-170)*i/20) for i in range(1,20))
        self.assertFalse(wet(locations[0]))  # Finn ist vorsichtig.
        self.assertTrue(wet(locations[1]))   # Lio bevorzugt die Aussicht.

    def test_hoehle_bleibt_auf_derselben_ebene_und_im_licht(self):
        w,p=self.w,self.p
        self.a.cave=p.cave=True
        self.a.pos=p.pos=hoehle.ENTRY
        body=self.kill()
        self.assertTrue(w.command(p,"Tragen",body))
        w.advance(1)
        self.assertIs(p.carrying,body)
        self.assertFalse(w.command(p,"Ziel",(0,-160)))
        self.assertFalse(w.command(p,"Verlassen"))
        self.assertTrue(w.command(p,"Ziel",(0,127)))
        w.advance(10)
        self.assertEqual(body.pos,(0,127))
        self.assertTrue(w.command(p,"Begraben"))
        w.advance(32)
        self.assertIn(body,w.graves)
        self.assertTrue(body.cave)
        self.assertFalse(w.cemeteries)

    def test_am_minenzugang_bleibt_der_ausgang_frei(self):
        w,p=self.w,self.p
        p.cave=self.a.cave=True
        p.pos=self.a.pos=hoehle.ENTRY
        body=self.kill()
        self.assertTrue(w.command(p,"Begraben",body))
        w.advance(31)
        self.assertIn(body,w.graves)
        self.assertTrue(3<=math.dist(hoehle.ENTRY,body.pos)<=4)
        floor=w.mine.floors[0]
        self.assertTrue(floor.route((0,127),hoehle.ENTRY))
        self.assertFalse(floor.route(hoehle.ENTRY,body.pos))

    def test_waldinsel_und_bewegung_ueber_tagesgrenze(self):
        w,p=self.w,self.p
        p.forest=self.a.forest=True
        p.pos=self.a.pos=(-120,-30)
        body=self.kill()
        self.assertTrue(w.command(p,"Tragen",body))
        w.advance(1)
        self.assertTrue(w.command(p,"Ziel",(-160,-35)))
        w.time=DAY-1
        w.advance(30)
        self.assertTrue(body.forest)
        self.assertEqual(body.pos,(-160,-35))
        self.assertTrue(w.command(p,"Friedhof"))
        w.advance(300)
        self.assertIn(body,w.graves)
        self.assertTrue(w.cemeteries[0].forest)


if __name__=="__main__":
    unittest.main()
