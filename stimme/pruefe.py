#!/usr/bin/env python3
"""Qualitätsprüfung: vergleicht Aufnahmen mit dem Zielprofil.

    python pruefe.py aufnahme.mp3 [--text "Solltext"] [weitere.mp3 ...]

Misst Tonhöhe (Median, Lebendigkeit), Tempo, Pausen, Verständlichkeit
(Whisper-Transkript gegen Solltext) sowie Jitter/Shimmer (kleine natürliche
Schwankungen von Tonhöhe/Lautstärke). Jitter/Shimmer nur im Vergleich zur
Referenz lesen: Bei fließender, komprimierter Sprache liegen sie deutlich
höher als die Lehrbuchwerte für gehaltene Vokale.
"""
import argparse, difflib, re, subprocess

import numpy as np
import parselmouth

ZIEL = {"f0": 110, "lebendigkeit": 7.2, "wpm": 190, "pause": 0.37}


def lade(pfad, sr=16000):
    roh = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", pfad, "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(roh, np.float32)


def analysiere(pfad, modell, soll=None):
    a = lade(pfad)
    s = parselmouth.Sound(a.astype(np.float64), 16000)
    f = s.to_pitch(0.01, 60, 400).selected_array["frequency"]
    v = f[f > 0]
    from parselmouth.praat import call
    pp = call(s, "To PointProcess (periodic, cc)", 60, 400)
    jitter = call(pp, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3) * 100
    shimmer = call([s, pp], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6) * 100
    # Spektraler Schwerpunkt: niedriger = dunkler/voller Klang
    spek = np.abs(np.fft.rfft(a))
    freq = np.fft.rfftfreq(len(a), 1 / 16000)
    hell = float((spek * freq).sum() / spek.sum())
    segs, _ = modell.transcribe(a, language="de", word_timestamps=True)
    w = [x for sg in segs for x in sg.words]
    text = "".join(x.word for x in w).strip()
    dauer = w[-1].end - w[0].start if w else 1
    pausen = [b.start - x.end for x, b in zip(w, w[1:]) if b.start - x.end > 0.2]
    r = {
        "f0": float(np.median(v)),
        "lebendigkeit": float(np.std(12 * np.log2(v / np.median(v)))),
        "wpm": len(w) / dauer * 60,
        "pause": float(np.mean(pausen)) if pausen else 0.0,
        "jitter": jitter,
        "shimmer": shimmer,
        "hell": hell,
        "text": text,
    }
    if soll:
        norm = lambda t: re.findall(r"\w+", t.lower())
        r["genauigkeit"] = difflib.SequenceMatcher(None, norm(soll), norm(text)).ratio()
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dateien", nargs="+")
    ap.add_argument("--text")
    ap.add_argument("--modell", default="small")
    args = ap.parse_args()
    from faster_whisper import WhisperModel
    m = WhisperModel(args.modell, device="cpu", compute_type="int8")
    print(f"{'Datei':28} {'F0 Hz':>6} {'Lebend.':>7} {'W/min':>6} {'Pause':>6} {'Genau':>6} {'Jitter%':>7} {'Shim%':>6} {'Hell Hz':>7}")
    print(f"{'ZIEL':28} {ZIEL['f0']:6.0f} {ZIEL['lebendigkeit']:7.1f} {ZIEL['wpm']:6.0f} {ZIEL['pause']:6.2f}")
    for d in args.dateien:
        r = analysiere(d, m, args.text)
        g = f"{r['genauigkeit'] * 100:5.0f}%" if "genauigkeit" in r else "     -"
        print(f"{d[-28:]:28} {r['f0']:6.0f} {r['lebendigkeit']:7.1f} {r['wpm']:6.0f} {r['pause']:6.2f} {g} {r['jitter']:7.2f} {r['shimmer']:6.1f} {r['hell']:7.0f}")
        print(f"   gehört: {r['text']}")


if __name__ == "__main__":
    main()
