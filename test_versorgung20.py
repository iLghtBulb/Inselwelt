"""Vorräte, Weiden, gemeinsamer Hausbau und weitere Fahrten nach Fjordland."""
from collections import Counter
import math
import unittest
from unittest.mock import patch

import expedition
import fernreise
import gehege
import versorgung
from regeln import DAY, DAWN
from siedlung import Field
from simulation import World, Animal
from werkstatt import Fence, House, RECIPES


class VersorgungTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        w.chest_pos=(-126,83)
        w.houses=[House((200,140),"Mira",w.time)]
        w.chest.food=90
        w.weather_until=math.inf
        for p in w.people:
            p.needs.drink("Bach")
            p.needs.eat(3)

    def test_jahreszeiten_und_aussaat(self):
        w=self.w
        p=w.people[0]
        self.assertEqual(versorgung.target_days(w),7)
        w.time=220*DAY+DAWN
        self.assertEqual(versorgung.target_days(w),30)
        w.time=274*DAY+DAWN
        self.assertEqual(versorgung.target_days(w),30)
        p.bag["Hacke"]=1
        w.grain["Weizensamen"]=50
        self.assertFalse(w.command(p,"Säen",auto=True))
        self.assertEqual(w.grain["Weizensamen"],50)
        w.time=363*DAY+DAWN
        self.assertEqual(versorgung.target_days(w),7)

    def test_ernte_und_saat_werden_gemeinsam_genutzt(self):
        w=self.w
        p,q,r=w.people
        field=Field(p.pos,w.time)
        w.fields.append(field)
        w.settlement_done(p,"Ernten",field)
        w.settlement_done(q,"Ernten",field)
        self.assertEqual(w.grain,Counter(Weizen=1,Weizensamen=500))
        q.bag["Hacke"]=1
        self.assertTrue(w.command(q,"Säen",auto=True))
        q.pos=q.waypoints[-1] if q.waypoints else q.goal
        w.settlement_done(q,"Säen",None)
        self.assertEqual(w.grain["Weizensamen"],450)
        self.assertEqual(len(w.fields),1)
        self.assertGreater(w.fields[0].ripe,365*DAY)
        self.assertNotEqual(versorgung.field_site(w,r,"Säen"),q.pos)
        self.assertEqual(w.farm_yield,Counter(Ernten=1,Säen=1))
        r.forest=True
        self.assertEqual(w.farm_stock(r)["Weizensamen"],0)

    def test_milch_nur_einmal_pro_tag_und_erst_nach_abgabe(self):
        w=self.w
        p,q,_=w.people
        f=Fence((-300,190),8,"Kuh")
        w.fences.append(f)
        a=Animal("Kuh",f.pos,0,pen=f)
        w.animals=[a]
        p.pos=f.gate
        self.assertTrue(w.command(p,"Melken",auto=True))
        self.assertFalse(w.command(q,"Melken",auto=True))
        w.finish_arrival(p,worked=True)
        self.assertEqual((p.cargo,w.chest.food),("Milch",90))
        self.assertFalse(w.command(q,"Melken",auto=True))
        p.pos=w.chest_pos
        w.finish_arrival(p,worked=True)
        self.assertEqual((p.cargo,w.chest.food,w.farm_yield["Milch"]),("",93,3))
        w.time+=DAY
        self.assertEqual(versorgung.dairy(w,q),[a])
        f.opened=True
        self.assertFalse(versorgung.dairy(w,q))

    def test_nachwuchs_nur_mit_platz(self):
        w=self.w
        f=Fence((-300,190),8,"Kuh")
        w.fences.append(f)
        w.animals=[Animal("Kuh",f.pos,i,pen=f,pen_slot=i) for i in range(2)]
        for n in (3,3,6,9,12):
            w.time=n*DAY
            gehege.raise_calves(w,Animal)
        self.assertEqual(len(w.animals),f.capacity)
        self.assertEqual(sum(a.young for a in w.animals),2)
        self.assertEqual(len({a.pen_slot for a in w.animals}),f.capacity)

    def test_material_aus_mehreren_haenden_nur_einmal_verbaut(self):
        w=self.w
        p,q,r=w.people
        p.pos=q.pos=w.chest_pos
        p.bag.update(Holz=26,Stein=8)
        q.bag.update(Stein=30,Schilf=3)
        for person in (p,q,p,q):
            w.donate_material(person)
        self.assertEqual(w.hausvorrat,Counter(RECIPES["Haus"].cost))
        self.assertEqual((p.bag["Holz"],q.bag["Stein"],q.bag["Schilf"]),(6,4,1))
        self.assertTrue(w.command(r,"Haus",auto=True))
        r.pos=r.waypoints[-1] if r.waypoints else r.goal
        w.craft(r,"Haus",r.target)
        self.assertEqual(len(w.houses),2)
        self.assertEqual(w.houses[-1].finished,w.time+5*DAY)
        self.assertEqual(w.housing_cost(),Counter(RECIPES["Haus"].cost))
        self.assertFalse(w.command(r,"Haus",auto=True))

    def test_haus_auch_ausserhalb_des_alten_dorfkerns(self):
        w=self.w
        with patch("wege.buildable",side_effect=lambda w,pos,kind: math.dist(w.chest_pos,pos)>400):
            site=w.location(w.people[0],"Haus")
        self.assertGreater(math.dist(w.chest_pos,site),400)

    def test_neue_reise_mit_demselben_schiff_und_reserve(self):
        w=self.w
        v=w.werft
        v.site=fernreise.site(w)
        for p in w.people:
            p.pos=v.pos
        v.holz,v.stoff=100,400
        ship=v.schiff=fernreise.build(w,w.people[0],v.site)
        self.assertIsNotNone(ship)
        v.reisen.append((DAY,51*DAY,("Mira","Finn")))
        v.phase="Zurück"
        v.naechstes_jahr=2
        w.time=350*DAY+DAWN
        expedition.tick(w)
        self.assertEqual((v.phase,v.next),("Zurück",365*DAY))
        w.time=365*DAY+DAWN
        expedition.tick(w)
        self.assertEqual(v.phase,"Beratung")
        for _ in range(5):
            if v.phase!="Beratung":
                break
            w.time+=20
            expedition.tick(w)
        self.assertEqual(v.phase,"Vorbereitung")
        # Bei gefülltem Vorrat würde die Mannschaft schon beim folgenden Aufruf starten.
        w.people[2].manual=True
        expedition.tick(w)
        self.assertIs(v.schiff,ship)
        self.assertEqual((w.chest.food,v.proviant),(90-expedition.VORRAT,expedition.VORRAT))
        w.chest.food=63  # Genau sieben Tage Reserve für drei Bewohner.
        self.assertFalse(expedition._crew(w,v)[0])
        w.people[2].manual=False
        self.assertEqual(len(expedition._crew(w,v)[0]),2)
        w.chest.food-=1
        self.assertFalse(expedition._crew(w,v)[0])
