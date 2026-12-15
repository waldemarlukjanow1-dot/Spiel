"""Synthetisiert die Tonspur passend zu den Simulationsereignissen (keine fremden Samples).

Aus der Referenz gemessen:
- Ticken des Mechanismus alle 0,52 s (Viertel eines Arm-Zyklus), Klick mit Tonanteilen ~720 Hz / 2,2 kHz
- dumpfe, tiefe Schläge, wenn Bälle von den Armen getroffen werden
- splitterndes Rauschen (~0,9 s Abklingen) beim Zerplatzen
"""
import math
import numpy as np
import sim

SR = 48000


def _huelle(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def tick(rng):
    n = int(0.06 * SR); t = np.arange(n) / SR
    s = (0.6 * np.sin(2 * np.pi * 720 * t) + 0.45 * np.sin(2 * np.pi * 2250 * t + 1.0)) * _huelle(n, 0.012)
    s += 0.25 * rng.standard_normal(n) * _huelle(n, 0.002)
    return s * 0.35


def schlag(staerke, rng):
    n = int(0.16 * SR); t = np.arange(n) / SR
    f = 170 * np.exp(-t / 0.05) + 75
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * _huelle(n, 0.045)
    s += 0.15 * rng.standard_normal(n) * _huelle(n, 0.004)
    return s * min(1.0, 0.25 + 0.5 * staerke)


def splittern(rng):
    n = int(1.2 * SR); t = np.arange(n) / SR
    rausch = rng.standard_normal(n)
    # Hochpass-artig: Differenz -> heller, glasiger Charakter
    hell = np.diff(np.r_[0, rausch]) * 0.6 + rausch * 0.25
    s = hell * _huelle(n, 0.14)
    # Glas-"Pings"
    for _ in range(14):
        st = int(rng.uniform(0, 0.25) * SR); fr = rng.uniform(2500, 7500)
        m = n - st
        s[st:] += 0.18 * np.sin(2 * np.pi * fr * np.arange(m) / SR) * _huelle(m, rng.uniform(0.02, 0.08))
    # tiefer Wumms
    s += 0.9 * np.sin(2 * np.pi * (55 + 40 * np.exp(-t / 0.08)) * t) * _huelle(n, 0.12)
    return s * 0.55


def tonspur(ereignisse, dauer):
    rng = np.random.default_rng(3)
    out = np.zeros(int(dauer * SR) + SR)

    def lege(sig, t):
        i = int(t * SR)
        if i >= len(out):
            return
        m = min(len(sig), len(out) - i)
        out[i:i + m] += sig[:m]

    # Ticken: Phase so, dass Ticks auf die Arm-Zyklen fallen (wie in der Referenz)
    viertel = sim.ZYKLUS / 4
    t = (sim.ERSTES_PLATZEN + 0.99) % viertel
    while t < dauer:
        lege(tick(rng), t)
        t += viertel
    letzter = -1.0
    for e in ereignisse:
        # Nur kräftige Treffer (z. B. beim Einklemmen) - wie in der Referenz wenige, dumpfe Schläge
        if e.art == "arm" and e.staerke > 1.6 and e.t - letzter > 0.12:
            lege(schlag(e.staerke, rng), e.t)
            letzter = e.t
        elif e.art == "platzen":
            lege(splittern(rng), e.t)
    out = out[:int(dauer * SR)]
    out /= max(1e-9, np.abs(out).max()) / 0.9
    return np.stack([out, out], 1)
