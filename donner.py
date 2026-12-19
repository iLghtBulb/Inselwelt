"""Leises Donnergrollen aus gefiltertem Rauschen und versetzten Echos."""

from array import array
from io import BytesIO
from math import exp
from random import Random
import wave

import pygame as pg


def _grollen():
    rate = 16000
    zufall = Random(865)
    klang = []
    hoch = tief = bass = 0.0
    for i in range(2 * rate):
        t = i / rate
        rauschen = zufall.uniform(-1, 1)
        # Die beiden Tiefpässe dämpfen das Zischen. Subbass unter 25 Hz abziehen.
        hoch += 0.16 * (rauschen - hoch)
        tief += 0.045 * (hoch - tief)
        bass += 0.01 * (tief - bass)
        grollen = (tief - bass) * exp(-2.2 * t)
        knall = (hoch - tief) * 0.48 * exp(-12 * t)
        klang.append((grollen + knall) * min(1.0, t / 0.018))

    for zeit, staerke in ((0.14, 0.48), (0.32, 0.55), (0.71, 0.27)):
        abstand = round(rate * zeit)
        for i in range(len(klang) - 1, abstand - 1, -1):
            klang[i] += klang[i - abstand] * staerke

    pegel = 30000 / max(map(abs, klang))
    pcm = array("h", (round(wert * pegel * min(1, (len(klang) - 1 - i) / 4000))
                      for i, wert in enumerate(klang)))
    # Der WAV-Header erlaubt pygame die Anpassung an den vorhandenen Mixer.
    puffer = BytesIO()
    with wave.open(puffer, "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "NONE"))
        stream.writeframes(pcm.tobytes())
    puffer.seek(0)
    return pg.mixer.Sound(file=puffer)


class Donner:
    def __init__(self):
        self.ton = None
        try:
            if not pg.mixer.get_init():
                pg.mixer.init()
            self.ton = _grollen()
            self.ton.set_volume(0.23)
        except pg.error:
            # Das Spiel funktioniert auch ohne verfügbares Audiogerät.
            self.ton = None

    def play(self):
        if self.ton and pg.mixer.get_init() and not self.ton.get_num_channels():
            self.ton.play()

    def stop(self):
        if self.ton and pg.mixer.get_init():
            self.ton.stop()
