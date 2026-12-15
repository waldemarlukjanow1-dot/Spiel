#!/usr/bin/env python3
"""TikTok-Stimme: Text rein, fertige MP3 raus.

Beispiel:
    python sprich.py "Dein Text hier" -o video1.mp3
    python sprich.py -i skript.txt -o video2.mp3

Ablauf:
 1. Text in Sätze/Phrasen teilen
 2. Jede Phrase mit Chatterbox Multilingual (Deutsch) erzeugen,
    Klangfarbe aus der CC0-Referenz (Thorsten-Voice)
 3. Natürliche, leicht unregelmäßige Pausen einfügen
 4. Tempo und Tonhöhe auf das Zielprofil bringen
 5. TikTok-Mastering (Kompression, -14 LUFS)
"""
import argparse, os, random, re, subprocess, sys, tempfile

import numpy as np
import soundfile as sf

HIER = os.path.dirname(os.path.abspath(__file__))

# Zielprofil, gemessen an der Referenz (KI-Stimme aus dem Beispielvideo)
PROFIL = {
    "wpm": 190,          # Wörter pro Minute
    "f0_median": 110.0,  # Hz, tiefe Männerstimme
    "pause_satz": (0.30, 0.42),   # Sekunden zwischen Sätzen
    "pause_phrase": (0.08, 0.16), # zwischen Phrasen innerhalb eines Satzes
}

MAX_STRECKUNG = 1.3  # stärker beschleunigen klingt künstlich

EINSTELLUNGEN = {
    "exaggeration": 0.65,  # Ausdrucksstärke (0.5 = neutral)
    "cfg_weight": 0.35,    # niedriger = lockerer, schnellerer Sprechfluss
    "temperature": 0.8,
}


def teile_text(text):
    """Teilt in Sätze; sehr lange Sätze zusätzlich an Kommas."""
    text = re.sub(r"\s+", " ", text.strip())
    saetze = re.findall(r"[^.!?…]+[.!?…]*", text)
    stuecke = []  # (text, ist_satzende)
    for s in (x.strip() for x in saetze):
        if not s:
            continue
        if len(s.split()) > 22 and "," in s:
            teile = [t.strip() for t in s.split(",") if t.strip()]
            for i, t in enumerate(teile):
                ende = i == len(teile) - 1
                stuecke.append((t if ende else t + ",", ende))
        else:
            stuecke.append((s, True))
    return stuecke


def kuerze_stille(wav, sr, schwelle=0.01):
    idx = np.where(np.abs(wav) > schwelle)[0]
    if len(idx) == 0:
        return wav
    a = max(0, idx[0] - int(0.02 * sr))
    b = min(len(wav), idx[-1] + int(0.06 * sr))
    return wav[a:b]


def median_f0(pfad):
    try:
        import parselmouth
    except ImportError:
        return None
    f = parselmouth.Sound(pfad).to_pitch(0.01, 60, 400).selected_array["frequency"]
    v = f[f > 0]
    return float(np.median(v)) if len(v) else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="?", help="Zu sprechender Text")
    ap.add_argument("-i", "--input", help="Textdatei statt Text")
    ap.add_argument("-o", "--output", default="ausgabe.mp3")
    ap.add_argument("--referenz", default=os.path.join(HIER, "referenz_thorsten_cc0.wav"))
    ap.add_argument("--tempo", type=float, default=1.0, help="zusätzlicher Tempofaktor, z. B. 1.1")
    ap.add_argument("--ausdruck", type=float, default=EINSTELLUNGEN["exaggeration"])
    ap.add_argument("--cfg", type=float, default=EINSTELLUNGEN["cfg_weight"])
    ap.add_argument("--temp", type=float, default=EINSTELLUNGEN["temperature"])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--kein-pitch", action="store_true", help="Tonhöhe nicht angleichen")
    args = ap.parse_args()

    text = open(args.input, encoding="utf-8").read() if args.input else args.text
    if not text:
        ap.error("Bitte Text oder --input angeben")
    tts = lade_modell()
    erzeuge(tts, text, args.output, referenz=args.referenz, tempo=args.tempo,
            ausdruck=args.ausdruck, cfg=args.cfg, temp=args.temp,
            seed=args.seed, pitch_angleichen=not args.kein_pitch)


def lade_modell():
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    geraet = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Lade Modell ({geraet}) …", file=sys.stderr)
    return ChatterboxMultilingualTTS.from_pretrained(device=geraet)


def erzeuge(tts, text, ausgabe, referenz=os.path.join(HIER, "referenz_thorsten_cc0.wav"),
            tempo=1.0, ausdruck=EINSTELLUNGEN["exaggeration"], cfg=EINSTELLUNGEN["cfg_weight"],
            temp=EINSTELLUNGEN["temperature"], seed=None, pitch_angleichen=True):
    import torch
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
    sr = tts.sr

    teile = []
    stuecke = teile_text(text)
    for n, (stueck, satzende) in enumerate(stuecke, 1):
        print(f"[{n}/{len(stuecke)}] {stueck}", file=sys.stderr)
        wav = tts.generate(
            stueck,
            language_id="de",
            audio_prompt_path=referenz,
            exaggeration=ausdruck,
            cfg_weight=cfg,
            temperature=temp,
        )
        wav = kuerze_stille(wav.squeeze().cpu().numpy(), sr)
        teile.append(wav)
        if n < len(stuecke):
            lo, hi = PROFIL["pause_satz"] if satzende else PROFIL["pause_phrase"]
            teile.append(np.zeros(int(random.uniform(lo, hi) * sr), dtype=wav.dtype))

    roh = np.concatenate(teile)
    with tempfile.TemporaryDirectory() as tmp:
        rohpfad = os.path.join(tmp, "roh.wav")
        sf.write(rohpfad, roh, sr)

        # Tempo: Ziel-Wörter/min aus Wortzahl und Sprechdauer
        woerter = len(re.findall(r"\w+", text))
        ist_wpm = woerter / (len(roh) / sr) * 60
        faktor = min(max(PROFIL["wpm"] / ist_wpm, 0.85), MAX_STRECKUNG) * tempo
        # Tonhöhe: Halbtöne Richtung Zielprofil (max. ±3)
        pitch = 1.0
        if pitch_angleichen:
            f0 = median_f0(rohpfad)
            if f0:
                ht = max(-3, min(3, 12 * np.log2(PROFIL["f0_median"] / f0)))
                pitch = 2 ** (ht / 12)
        print(f"Ist {ist_wpm:.0f} Wörter/min -> Tempo x{faktor:.2f}, Tonhöhe x{pitch:.3f}", file=sys.stderr)

        filter_ = (
            f"rubberband=tempo={faktor:.4f}:pitch={pitch:.4f}:formant=preserved,"
            "highpass=f=70,"
            "equalizer=f=180:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.5:g=2,"
            "acompressor=threshold=-20dB:ratio=3.5:attack=5:release=80:makeup=2,"
            "loudnorm=I=-14:TP=-1.5:LRA=4"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", rohpfad, "-af", filter_,
             "-ar", "44100", "-b:a", "192k", ausgabe],
            check=True,
        )
    print(f"Fertig: {ausgabe}", file=sys.stderr)


if __name__ == "__main__":
    main()
