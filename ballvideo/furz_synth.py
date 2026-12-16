#!/usr/bin/env python3
"""Erzeugt einen eigenen Furz-Sound per Synthese (keine fremde Aufnahme, frei nutzbar).

    python furz_synth.py -o sounds/furz_synth.wav [--seed 3] [--sekunden 4.6]

Aufbau: kurzes "pft", dann ein langer, flatternder Haupt-Furz, der tiefer wird,
am Ende ein paar nachgeschobene Spritzer.
Klang: unregelmäßige Pulsfolge (flatternde Klappe) -> Resonanzen ~180/420 Hz,
dazu feuchtes Rauschen und Knistern.
"""
import argparse

import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100


def puls_quelle(f0, rng, haerte):
    """Pulsfolge mit Jitter: jede Periode ein kurzer, schief abklingender Stoß."""
    n = len(f0)
    out = np.zeros(n)
    i = 0.0
    while i < n:
        k = int(i)
        f = max(25.0, f0[k] * (1 + rng.normal(0, 0.06)))      # Jitter
        per = SR / f
        laenge = int(per)
        t = np.arange(laenge) / per                            # 0..1 innerhalb der Periode
        offen = rng.uniform(0.35, 0.6)                         # Anteil "offen"
        form = np.where(t < offen, np.clip(np.sin(np.pi * t / offen), 0, 1) ** haerte, 0.0)
        form *= rng.uniform(0.75, 1.15)                        # Shimmer
        ende = min(n, k + laenge)
        out[k:ende] += form[:ende - k]
        i += per
    return out


def resonanz(x, f, q):
    b, a = signal.iirpeak(f, q, fs=SR)
    return signal.lfilter(b, a, x)


def segment(dauer, f_start, f_ende, rng, flattern=14.0, staerke=1.0, haerte=1.6):
    n = int(dauer * SR)
    t = np.arange(n) / SR
    # Tonhöhe: Gleiten + Zittern + langsames Wandern
    wander = np.cumsum(rng.normal(0, 1, n)) / np.sqrt(SR) * 6
    f0 = np.geomspace(f_start, f_ende, n) * (1 + 0.07 * np.sin(2 * np.pi * 5.5 * t)) + wander
    quelle = puls_quelle(f0, rng, haerte)
    quelle = signal.lfilter([1, -1], [1, -0.995], quelle)      # Gleichanteil raus
    klang = (1.0 * resonanz(quelle, 180, 2.2) + 0.55 * resonanz(quelle, 420, 3.0)
             + 0.25 * resonanz(quelle, 900, 4.0) + 0.35 * quelle)
    # feuchtes Rauschen, an die Pulse gekoppelt
    rausch = rng.normal(0, 1, n)
    bb, ab = signal.butter(2, [350, 2600], btype="band", fs=SR)
    rausch = signal.lfilter(bb, ab, rausch) * np.abs(quelle) * 0.9
    # Knistern: kurze Klicks
    knister = np.zeros(n)
    for k in rng.integers(0, n, int(dauer * 18)):
        m = min(n - k, 300)
        knister[k:k + m] += rng.normal(0, 1, m) * np.exp(-np.arange(m) / 40) * rng.uniform(0.2, 0.7)
    x = klang + rausch + knister * 0.25
    # Hüllkurve: weicher Einsatz, Flattern, Ausklingen
    flat = 1 - 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(flattern * (1 + 0.3 * rng.normal(0, 1, n) / 40)) / SR))
    att = np.minimum(1, t / 0.02)
    rel = np.minimum(1, (dauer - t) / min(0.08, dauer / 3))
    huell = att * rel * flat * np.linspace(1.0, 0.7, n) * staerke
    return x * huell


def erzeuge(sekunden=4.6, seed=3):
    rng = np.random.default_rng(seed)
    out = np.zeros(int(sekunden * SR) + SR)

    def lege(t0, seg):
        k = int(t0 * SR)
        out[k:k + len(seg)] += seg[:len(out) - k]

    lege(0.00, segment(0.16, 120, 105, rng, staerke=0.45, haerte=2.5))        # pft
    lege(0.32, segment(2.9, 105, 58, rng, flattern=12, staerke=1.0))         # Haupt-Furz
    t = 3.30
    for dauer, st, f in [(0.18, 0.75, 75), (0.11, 0.55, 88), (0.22, 0.65, 62), (0.08, 0.4, 95), (0.14, 0.35, 70)]:
        lege(t, segment(dauer, f, f * 0.85, rng, flattern=20, staerke=st, haerte=2.0))   # Spritzer
        t += dauer + rng.uniform(0.07, 0.16)
    out = out[:int(sekunden * SR)]
    hp_b, hp_a = signal.butter(2, 35, btype="high", fs=SR)
    lp_b, lp_a = signal.butter(4, 3500, fs=SR)
    out = signal.lfilter(lp_b, lp_a, signal.lfilter(hp_b, hp_a, out))
    out *= 10 ** (-1 / 20) / np.max(np.abs(out))                   # Spitze -1 dBFS
    return np.stack([out, out], axis=1).astype(np.float32)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output", default="sounds/furz_synth.wav")
    ap.add_argument("--sekunden", type=float, default=4.6)
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    sf.write(a.output, erzeuge(a.sekunden, a.seed), SR)
    print("Fertig:", a.output)
