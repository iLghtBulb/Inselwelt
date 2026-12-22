"""Reisebeschlüsse ohne Modellserver, mit echtem Schiff und echter Besatzung."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import expedition
import fernreise
from fuenfergruppe import erweitern
from regeln import DAY
from simulation import World


class Rat:
    def __init__(self):
        self.offen={}
        self.stimmen={}
        self.abgebrochen=[]

    def frage(self,w,key,thema,optionen,teilnehmer,lage):
        self.offen[key]=teilnehmer
        if key in self.stimmen:
            return dict(zip(self.offen.pop(key),self.stimmen.pop(key)))

    def abbruch(self,key):
        self.abgebrochen.append(key)
        self.offen.pop(key,None)
        self.stimmen.pop(key,None)


class FjordratTests(unittest.TestCase):
    def setUp(self):
        self.w=w=World(338)
        erweitern(w)
        self.rat=Rat()
        self.v=w.werft
        w.ki=SimpleNamespace(founders=tuple(w.people),rat=self.rat,begin=lambda *args:None,memory={})
        w.chest_pos=(0,120)
        w.chest.food=35
        for p in w.people:
            p.needs.eat(3)
            p.needs.drink("Bach")

    def schiff(self):
        w,v=self.w,self.v
        v.phase="Vorbereitung"
        v.site=fernreise.site(w)
        v.holz,v.stoff,v.proviant=100,400,expedition.VORRAT
        for p in w.people:
            p.pos=v.pos
        expedition.done(w,w.people[0],"Großschiff")
        self.assertIsNotNone(v.schiff)
        return v.schiff

    def test_ohne_modellantwort_keine_waehler_ersetzen(self):
        w,v=self.w,self.v
        w.people[0].manual=True
        w.people[1].born=w.time
        with patch.object(expedition,"_debate",side_effect=AssertionError):
            for _ in range(10):
                expedition.tick(w)
                w.time+=60
        self.assertEqual(self.rat.offen["reise"],w.people[2:])
        self.assertFalse(v.aktiv or v.site or v.messages)
        self.rat.stimmen["reise"]=["Vorbereiten","Absagen","Vorbereiten"]
        expedition.tick(w)
        self.assertTrue(v.aktiv and v.site)
        self.assertFalse(v.messages)

    def test_keine_vorbereitung_gegen_den_rat(self):
        w,v=self.w,self.v
        self.rat.stimmen["reise"]=["Vorbereiten"]*2+["Später beraten"]*3
        expedition.tick(w)
        self.assertFalse(v.aktiv or v.site or v.proviant)
        self.assertGreater(v.next,w.time+DAY)

    def test_nur_freiwillige_am_gewaehlten_tag_bei_sicherem_wetter(self):
        w,v=self.w,self.v
        b=self.schiff()
        expedition.tick(w)
        self.assertIn("abfahrt",self.rat.offen)
        self.assertFalse(v.crew)
        self.rat.stimmen["abfahrt"]=["Heute mitfahren","Absagen"]+["Morgen mitfahren"]*3
        expedition.tick(w)
        self.assertFalse(v.crew)
        self.assertEqual(v.freiwillige,tuple(w.people[2:]))
        w.time+=DAY
        w.weather="Gewitter"
        expedition.tick(w)
        self.assertFalse(v.crew)
        w.weather="Sonnig"
        w.people[2].manual=True
        expedition.tick(w)
        self.assertEqual(v.crew,tuple(w.people[3:]))
        for p in v.crew:
            w.move(p,1)
            w.move(p,40)
        self.assertEqual(b.occupants,v.crew)
        v.proviant-=1
        expedition.tick(w)
        self.assertFalse(b.voyage)
        v.proviant+=1
        w.weather="Gewitter"
        expedition.tick(w)
        self.assertFalse(b.voyage)
        w.weather="Regen"
        expedition.tick(w)
        self.assertEqual(v.phase,"Auf See")
        self.assertTrue(b.voyage)
        self.assertFalse(v.messages)

    def test_keine_ersatzcrew_und_kein_stiller_terminwechsel(self):
        w,v=self.w,self.v
        self.schiff()
        self.rat.stimmen["abfahrt"]=["Heute mitfahren"]*3+["Später beraten"]*2
        w.weather="Gewitter"
        expedition.tick(w)
        w.weather="Sonnig"
        w.people[1].manual=True
        w.people[2].needs.hearts=0
        expedition.tick(w)
        self.assertFalse(v.crew)
        w.time+=DAY
        w.people[1].manual=False
        expedition.tick(w)
        self.assertFalse(v.crew or v.freiwillige)
        self.assertIsNone(v.fahrtag)

    def test_beratung_bei_proviantverlust_abbrechen_und_absage_beachten(self):
        w,v=self.w,self.v
        self.schiff()
        expedition.tick(w)
        v.proviant-=1
        expedition.tick(w)
        self.assertIn("abfahrt",self.rat.abgebrochen)
        v.proviant+=1
        self.rat.stimmen["abfahrt"]=["Absagen"]*5
        expedition.tick(w)
        self.assertEqual(v.phase,"Idee")
        self.assertEqual(w.chest.food,35+expedition.VORRAT)
        self.assertFalse(v.proviant or v.crew)

    def test_neue_beratung_nach_heimkehr_noch_im_selben_jahr(self):
        w,v=self.w,self.v
        self.schiff()
        v.phase="Heimfahrt"
        v.crew=tuple(w.people[:2])
        expedition.tick(w)
        self.assertEqual(v.phase,"Zurück")
        self.assertTrue(w.time+DAY<v.next<365*DAY)
        w.time=v.next
        expedition.tick(w)
        self.assertIn("reise",self.rat.offen)
        self.assertFalse(v.messages)

    def test_klassisch_bleibt_der_bisherige_start(self):
        w,v=self.w,self.v
        w.ki=None
        self.schiff()
        expedition.tick(w)
        self.assertEqual(v.phase,"Zum Schiff")
        self.assertTrue(v.messages)
        self.assertFalse(self.rat.offen)
