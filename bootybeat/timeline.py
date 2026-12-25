"""Zentrale Zeitachse: BPM, Rhythmus-Muster, Akkorde.

Bild (Tiles, Anspannen) und Ton (Beat, Tile-Noten) lesen beide NUR von hier,
dadurch sind sie zwangsläufig synchron.
"""
import math

BPM = 120
BEAT = 60.0 / BPM              # 0,5 s
TAKTE = 10
DAUER = TAKTE * 4 * BEAT       # 20 s, endet nahtlos am Anfang (Loop)

L, R, B = "L", "R", "B"        # linke Backe, rechte Backe, beide
KURZ = 0.11                    # so lange dauert ein kurzer, knackiger Kick (s)

# Pro Takt: (Spur, Schlag im Takt, Länge in Schlägen; 0 = kurz)
MUSTER = [
    # 1-2: einfach, sofort verständlich
    [(L, 0, 0), (R, 1, 0), (L, 2, 0), (B, 3, 0.5)],
    [(R, 0, 0), (L, 1, 0), (R, 2, 0), (B, 3, 0.75)],
    # 3-4: lange Halte, Doppel-Taps, erste Wechsel
    [(L, 0, 1), (R, 1, 1), (B, 2, 0), (B, 2.5, 0), (L, 3, 0), (R, 3.5, 0)],
    [(L, 0, 0), (R, 0.5, 0), (L, 1, 0), (R, 1.5, 0), (B, 2, 1), (R, 3.5, 0)],
    # 5-6: Triolen, Doppel, Kombinationen
    [(L, 0, 0), (L, 1 / 3, 0), (L, 2 / 3, 0), (R, 1, 0), (R, 4 / 3, 0), (R, 5 / 3, 0),
     (B, 2, 1), (L, 3, 0), (R, 3.5, 0)],
    [(L, 0, 0), (L, 0.25, 0), (R, 0.5, 0), (R, 0.75, 0), (B, 1, 0.5), (R, 2, 1),
     (L, 3, 0), (L, 3.25, 0), (B, 3.5, 0)],
    # 7: schnelle 16tel-Wechsel
    [(L, 0, 0), (R, 0.25, 0), (L, 0.5, 0), (R, 0.75, 0), (L, 1, 0), (R, 1.25, 0),
     (L, 1.5, 0), (R, 1.75, 0), (B, 2, 0), (B, 2.5, 0),
     (L, 3, 0), (R, 3.25, 0), (L, 3.5, 0), (R, 3.75, 0)],
    # 8: langer Halt, dann PAUSE (Spannung) vor dem Drop
    [(B, 0, 1.5)],
    # 9: Drop - schnell und unerwartet
    [(B, 0, 0.5), (R, 0.75, 0), (L, 1, 0), (L, 1.25, 0), (R, 1.5, 0), (B, 2, 0),
     (L, 2.5, 0), (R, 2.75, 0), (B, 3, 0), (R, 10 / 3, 0), (L, 11 / 3, 0)],
    # 10: Finale: Wirbel + langes, gemeinsames Anspannen bis zum Loop-Punkt
    [(L, 0, 0), (R, 0.25, 0), (L, 0.5, 0), (R, 0.75, 0), (B, 1, 0), (R, 1.5, 0),
     (L, 1.75, 0), (B, 2, 2)],
]

# Akkord je Takt (Tonklassen, 0 = C) und Bass-Grundton (MIDI)
AM, F, C, G = (9, 0, 4), (5, 9, 0), (0, 4, 7), (7, 11, 2)
AKKORDE = [AM, F, C, G, AM, F, C, G, AM, G]
BASS = {AM: 45, F: 41, C: 48, G: 43}

DROP = 8 * 4 * BEAT                       # Takt 9 beginnt
PAUSE = (7 * 4 + 2) * BEAT, 8 * 4 * BEAT  # Break in Takt 8


def _note(tonklassen, idx, oktave_basis):
    pc = tonklassen[idx % len(tonklassen)]
    return oktave_basis + pc


def ereignisse():
    """Alle Anspann-Ereignisse mit Zeit, Dauer und Ton (für Bild und Ton)."""
    out = []
    for takt, muster in enumerate(MUSTER):
        akk = AKKORDE[takt]
        for i, (spur, schlag, laenge) in enumerate(muster):
            t0 = (takt * 4 + schlag) * BEAT
            t1 = t0 + max(laenge * BEAT, KURZ)
            noten = []
            if spur in (L, B):
                noten.append(_note(akk, i, 60))          # tiefe Note = links
            if spur in (R, B):
                noten.append(_note(akk, i + 1, 72))      # hohe Note = rechts
            out.append(dict(spur=spur, t0=t0, t1=t1, lang=laenge > 0, takt=takt, noten=noten,
                            stark=(spur == B) or abs(t0 - DROP) < 1e-6))
    return out


def easeOutCubic(x):
    return 1 - (1 - x) ** 3


def easeInOut(x):
    return 0.5 - 0.5 * math.cos(math.pi * x)


def anspannung(evs, seite, t):
    """0..1: wie stark die linke ('L') bzw. rechte ('R') Backe zur Zeit t angespannt ist.
    Schnell anspannen, kurz halten, kontrolliert lösen. Zeit läuft im Kreis (Loop)."""
    wert = 0.0
    for e in evs:
        if e["spur"] not in (seite, B):
            continue
        for versatz in (-DAUER, 0.0, DAUER):
            t0, t1 = e["t0"] + versatz, e["t1"] + versatz
            if t < t0 or t > t1 + 0.3:
                continue
            a = 0.06 if e["lang"] else 0.035
            rel = 0.2 if e["lang"] else 0.13

            def hoch(x):
                return easeOutCubic(min(1.0, max(0.0, (x - t0) / a)))
            if t <= t1:
                w = hoch(t)
            else:
                w = hoch(t1) * (1 - easeInOut(min(1.0, (t - t1) / rel)))
            wert = max(wert, w)
    return wert
