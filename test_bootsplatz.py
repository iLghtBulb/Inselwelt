"""Individuelle Bauplätze, freie Anfahrt und reservierte Rückkehrplätze."""
from collections import Counter
import math
import unittest

import wege
from boote import COVE, EAST, LAKE_PORTS, PORTS, WEST_DOCK, clear_lane, open_water
from bootsplatz import choose_site
from friedhof import Cemetery
from fundstuecke import Body
from klettern import ROCK
from natur import LANDING, OFFSHORE, global_pos
from riffweg import BEACH, ROUTE
from schiffbruch import Wreck
from simulation import World
from werkstatt import House, Node


class BootsplatzTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p,self.q,self.r=self.w.people
        for p in self.w.people:
            p.manual=True
            p.bag["Holz"]=30

    def pruefe_platz(self,site,forest=False,destination=OFFSHORE):
        self.assertIsNotNone(site)
        shore,anchor=site
        self.assertNotIn(site,PORTS[forest])
        self.assertTrue(wege.free_position(self.w,shore,forest,3))
        self.assertTrue(wege.free_area(self.w,shore,16,16,forest))
        self.assertLess(math.dist(shore,anchor),30)
        self.assertTrue(open_water(global_pos(anchor,forest)))
        self.assertTrue(clear_lane(global_pos(anchor,forest),destination))

    def bauen(self,p):
        self.assertEqual(p.bag["Holz"],30)
        shore,anchor=p.target[1]
        for _ in range(2500):
            self.w.move(p,1)
            self.assertFalse(ROCK.contains(p.pos))
            if p.task!="Boot":
                break
        self.assertEqual(p.pos,shore)
        self.assertEqual(p.bag["Holz"],0)
        boat=self.w.boats[-1]
        self.assertEqual((boat.shore,boat.pos),(shore,anchor))
        self.assertEqual(boat.owner,p.name)
        return boat

    def test_persoenlichkeit_und_fussweg_ohne_zufallszahlen(self):
        w,p,r=self.w,self.p,self.r
        p.pos=r.pos=(0,0)
        state=w.random.getstate()
        before=p.job,p.task,p.goal,p.pos,p.manual
        a,b=choose_site(w,p),choose_site(w,r)
        self.pruefe_platz(a)
        self.pruefe_platz(b)
        self.assertGreater(math.dist(a[0],b[0]),10)
        self.assertEqual(a,choose_site(w,p))
        self.assertEqual(state,w.random.getstate())
        self.assertEqual(before,(p.job,p.task,p.goal,p.pos,p.manual))
        for y in (-430,360):
            r.pos=(700,y)
            site=choose_site(w,r)
            self.pruefe_platz(site)
            self.assertGreater(site[0][1]*math.copysign(1,y),150)

    def test_baugrund_neben_haus_baum_grab_und_friedhof(self):
        w,p=self.w,self.p
        for objects,make in ((w.houses,lambda spot:House(spot,p.name,0)),
                             (w.nodes,lambda spot:Node(spot,"tree1",1)),
                             (w.graves,lambda spot:Body("Nika","sun",spot,False,Counter())),
                             (w.cemeteries,Cemetery)):
            old=choose_site(w,p)
            objects.append(make(old[0]))
            new=choose_site(w,p)
            self.assertNotEqual(new,old)
            self.pruefe_platz(new)

    def test_zwei_baustellen_und_heimkehr_von_der_waldinsel(self):
        w,p,q=self.w,self.p,self.q
        p.pos=q.pos=(700,360)
        self.assertTrue(w.command(p,"Boot",auto=True))
        first=p.target[1]
        self.assertTrue(w.command(q,"Boot",auto=True))
        self.assertGreaterEqual(math.dist(q.target[1][1],first[1]),35)
        boat=self.bauen(p)
        self.assertGreaterEqual(math.dist(choose_site(w,q)[1],boat.pos),35)
        boat.origin=first
        boat.shore,boat.pos=WEST_DOCK
        boat.forest=True
        self.assertGreaterEqual(math.dist(choose_site(w,q)[1],first[1]),35)
        boat.origin=None
        self.assertLess(math.dist(choose_site(w,q)[1],first[1]),35)

    def test_neue_gebaeude_halten_arbeitsplatz_und_rueckweg_frei(self):
        w,r=self.w,self.r
        r.pos=self.q.pos=(700,360)
        site=choose_site(w,r)
        x,y=site[0]
        point=x-7,y+4
        self.assertTrue(wege.buildable(w,point,"Kiste"))
        self.assertTrue(w.command(r,"Boot",auto=True))
        self.assertFalse(wege.buildable(w,point,"Kiste"))
        boat=self.bauen(r)
        self.assertFalse(wege.buildable(w,point,"Kiste"))
        for person in (r,self.q):
            self.assertTrue(w.command(person,"Waldinsel"))
        w.advance(500)
        self.assertTrue(boat.forest)
        self.assertEqual(boat.origin,site)
        self.assertFalse(wege.buildable(w,point,"Kiste"))
        for person in (r,self.q):
            self.assertTrue(w.command(person,"Heimfahrt"))
        w.advance(500)
        self.assertIsNone(boat.origin)
        self.assertEqual((boat.shore,boat.pos),site)
        self.assertEqual((r.pos,self.q.pos),(site[0],site[0]))

    def test_ratsboot_im_osten_trotz_wrack_fuer_beide_erreichbar(self):
        w,p,q=self.w,self.p,self.q
        w.wreck=Wreck(Counter(Gold=4))
        w.wreck_until=w.time+2000
        p.pos,q.pos=(700,360),(700,-430)
        w.council.crew=(p,q)
        self.assertTrue(w.command(p,"Boot",auto=True))
        self.pruefe_platz(p.target[1])
        self.assertLessEqual(math.dist(p.target[1][0],LANDING),420)
        self.assertIn("Waldinsel",w.council_messages[0][3])
        boat=self.bauen(p)
        self.assertIs(w.team_boat(),boat)
        for member in (p,q):
            self.assertTrue(w.command(member,"Einsteigen",boat))
        for _ in range(600):
            w.move(p,1)
            w.move(q,1)
            if q.aboard:
                break
        self.assertEqual(boat.occupants,(p,q))

    def test_wrack_und_westufer_der_waldinsel(self):
        w,p,q=self.w,self.p,self.q
        w.wreck=Wreck(Counter(Gold=4))
        w.wreck_until=w.time+2000
        p.pos=BEACH
        self.assertTrue(w.command(p,"Boot",auto=True))
        self.pruefe_platz(p.target[1],destination=ROUTE[1])
        self.assertIn("Wrack",w.messages[0][3])
        site=p.target[1]
        boat=self.bauen(p)
        self.assertTrue(w.command(p,"Wrack"))
        w.advance(600)
        self.assertEqual((p.pos,boat.pos),site)
        self.assertEqual(p.bag["Gold"],4)
        q.forest=True
        q.pos=WEST_DOCK[0]
        self.assertTrue(w.command(q,"Boot",auto=True))
        self.pruefe_platz(q.target[1],True)
        self.assertIn("Westufer",w.messages[0][3])
        self.bauen(q)

    def test_westsee_fels_ist_kein_hindernis_fuer_den_bootsbau(self):
        self.p.pos=(-830,-220)
        self.assertTrue(self.w.command(self.p,"Boot",auto=True))
        self.bauen(self.p)

    def test_manuell_an_den_gewohnten_stegen_und_auf_den_seen(self):
        w,p=self.w,self.p
        for site in (EAST,COVE,WEST_DOCK,*LAKE_PORTS):
            p.forest=site==WEST_DOCK
            p.pos=site[0]
            self.assertTrue(w.command(p,"Boot"))
            self.assertEqual(p.target[1],site)
