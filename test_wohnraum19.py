"""Wohnraumbedarf und Steinversorgung nach der Gründung des ersten Dorfes."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ausruestung import held
from insel import CAVE, DRINKING
import wege
from inventar16 import limit, retrieve, drop, slots
from regeln import DAY, NIGHT
from simulation import World, Explorer, COLORS
from werkstatt import House


class WachstumTests(unittest.TestCase):
    def setUp(self):
        w=self.w=World(338)
        w.chest_pos=(40,100)
        w.chest.food=60
        w.fire_pos=(60,130)
        w.fire=True
        for i,p in enumerate(w.people):
            p.urge=1
            p.needs.drink("Bach")
            p.needs.eat(3)
            w.houses.append(House((i*100+80,175),p.name,0))
        w.assign_homes()

    def test_auf_reisen_bleibt_ein_bauwilliges_paar_zurueck(self):
        w=self.w
        a,b,c=w.people
        a.bag["Stein"]=24
        w.werft.crew=(a,)
        self.assertFalse(w.plan_housing(a))
        self.assertTrue(w.plan_housing(b))
        self.assertFalse(w.plan_housing(c))
        b.parents=c.parents=("Lea","Jim")
        self.assertFalse(w.plan_housing(b))

    def test_zwei_sammeln_und_nur_einer_baut(self):
        w=self.w
        d=Explorer("Dora",*COLORS[0],(55,20))
        d.urge=1
        w.people.append(d)
        w.houses.append(House((425,175),d.name,0))
        w.assign_homes()
        a,b,c,d=w.people
        b.bag["Stein"]=6
        d.bag["Stein"]=22
        self.assertEqual([p for p in w.people if w.plan_housing(p)],[b,d])
        d.task="Haus"
        self.assertFalse(w.plan_housing(b))
        d.task=""
        w.houses.append(House((-300,125),d.name,w.time+5*DAY))
        self.assertFalse(any(w.plan_housing(p) for p in w.people))

    def test_steinreserve_fuer_ersatzpicke(self):
        w=self.w
        p=w.people[0]
        p.bag.update(Stein=30,Holz=20,Schilf=2,Spitzhacke=1)
        s=SimpleNamespace(child=False,hungry=False,thirsty=False,night=False,
                          carrying=False,low=False,bag=p.bag)
        self.assertEqual(w.stone_plan(p,s,"Haus"),"Stein")
        p.bag["Stein"]+=2
        self.assertEqual(w.stone_plan(p,s,"Haus"),"Haus")

    def test_ausgelagerte_picke_auch_ohne_geroell_zurueckholen(self):
        w=self.w
        p=w.people[0]
        p.pos=(465,-304)
        p.bag.update(Spitzhacke=1,Schaufel=1,Holz=1)
        limit(w,p,"Schaufel")
        p.pos=(-200,90)
        for n in w.nodes:
            if n.loose:
                n.depleted=True
        w.decide(p)
        self.assertEqual(p.task,"Werkzeug holen")
        self.assertFalse(held(p,"Spitzhacke"))
        for _ in range(900):
            if p.task!="Werkzeug holen":
                break
            w.move(p,1)
        self.assertEqual(held(p,"Spitzhacke"),1)
        self.assertEqual(p.bag["Spitzhacke"],1)

    def test_weiter_weg_zur_schere_nur_bei_genug_tageslicht(self):
        w=self.w
        p=w.people[0]
        p.pos=(465,-304)
        p.bag.update(Schere=1,Schaufel=1)
        limit(w,p,"Schaufel")
        p.pos=(-200,90)
        w.time=DAY-NIGHT-100
        self.assertFalse(retrieve(w,p,"Schere"))
        w.time=DAY+100
        self.assertTrue(retrieve(w,p,"Schere"))
        self.assertEqual(p.task,"Werkzeug holen")

    def test_herrenlosen_stein_gezielt_abholen(self):
        w=self.w
        p,q,r=w.people
        q.pos=(-230,150)
        p.pos=(-80,150)
        p.bag["Schaufel"]=1
        q.bag["Stein"]=1
        self.assertTrue(drop(w,q,"Stein"))
        for n in w.nodes:
            if n.loose:
                n.depleted=True
        self.assertTrue(w.command(p,"Stein",auto=True))
        self.assertEqual(p.task,"Aufheben")
        self.assertEqual(held(p,"Stein"),0)
        self.assertEqual(p.staged["Schaufel"],1)
        self.assertFalse(w.recover_stone(r))
        for _ in range(250):
            if p.task!="Aufheben":
                break
            w.move(p,1)
        self.assertEqual(held(p,"Stein"),1)
        self.assertEqual(slots(p),1)
        self.assertFalse(w.unowned)

    def test_keine_pickesteine_verschenken_wenn_inzwischen_knapp(self):
        w=self.w
        p,q,r=w.people
        q.bag["Stein"]=4
        for n in w.nodes:
            if n.loose:
                n.depleted=True
        self.assertTrue(w.command(p,"Stein",auto=True))
        self.assertEqual(p.task,"Tauschen")
        self.assertFalse(w.command(r,"Stein",auto=True))
        q.bag["Stein"]-=1
        p.pos=q.pos
        p.waypoints.clear()
        w.move(p,0)
        self.assertEqual(p.bag["Stein"],0)
        self.assertEqual(q.bag["Stein"],3)

    def test_dorfstatus_beschreibt_baufortschritt(self):
        w=self.w
        w.people[0].bag.update(Stein=22,Holz=20,Schilf=2)
        self.assertIn("8 Stein",w.family_status())
        w.houses.append(House((300,180),"Mira",w.time+5*DAY))
        self.assertIn("in 5 Tagen",w.family_status())

    def test_haus_ueber_dem_ufer_blockiert_nur_eine_trinkstelle(self):
        w=self.w
        p=w.people[0]
        p.pos=(-80,25)
        p.needs.water=0
        x,y=w.drinking_path(p.pos)[-1]
        w.houses.append(House((x,y+10),"Mira",0))
        new=w.drinking_path(p.pos)[-1]
        self.assertIn(new,DRINKING)
        self.assertNotEqual(new,(x,y))
        self.assertTrue(wege.free_position(w,new))

    def test_bereits_gelagerte_steine_sind_keine_neue_foerderung(self):
        w=self.w
        p=w.people[0]
        p.pos=CAVE
        p.bag.update(Stein=11,Spitzhacke=1)
        limit(w,p,"Spitzhacke")
        self.assertTrue(w.command(p,"Stein holen",auto=True))
        w.move(p,0)
        self.assertTrue(p.cave)
        w.mine_decision(p)
        self.assertEqual(p.task,"Fund")
        self.assertEqual(p.target.kind,"Stein")
        for _ in range(450):
            if p.task!="Fund":
                break
            w.move(p,1)
        self.assertEqual(p.bag["Stein"],12)
        w.mine_decision(p)
        self.assertEqual(p.task,"Verlassen")

    def test_leere_steingrube_weiter_auf_zweiter_ebene_suchen(self):
        w=self.w
        p=w.people[0]
        p.pos=CAVE
        p.bag["Spitzhacke"]=1
        self.assertTrue(w.command(p,"Stein holen",auto=True))
        w.move(p,0)
        floor=w.mine.floors[0]
        self.assertIsNotNone(w.mine.sink(0,p.pos))
        for node in w.entrance_nodes:
            if node.kind=="Stein":
                node.depleted=True
        with patch.object(floor,"wall",return_value=None):
            w.mine_decision(p)
        self.assertEqual(p.task,"Hinab")
        for _ in range(25):
            if p.depth==1:
                break
            w.move(p,1)
        self.assertEqual(p.depth,1)
        self.assertEqual(p.bag["Stein"],0)
        w.mine_decision(p)
        self.assertIn(p.task,("Fund","Wand"))
