"""Tonspur aus den Original-Sounds des Referenzvideos (Ordner sounds/), passend zu den
Simulationsereignissen platziert.

- tick.wav        Ticken des Mechanismus, alle 0,52 s (Viertel eines Arm-Zyklus) wie im Original
- schlag.wav      dumpfer Schlag, wenn ein Ball von einem Arm getroffen oder gefangen wird
- quetschen.wav   Knacken/Splittern, wenn ein gequetschter Ball platzt
"""
import os
import numpy as np
import soundfile as sf

import sim

SR = 48000
ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")


def _lade(name):
    a, sr = sf.read(os.path.join(ORDNER, name), always_2d=True)
    if sr != SR:
        raise ValueError(f"{name}: {sr} Hz, erwartet {SR} Hz")
    return a


QUETSCH_HALBTOENE = 0.0   # > 0: Platz-/Quetschsound höher (Chipmunk-Effekt: schneller abgespielt)


def _hoeher(sig, halbtoene):
    """Wie schneller abspielen: Tonhöhe und Tempo steigen zusammen (Chipmunk)."""
    if not halbtoene:
        return sig
    f = 2 ** (halbtoene / 12)
    alt = np.arange(len(sig))
    neu = np.arange(0, len(sig) - 1, f)
    return np.stack([np.interp(neu, alt, sig[:, k]) for k in range(sig.shape[1])], axis=1)


def tonspur(ereignisse, dauer):
    tick, schlag, platz = _lade("tick.wav"), _lade("schlag.wav"), _lade("quetschen.wav")
    platz = _hoeher(platz, QUETSCH_HALBTOENE)
    out = np.zeros((int(dauer * SR) + SR, 2))

    def lege(sig, t, gain=1.0):
        i = int(t * SR)
        if 0 <= i < len(out):
            m = min(len(sig), len(out) - i)
            out[i:i + m] += sig[:m] * gain

    viertel = sim.ZYKLUS / 4
    t = (1.54 - sim.ARM_VERSATZ) % viertel   # Phase wie im Original (Tick bei 1,54 s), an die Arme gekoppelt
    while t < dauer:
        lege(tick, t)
        t += viertel

    letzter_schlag, letztes_platzen = -1.0, -1.0
    for e in ereignisse:
        if e.art == "gefangen" and e.t - letzter_schlag > 0.06:
            lege(schlag, e.t, 0.9)
            letzter_schlag = e.t
        elif e.art == "arm" and e.staerke > 1.6 and e.t - letzter_schlag > 0.12:
            lege(schlag, e.t, 0.5)
            letzter_schlag = e.t
        elif e.art == "platzen":
            # mehrere Bälle im selben Moment: ein kräftiger Sound statt Übersteuerung
            if e.t - letztes_platzen > 0.05:
                lege(platz, e.t)
                letztes_platzen = e.t
    out = out[:int(dauer * SR)]
    spitze = np.abs(out).max()
    if spitze > 0.98:
        out *= 0.98 / spitze
    return out
