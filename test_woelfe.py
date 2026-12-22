"""Nächtliche Jagd, Waffen und räumlicher Schutz der Herde."""
import math
import unittest

from ausruestung import DURABILITY
from insel import terrain
from regeln import DAY, NIGHT
from simulation import World, Animal
from werkstatt import Fence, Node
from woelfe import BITE_DELAY, CHASE_TIME, DENS, blocked, FLEE_SPEED
import wege


class WolfsTests(unittest.TestCase):
    def setUp(self):
        self.w = World(338)
        self.p = self.w.people[0]
        self.w.time = DAY-NIGHT-1
        self.w.animals = []
        for p in self.w.people:
            p.manual = True

    def add(self,pos,species="Schaf"):
        animal = Animal(species,pos,0)
        self.w.animals.append(animal)
        return animal

    def test_erste_nacht_der_frei_wandernden_herde(self):
        w=World(338)
        w.animals=[a for a in w.animals if a.species=='Schaf']
        for person in w.people:
            person.manual=True  # Nur die Begegnung zwischen Rudel und freier Herde beobachten.
        w.advance(DAY-NIGHT-1-w.time)
        sheep=[a for a in w.animals if a.species=="Schaf" and a.alive]
        flight=False
        for _ in range(NIGHT):
            w.advance(1)
            for wolf in w.wolves:
                if getattr(wolf.prey,"species",None)=="Schaf":
                    flight |= bool(wolf.prey.escape and wolf.prey.escape.until>w.time)
        self.assertTrue(flight)
        self.assertTrue(any("Wolf jagt ein Schaf" in line for _,line in w.events))
        self.assertTrue(any("Wolf hat ein Schaf gerissen" in line for _,line in w.events))
        self.assertEqual(sum(not a.alive for a in sheep),1)

    def test_auch_entlegener_waldrand_wird_abgesucht(self):
        w=self.w
        sheep=self.add((130,-420))
        self.assertEqual(terrain(*sheep.home),"Wald")
        self.assertGreater(min(math.dist(den,sheep.home) for den in DENS),300)
        w.advance(1)
        trackers=[wolf for wolf in w.wolves if wolf.scent==sheep.home]
        self.assertEqual(len(trackers),1)
        self.assertIsNone(sheep.escape)
        w.advance(6)
        self.assertLess(math.dist(trackers[0].pos,sheep.home),250)
        w.advance(NIGHT-7)
        self.assertFalse(sheep.alive)

    def test_rudel_jagt_in_der_folgenden_nacht_wieder(self):
        w=self.w
        for p in w.people:
            p.needs.eat(3)
            p.needs.drink("Bach")
        sheep=self.add((399,-595))
        w.advance(12)
        self.assertFalse(sheep.alive)
        self.assertEqual(w.fed_until,DAY)
        # Die Herde erkennt auch einen satten Wolf als Gefahr.
        wolf=w.wolves[0]
        second=self.add((wolf.pos[0]+15,wolf.pos[1]))
        w.advance(4)
        self.assertIsNotNone(second.escape)
        self.assertTrue(all(not v.prey and not v.scent for v in w.wolves))
        w.advance(DAY-w.time)
        self.assertTrue(second.alive)
        w.advance(DAY-NIGHT+90)
        self.assertFalse(second.alive)

    def test_wolf_nimmt_keine_ferne_faehrte_im_feuerschutz_oder_gehege_auf(self):
        w=self.w
        a=self.add((130,-420))
        b=self.add((450,-80))
        w.fire_pos=a.home
        w.fire=True
        w.fences.append(Fence(b.home,8))
        w.advance(100)
        self.assertTrue(all(not v.prey and not v.scent for v in w.wolves))
        self.assertFalse(w.scattered)

    def test_jagd_zu_fuss_und_nur_ein_schaf_pro_rudel(self):
        w = self.w
        sheep = [self.add((x+30,y)) for x,y in DENS]
        cow = self.add(DENS[0],"Kuh")
        previous = DENS
        for _ in range(3):
            w.advance(1)
            for wolf,pos in zip(w.wolves,previous):
                self.assertLessEqual(math.dist(pos,wolf.pos),25.000001)
                self.assertEqual(terrain(*wolf.pos),"Wald")
            previous = [wolf.pos for wolf in w.wolves]
        self.assertIn(w.wolves[0].prey,sheep)
        self.assertEqual(w.count("Schaf"),3)
        w.advance(BITE_DELAY+60)
        self.assertEqual(w.count("Schaf"),2)
        self.assertTrue(cow.alive)
        self.assertTrue(all(not wolf.prey for wolf in w.wolves))
        self.assertTrue(all(a.alive == (a.hp>0) for a in sheep))

    def test_gehege_schuetzt_mit_und_ohne_zuweisung(self):
        w = self.w
        a = self.add((404,-595))
        b = self.add((640,-462))
        a.pen = Fence(a.home,4)
        w.fences.append(Fence(b.home,8))
        w.advance(80)
        self.assertTrue(a.alive and b.alive)
        self.assertTrue(all(not wolf.prey for wolf in w.wolves))
        self.assertTrue(blocked((638,-462),(642,-462),w.fences))
        self.assertFalse(blocked((638,-464),(642,-464),w.fences))

    def test_kurz_vor_dem_biss_ins_gehege(self):
        w = self.w
        a = self.add((399,-595))
        w.advance(2)
        self.assertIs(w.wolves[0].prey,a)
        w.fences.append(Fence(a.position(w.time),8))
        w.advance(BITE_DELAY+5)
        self.assertTrue(a.alive)
        self.assertIsNone(w.wolves[0].prey)

    def test_waechter_beschuetzt_schaf_und_schlaegt_zurueck(self):
        w,p = self.w,self.p
        w.lost_dens.update(DENS[1:])  # Nur der Wolf, dem sich der Wächter entgegenstellt.
        a = self.add((433,-595))
        p.manual = False
        p.pos = (451,-595)
        p.bag["Speer"] = 1
        w.advance(1)
        wolf = w.wolves[0]
        self.assertIs(p.target,wolf)
        self.assertEqual(p.job,"Schützt die Schafe")
        w.advance(20)
        self.assertTrue(a.alive and p.needs.alive)
        self.assertEqual((wolf.hp,p.wear["Speer"]),(0,4))
        self.assertNotIn(wolf,w.wolves)

    def test_manuell_nur_nachts_mit_waffe_und_lebendem_ziel(self):
        w,p = self.w,self.p
        p.pos = DENS[0]
        p.bag["Eisenschwert"] = 1
        self.assertFalse(w.command(p,"Wolf"))
        w.advance(1)
        wolf = w.wolves[0]
        p.bag.clear()
        self.assertFalse(w.command(p,"Wolf",wolf))
        p.bag["Eisenschwert"] = 1
        self.assertTrue(w.command(p,"Wolf"))
        self.assertIs(p.target,wolf)
        w.advance(1)
        self.assertEqual(wolf.hp,.5)
        w.advance(2)
        self.assertEqual(p.wear["Eisenschwert"],2)
        self.assertEqual(wolf.hp,0)
        self.assertFalse(w.command(p,"Wolf",wolf))
        self.assertIsNone(p.target)

    def test_bewaffnete_gegenwehr_bei_verschiedenen_zeitschritten(self):
        for dt in (1,1/30):
            w = World(338)
            w.time = DAY-NIGHT-1
            p = w.people[0]
            p.pos = DENS[0]
            p.bag.update({"Eisenpanzer":1,"Eisenaxt":1})
            w.advance(1)
            wolf = w.wolves[0]
            self.assertEqual(p.task,"Wolf")
            for _ in range(round(3/dt)):
                w.advance(dt)
            self.assertEqual((wolf.hp,p.needs.hearts),(0,2))
            self.assertEqual((p.wear["Eisenpanzer"],p.wear["Eisenaxt"]),(1,2))

    def test_beide_jaeger_stoppen_nach_dem_letzten_treffer(self):
        w = self.w
        w.advance(1)
        wolf = w.wolves[0]
        for i,hunter in enumerate(w.people[:2]):
            hunter.pos = (410+i,-595)
            hunter.bag["Bogen"] = 1
            self.assertTrue(w.command(hunter,"Wolf",wolf))
        w.advance(1)
        self.assertNotIn(wolf,w.wolves)
        for hunter in w.people[:2]:
            self.assertIsNone(hunter.target)
            self.assertEqual(hunter.wear["Bogen"],1)

    def test_verfolgung_endet_am_morgen_und_bei_waffenbruch(self):
        w,p = self.w,self.p
        p.pos = DENS[0]
        w.advance(1)
        p.bag["Axt"] = 1
        p.wear["Axt"] = DURABILITY["Axt"]-1
        self.assertTrue(w.command(p,"Wolf",w.wolves[0]))
        w.advance(1)
        self.assertFalse(p.weapon)
        self.assertIsNone(p.target)
        p.bag["Bogen"] = 1
        w.time = DAY-1
        self.assertTrue(w.command(p,"Wolf",w.wolves[1]))
        w.advance(1)
        self.assertIsNone(p.target)
        self.assertFalse(w.wolves)

    def test_ausgerottetes_rudel_kehrt_auch_nach_jahren_nicht_zurueck(self):
        w,p = self.w,self.p
        w.advance(1)
        p.bag.update({"Eisenpanzer":1,"Eisenschwert":1})
        for wolf in w.wolves[:]:
            p.pos = wolf.pos
            self.assertTrue(w.command(p,"Wolf",wolf))
            w.advance(4)
        w.advance(90)
        self.assertFalse(w.wolves)
        for day in (1,2,3,4,30,365,1461):
            w.time = (day+1)*DAY-NIGHT
            w.wolf_tick(1,True)
            self.assertEqual(w.pack_size,0)
            self.assertFalse(w.wolves)

    def test_jeder_abschuss_zaehlt_genau_einmal_auch_in_spaeteren_naechten(self):
        w,p=self.w,self.p
        p.bag["Bogen"]=1
        for day in (0,1,2,6,40,366):
            w.time=(day+1)*DAY-NIGHT
            w.wolf_tick(1,True)
            self.assertEqual(len(w.wolves),3 if day==0 else 2 if day<=2 else 1)
            if day in (0,2):
                wolf=w.wolves[0]
                p.needs.hearts=2  # Jede Nacht beginnt hier mit einem gesunden Jäger.
                p.pos=wolf.pos[0]+12,wolf.pos[1]
                self.assertTrue(w.command(p,"Wolf",wolf))
                w.advance(5)
                self.assertEqual(wolf.hp,0)
                self.assertFalse(w.command(p,"Wolf",wolf))
                self.assertEqual(w.pack_size,len(w.wolves))
            self.assertTrue(all(wolf.den not in w.lost_dens for wolf in w.wolves))
            w.wolf_tick(1,False)
        self.assertEqual(World(338).pack_size,3)

    def test_alle_landtiere_fluechten_und_der_wolf_folgt_dem_bewegten_ziel(self):
        for species in FLEE_SPEED:
            with self.subTest(tier=species):
                w=World(338)
                w.time=DAY-NIGHT-1
                w.nodes.clear()
                a=Animal(species,(427,-595),0)
                w.animals=[a]
                w.advance(2)
                wolf=w.wolves[0]
                self.assertIs(wolf.prey,a)
                self.assertEqual(wolf.label,"Jagt "+species)
                self.assertGreater(a.position(w.time)[0],a.home[0]+25)
                self.assertGreater(wolf.pos[0],a.home[0])
                self.assertLess(wolf.pos[0],a.position(w.time)[0])

    def test_kuh_verliert_pro_biss_nur_ein_herz(self):
        w=self.w
        w.nodes.clear()
        a=self.add((399,-595),"Kuh")
        for hp in (2,1,0):
            w.advance(BITE_DELAY+(hp==2))
            self.assertEqual(a.hp,hp)
            self.assertEqual(a.alive,hp>0)

    def test_ki_unterbricht_arbeit_fluechtet_und_erreicht_feuerschutz(self):
        w,p=self.w,self.p
        w.nodes.clear()
        p.manual=False
        p.pos=(456,-595)
        p.go("Sammelt Stein",None,"Stein")
        p.work=100
        w.fire_pos=(562,-595)
        w.fire=True
        w.advance(2)
        wolf=w.wolves[0]
        self.assertIs(wolf.prey,p)
        self.assertEqual(p.task,"Flucht")
        self.assertGreater(p.pos[0],470)
        self.assertGreater(wolf.pos[0],397)
        self.assertTrue(w._fire_cover(p.pos))
        w.advance(1)
        self.assertIsNone(wolf.prey)
        self.assertNotEqual(p.task,"Flucht")
        self.assertEqual(p.needs.hearts,2)

    def test_faehrte_ausserhalb_des_walds_und_pause_nach_langer_jagd(self):
        w,p=self.w,self.p
        w.time=2*DAY-NIGHT-1
        w.nodes.clear()
        p.manual=False
        p.pos=(613,27)
        p.wait=400
        w.advance(1)
        wolf=next(wolf for wolf in w.wolves if wolf.outskirts==p.pos)
        self.assertIsNone(wolf.prey)
        for _ in range(220):
            w.advance(1)
            if wolf.prey is p:
                break
        self.assertIs(wolf.prey,p)
        self.assertEqual(p.task,"Flucht")
        self.assertNotEqual(terrain(*p.pos),"Wald")
        # Die schnelle Figur würde sonst schon vorher den Verfolgungsradius verlassen.
        wolf.chase_start=w.time-CHASE_TIME+1
        w.advance(1)
        self.assertIsNone(wolf.prey)
        self.assertNotEqual(p.task,"Flucht")
        self.assertEqual(p.needs.hearts,2)
        self.assertGreater(wolf.bite_at,w.time+30)

    def test_flucht_auch_bei_kleinen_zeitschritten_und_rueckweg_ohne_sprung(self):
        for dt in (1,1/30):
            with self.subTest(dt=dt):
                w=World(338)
                w.time=DAY-NIGHT-1
                w.nodes.clear()
                a=Animal("Pferd",(435,-595),0)
                w.animals=[a]
                w.advance(1)
                start=a.position(w.time)
                for _ in range(round(5/dt)):
                    w.advance(dt)
                self.assertAlmostEqual(math.dist(start,a.position(w.time)),5*FLEE_SPEED["Pferd"],delta=.3)
                for p in w.people:
                    p.needs.eat(3)
                    p.needs.drink("Bach")
                w.time=DAY-1
                previous=a.position(w.time)
                for _ in range(round(30/dt)):
                    w.advance(dt)
                    pos=a.position(w.time)
                    self.assertLessEqual(math.dist(previous,pos),42.01*dt+.00001)
                    previous=pos
                self.assertFalse(w.wolves)
                self.assertIsNone(a.escape)
                self.assertEqual(a.position(w.time),a.home)

    def test_flucht_weicht_einem_baum_aus(self):
        w=self.w
        w.nodes=[Node((446,-591),"tree0",1)]
        a=self.add((433,-595))
        prev=a.home
        for _ in range(20):
            w.advance(1)
            pos=a.position(w.time)
            self.assertTrue(wege.free_position(w,pos))
            self.assertFalse(any(box.crosses(prev,pos) for box in wege.obstacles(w)))
            prev=pos
        self.assertGreater(pos[0],451)


if __name__ == "__main__":
    unittest.main()
