"""Zentrale Zeitachse: BPM, Rhythmus-Muster, Akkorde.

Bild (Tiles, Anspannen) und Ton (Beat, Tile-Noten) lesen beide NUR von hier,
dadurch sind sie zwangsläufig synchron.
"""
import math

BPM = 90                       # v2: deutlich langsamer, zum Mitmachen
BEAT = 60.0 / BPM              # 0,667 s
TAKTE = 14
VORLAUF = 2 * BEAT             # 1,33 s Einzähler: erste Tiles fallen schon sichtbar
SPIEL_ENDE = VORLAUF + TAKTE * 4 * BEAT  # 38,67 s: letzter Halt endet, Musik stoppt
DAUER = 43.5                   # danach: Plot-Twist (Umdrehen + 🤨)

L, R, B = "L", "R", "B"        # linke Backe, rechte Backe, beide
KURZ = 0.25                    # kurzer Kick, gut sichtbar und mitmachbar (s)

# Pro Takt: (Spur, Schlag im Takt, Länge in Schlägen; 0 = kurz)
# Fast nur Viertel und Halbe, selten Achtel, Pausen zum Erholen.
MUSTER = [
    # 0-5 s: Einstieg
    [(L, 0, 0), (R, 2, 0)],
    [(L, 0, 0), (R, 1, 0), (L, 2, 0), (R, 3, 0)],
    # 5-16 s: einfache Kombinationen, erste Halte
    [(B, 0, 0), (B, 2, 1)],
    [(L, 0, 1.5), (R, 2, 1.5)],
    [(L, 0, 0), (R, 1, 0), (B, 2, 0)],
    [(R, 0, 0), (L, 1, 0), (B, 2, 1.5)],
    # 16-24 s: abwechslungsreicher (Doppel, Achtel)
    [(L, 0, 0), (L, 0.5, 0), (R, 2, 0), (R, 2.5, 0)],
    [(B, 0, 2)],                                      # langer Halt + Erholung
    [(L, 0, 0), (R, 1, 0), (L, 2, 0), (B, 3, 0)],
    # 24-32 s: lange Halte, Pausen, Kombinationen
    [(R, 0, 0), (R, 1, 1), (L, 2.5, 1.25)],
    [(L, 0, 0), (R, 1, 0), (L, 1.5, 0), (R, 2, 0), (B, 3, 0.75)],
    [(B, 2, 2)],                                      # Pause, dann langer Halt
    # 32-37 s: Finale
    [(L, 0, 0), (R, 1, 0), (L, 2, 0), (R, 2.5, 0), (B, 3, 0)],
    [(L, 0, 0), (R, 1, 0), (B, 2, 2)],
]

# Akkord je Takt (Tonklassen, 0 = C) und Bass-Grundton (MIDI)
AM, F, C, G = (9, 0, 4), (5, 9, 0), (0, 4, 7), (7, 11, 2)
AKKORDE = [AM, F, C, G] * 3 + [AM, G]
BASS = {AM: 45, F: 41, C: 48, G: 43}

DROP = VORLAUF + 12 * 4 * BEAT                                 # Finale beginnt (Takt 13)
PAUSE = VORLAUF + 11 * 4 * BEAT, VORLAUF + (11 * 4 + 2) * BEAT  # Break in Takt 12

# Plot-Twist (Sekunden)
T_DREH0, T_DREH1 = SPIEL_ENDE + 0.6, SPIEL_ENDE + 1.6     # kurze Stille, dann Umdrehen
T_ZOOM0, T_ZOOM1 = T_DREH1, T_DREH1 + 0.6                # Kamera fährt aufs Gesicht
T_BRAUE0, T_BRAUE1 = T_ZOOM1 + 0.15, T_ZOOM1 + 0.85      # Augenbraue geht langsam hoch
# danach ~1,9 s 🤨 halten
VERSAETZE = (0.0,)                         # kein Loop mehr (Ende = Pointe)


def _note(tonklassen, idx, oktave_basis):
    pc = tonklassen[idx % len(tonklassen)]
    return oktave_basis + pc


def ereignisse():
    """Alle Anspann-Ereignisse mit Zeit, Dauer und Ton (für Bild und Ton)."""
    out = []
    for takt, muster in enumerate(MUSTER):
        akk = AKKORDE[takt]
        for i, (spur, schlag, laenge) in enumerate(muster):
            t0 = VORLAUF + (takt * 4 + schlag) * BEAT
            t1 = t0 + max(laenge * BEAT, KURZ)
            noten = []
            if spur in (L, B):
                noten.append(_note(akk, i, 60))          # tiefe Note = links
            if spur in (R, B):
                noten.append(_note(akk, i + 1, 72))      # hohe Note = rechts
            out.append(dict(spur=spur, t0=t0, t1=t1, lang=laenge > 0, takt=takt, noten=noten,
                            stark=(spur == B)))
    return out


def easeOutCubic(x):
    return 1 - (1 - x) ** 3


def easeInOut(x):
    return 0.5 - 0.5 * math.cos(math.pi * x)


def anspannung(evs, seite, t):
    """0..1: wie stark die linke ('L') bzw. rechte ('R') Backe zur Zeit t angespannt ist.
    Schnell anspannen, kurz halten, kontrolliert lösen. """
    wert = 0.0
    for e in evs:
        if e["spur"] not in (seite, B):
            continue
        for versatz in VERSAETZE:
            t0, t1 = e["t0"] + versatz, e["t1"] + versatz
            if t < t0 or t > t1 + 0.3:
                continue
            a = 0.08 if e["lang"] else 0.06
            rel = 0.25 if e["lang"] else 0.2

            def hoch(x):
                return easeOutCubic(min(1.0, max(0.0, (x - t0) / a)))
            if t <= t1:
                w = hoch(t)
            else:
                w = hoch(t1) * (1 - easeInOut(min(1.0, (t - t1) / rel)))
            wert = max(wert, w)
    return wert
