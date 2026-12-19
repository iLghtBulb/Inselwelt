"""Zaunbau, Schutz der Schafherde und Platz für Lämmer."""
import math
import unittest

from insel import water
from regeln import DAY, NIGHT
from simulation import Animal, World
from werkstatt import Fence
from woelfe import DENS


class GehegeTests(unittest.TestCase):
    def setUp(self):
        self.w=World(338)
        self.p=self.w.people[2]
        for p in self.w.people:
            p.manual=True
            p.needs.eat(3)
            p.needs.drink("Bach")
        self.sheep=[a for a in self.w.animals if a.species=="Schaf"]
        self.p.pos=self.sheep[0].position(self.w.time)

    def build(self,length=8,auto=False):
        w,p=self.w,self.p
        p.fence_m=length
        p.bag["Holz"]=2*length
        self.assertTrue(w.command(p,"Zaun",auto=auto))
        w.move(p,0)
        self.assertEqual(p.work,5*length)
        w.advance(5*length)
        self.assertEqual(p.bag["Holz"],0)
        return w.fences[-1]

    def test_offene_stuecke_und_gattergroessen(self):
        for length,capacity in ((1,0),(3,0),(4,1),(8,4),(12,9)):
            fence=Fence((1,2),length)
            self.assertEqual(fence.capacity,capacity)
            self.assertEqual(fence.contains(fence.pos),bool(capacity))
            self.assertFalse(fence.contains((1,2+length/8+.01)))
        self.assertFalse(self.build(1).closed)
        self.assertFalse(any(a.pen for a in self.sheep))

    def test_gruppe_laeuft_beim_bau_ins_gehege(self):
        w,p=self.w,self.p
        p.fence_m=8
        p.bag["Holz"]=15
        self.assertFalse(w.command(p,"Zaun"))
        p.bag["Holz"]=16
        self.assertTrue(w.command(p,"Zaun"))
        w.move(p,0)
        vorher=[a.position(w.time) for a in self.sheep]
        for _ in range(40):
            self.assertFalse(w.fences or any(a.pen for a in self.sheep))
            w.advance(1)
            jetzt=[a.position(w.time) for a in self.sheep]
            self.assertTrue(all(math.dist(a,b)<2 for a,b in zip(vorher,jetzt)))
            vorher=jetzt
        gate,=w.fences
        self.assertTrue(all(a.pen is gate for a in self.sheep))
        self.assertEqual(len({a.pen_slot for a in self.sheep}),4)
        for t in range(200,4*DAY,60):
            self.assertTrue(all(gate.contains(a.position(t)) for a in self.sheep))
        self.assertFalse(w.command(p,"Wolle"))
        p.bag["Schere"]=1
        self.assertTrue(w.command(p,"Wolle"))
        w.advance(15)
        self.assertEqual(p.bag["Wolle"],1)

    def test_abbruch_ohne_holzverlust_und_schutz(self):
        w,p=self.w,self.p
        p.fence_m=8
        p.bag["Holz"]=16
        w.command(p,"Zaun")
        w.advance(14)
        w.command(p,"Ziel",p.pos)
        w.advance(1000)
        self.assertFalse(w.fences or any(a.pen for a in self.sheep))
        self.assertEqual(p.bag["Holz"],16)
        for a in self.sheep:
            self.assertEqual(a.position(w.time),a.trail.position(w.time))

    def test_automatik_waehlt_schafe_und_baut_nur_ein_gatter(self):
        w,p=self.w,self.p
        p.pos=w.animals[0].position(w.time)
        w.chest_pos=w.fire_pos=p.pos
        w.chest.food=60
        w.fire=True
        p.bag.update(Speer=1,Holz=16)
        p.manual=False
        w.decide(p)
        self.assertEqual(p.task,"Zaun")
        self.assertEqual(p.target[1].species,"Schaf")
        q=w.people[0]
        q.bag["Holz"]=16
        self.assertFalse(w.command(q,"Zaun",auto=True))
        for _ in range(700):
            if w.fences:
                break
            w.advance(1)
        gate,=w.fences
        self.assertEqual((gate.length,p.bag["Holz"]),(8,0))
        self.assertEqual(sum(a.pen is gate for a in self.sheep),2)
        self.assertFalse(w.command(q,"Zaun",auto=True))
        free=[a for a in self.sheep if not a.pen]
        for a in free:
            self.assertGreater(max(math.dist(gate.pos,a.position(t)) for t in range(700,9*DAY,100)),1000)

    def test_nachwuchs_geschuetzt_bis_eine_zweite_herde_moeglich_ist(self):
        w=self.w
        w.animals=self.sheep[:2]
        pen=self.build(auto=True)
        for expected in (3,4,4):
            w.time+=DAY
            w.next_day()
            self.assertEqual(w.count("Schaf"),expected)
            self.assertTrue(all(a.pen is pen and pen.contains(a.position(w.time)) for a in w.animals))
            self.assertEqual(len({a.pen_slot for a in w.animals}),expected)
        w.time+=DAY
        w.next_day()
        free=[a for a in w.animals if not a.pen and not a.young]
        self.assertEqual(len(free),2)
        self.assertGreaterEqual(sum(a.pen is pen for a in w.animals),2)
        for a in free:
            self.assertTrue(pen.contains(a.position(w.time)))
            points=[a.position(w.time+t) for t in range(0,5*DAY,10)]
            self.assertFalse(any(water(*pt) for pt in points))
            self.assertGreater(max(math.dist(pen.pos,pt) for pt in points),500)
            self.assertTrue(all(math.dist(u,v)<=10.5 for u,v in zip(points,points[1:])))

    def test_der_fertige_zaun_schuetzt_die_gruppe_vor_dem_rudel(self):
        w,p=self.w,self.p
        x,y=DENS[0]
        w.animals=[Animal("Schaf",(x+15,y),0),Animal("Schaf",(x+30,y),1)]
        p.pos=w.animals[0].home
        w.time=DAY-NIGHT-50
        gate=self.build()
        self.assertTrue(all(a.pen is gate for a in w.animals))
        p.pos=(0,0)
        w.advance(100)
        self.assertTrue(w.wolves)
        self.assertTrue(all(a.alive for a in w.animals))
        self.assertFalse(any(wolf.prey for wolf in w.wolves))

    def test_zuchtpaar_auch_bei_gleichzeitiger_jagd_geschont(self):
        w=self.w
        gate=self.build(auto=True)
        free=[a for a in self.sheep if not a.pen]
        free[0].pen,free[0].pen_slot=gate,2
        for p in w.people:
            p.pos=gate.pos
            p.bag["Speer"]=1
        a,b,c=w.people
        self.assertTrue(w.command(a,"Schaf",auto=True))
        self.assertIs(a.target.pen,gate)
        self.assertTrue(w.command(b,"Schaf",auto=True))
        self.assertIs(b.target,free[1])
        self.assertFalse(w.command(c,"Schaf",auto=True))
        # Scheren und explizite Aufträge bleiben möglich.
        c.bag["Schere"]=1
        self.assertTrue(w.command(c,"Wolle",auto=True))
        self.assertIs(c.target.pen,gate)
        self.assertTrue(w.command(c,"Schaf"))
        self.assertIs(c.target.pen,gate)

    def test_getrennte_tiere_und_volle_gatter_bekommen_keine_laemmer(self):
        w=self.w
        w.animals=self.sheep[:2]
        self.build(4)
        w.time+=DAY
        w.next_day()
        self.assertEqual(w.count("Schaf"),2)
        w.animals=self.sheep
        pen=Fence(self.sheep[0].home,8,"Schaf")
        for i,a in enumerate(self.sheep):
            a.pen=pen
            a.pen_slot=i
        w.time+=DAY
        w.next_day()
        self.assertEqual(w.count("Schaf"),4)
