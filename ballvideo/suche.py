"""Sucht Startbedingungen, deren Zerplatz-Zeitpunkte dem Referenzvideo entsprechen.

Referenz: Zerplatzen bei ~1,1 s (1 Ball), ~5,3 s (3 Bälle), ~9,6 s (1 Ball);
dazwischen (bei ~3,2 s und ~7,4 s) schließen sich die Arme, ohne dass etwas platzt.
"""
import math, sys
from multiprocessing import Pool
import sim

ZYKLUS = 2 * math.pi / abs(sim.ARMS[0]["omega"] - sim.ARMS[1]["omega"])   # 2,09 s
ERSTES = 1.07
ERLAUBT = {0: (1, 1), 2: (2, 4), 4: (1, 2), 6: (1, 8)}  # Zyklus -> (min, max) Bälle


def zyklus_von(t):
    return round((t - ERSTES) / ZYKLUS)


def pruefe(param):
    seed, winkel = param
    s = sim.Simulation(seed=seed, start_winkel=winkel)
    n = int(15.0 * s.fps)
    for _ in range(n):
        s.schritt()
        for e in s.ereignisse:
            if e.art == "platzen" and zyklus_von(e.t) not in ERLAUBT:
                return None
        s.ereignisse = [e for e in s.ereignisse if e.art == "platzen"]
    zaehl = {}
    for e in s.ereignisse:
        k = zyklus_von(e.t)
        zaehl[k] = zaehl.get(k, 0) + 1
    for k, (lo, hi) in ERLAUBT.items():
        if not lo <= zaehl.get(k, 0) <= hi:
            return None
    return (seed, winkel, zaehl, len(s.baelle))


if __name__ == "__main__":
    params = [(sd, w / 10) for sd in range(int(sys.argv[1]), int(sys.argv[2])) for w in range(-31, 32, 4)]
    with Pool(4) as p:
        for r in p.imap_unordered(pruefe, params):
            if r:
                print("TREFFER", r, flush=True)
