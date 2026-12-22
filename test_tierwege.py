"""Bewegung der frei lebenden Tiere und Interaktion mit dem Dorf."""
import math
import unittest
from itertools import combinations

from insel import LAKES, terrain, water
from klettern import ROCK
from regeln import DAY
from simulation import World


class WanderwegeTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        for p in self.w.people:
            p.manual=True

    def test_kuh_und_schaf_wandern_ueber_die_insel(self):
        w=self.w
        start=w.random.getstate()
        for a in w.animals:
            if a.species=="Ente":
                continue
            with self.subTest(tier=a.species,ort=a.home):
                points=[a.position(120+(t-120)/10) for t in range(120,12*DAY,17)]
                self.assertGreater(max(math.dist(a.home,pt) for pt in points),1000)
                self.assertTrue(all(math.dist(u,v)<=17*1.05 for u,v in zip(points,points[1:])))
                seen={terrain(*pt) for pt in points}
                self.assertFalse(seen & {"Meer","Bach","See","Quelle"})
                self.assertTrue({"Wiese","Wald","Hügel","Strand","Furt"}<=seen)
        self.assertEqual(start,w.random.getstate())

    def test_herden_bleiben_zusammen_und_grasen_einzeln(self):
        for species in ("Kuh","Schaf"):
            herd=[a for a in self.w.animals if a.species==species]
            spreads=[]
            pauses=0
            for t in range(120,12*DAY,29):
                points=[a.position(t) for a in herd]
                spreads.append(max(math.dist(a,b) for a,b in combinations(points,2)))
                stopped=sum(a.position(t+2)==pt for a,pt in zip(herd,points))
                pauses+=0<stopped<len(herd)
            self.assertLess(max(spreads),140)
            self.assertGreater(max(spreads)-min(spreads),30)
            self.assertGreater(pauses,10)

    def test_nach_unterbrechung_ohne_sprung_aufschliessen(self):
        sheep=next(a for a in self.w.animals if a.species=="Schaf")
        start=sheep.position(180)
        sheep.hold(180,10)
        sheep.hold(188,10)
        self.assertEqual(start,sheep.position(198))
        for t in range(198,400):
            self.assertLessEqual(math.dist(sheep.position(t),sheep.position(t+1)),10.5)
        self.assertEqual(sheep.position(400),sheep.trail.position(400))

    def test_eingezaeuntes_tier_bleibt_im_gehege(self):
        w=self.w
        p=w.people[0]
        a=w.animals[0]
        p.pos=a.home[0]+22,a.home[1]
        p.bag["Holz"]=8
        p.fence_m=4
        self.assertTrue(w.command(p,"Zaun"))
        w.advance(60)
        self.assertIsNotNone(a.pen)
        self.assertGreater(math.dist(a.pen.pos,a.home),1)
        for dt in range(0,5*DAY,67):
            x,y=a.position(w.time+dt)
            self.assertLessEqual(abs(x-a.pen.pos[0]),.5)
            self.assertLessEqual(abs(y-a.pen.pos[1]),.5)

    def test_geburt_am_aktuellen_standort(self):
        w=self.w
        w.time=3*DAY
        adults=[a for a in w.animals if a.species=="Kuh" and math.dist(a.position(w.time),a.home)>150]
        self.assertGreaterEqual(len(adults),2)
        w.animals=adults[:2]
        w.next_day()
        calf=w.animals[-1]
        self.assertTrue(calf.young)
        self.assertFalse(water(*calf.home))
        self.assertLessEqual(min(math.dist(calf.home,a.position(w.time)) for a in adults[:2]),32.01)
        self.assertEqual(calf.position(w.time),calf.home)
        for t in range(w.time,w.time+2*DAY,10):
            self.assertFalse(water(*calf.position(t)))
            self.assertLessEqual(math.dist(calf.position(t),calf.position(t+1)),10.5)
            self.assertLess(min(math.dist(calf.position(t),a.position(t)) for a in adults[:2]),160)

    def test_entenkurven_ohne_knick_und_schwimmen_am_felsen_vorbei(self):
        for duck in (a for a in self.w.animals if a.species=="Ente"):
            for t in range(0,8*DAY,23):
                if not duck.flying(t):
                    self.assertGreater(math.dist(duck.position(t),ROCK.pos),ROCK.radius+8)
            starts=[t for t in range(3*DAY,7*DAY,DAY) if duck.flying(t+(220 if duck.home[0]<0 else 600))]
            self.assertEqual(len(starts),1)
            t=starts[0]+(220 if duck.home[0]<0 else 600)
            points=[duck.position(t+i/10) for i in range(-1,322)]
            speeds=[(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])]
            # Auch an der Start- und Landestelle dreht die Ente sanft ab.
            self.assertLess(max(math.dist(a,b) for a,b in zip(speeds,speeds[1:])),.85)

    def test_rundflug_zum_anderen_see_und_zurueck(self):
        w=self.w
        duck=next(a for a in w.animals if a.species=="Ente")
        t=4*DAY+220
        self.assertTrue(duck.flying(t))
        self.assertFalse(duck.flying(t+32))
        self.assertEqual(duck.position(t+16),LAKES[1][:2])
        self.assertTrue(all(math.dist(duck.position(t+i/10),duck.position(t+(i+1)/10))<14 for i in range(-1,321)))
        self.assertTrue(all(terrain(*duck.position(i))=="See" for i in (t-1,t+32)))
        duck.parenting_until=t+DAY
        self.assertFalse(duck.flying(t))
        self.assertEqual(terrain(*duck.position(t+16)),"See")

    def test_startende_ente_entkommt_der_jagd(self):
        w=self.w
        p=w.people[0]
        duck=next(a for a in w.animals if a.species=="Ente")
        w.time=4*DAY+218
        p.pos=duck.position(w.time)
        p.bag["Bogen"]=1
        self.assertTrue(w.command(p,"Ente"))
        self.assertIs(p.target,duck)
        w.advance(6)
        self.assertTrue(duck.alive and duck.flying(w.time))
        self.assertFalse(p.cargo or p.task)


if __name__=="__main__":
    unittest.main()
