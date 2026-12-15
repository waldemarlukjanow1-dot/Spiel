#!/usr/bin/env python3
"""TikTok-Stimme: Text rein, fertige Audiodatei (MP3 oder WAV) raus.

Beispiel:
    python sprich.py "Dein Text hier" -o video1.mp3
    python sprich.py -i skript.txt -o video2.wav

Ablauf:
 1. Text in Abschnitte von bis zu ~2 Sätzen teilen (lange Abschnitte = natürlicher Fluss)
 2. Jeden Abschnitt mit Chatterbox Multilingual (Deutsch) erzeugen,
    Klangfarbe/Sprechweise aus der CC0-Referenz (Thorsten-Voice)
 3. Abschnitte mit weichen Übergängen, leicht unregelmäßigen Pausen und
    leisem Raumklang statt digitaler Stille verbinden
 3b. Jeden Abschnitt per Spracherkennung prüfen, bei Versprechern neu erzeugen
 4. Tempo nur behutsam angleichen (starke Streckung klingt nach Roboter)
 5. Sanftes Mastering für Social Media (-14 LUFS)
"""
import argparse, os, random, re, subprocess, sys, tempfile

import numpy as np
import soundfile as sf

HIER = os.path.dirname(os.path.abspath(__file__))
STANDARD_REFERENZ = os.path.join(HIER, "referenz_tief_cc0.wav")

PROFIL = {
    "wpm": 190,                    # Ziel: Wörter pro Minute inkl. Pausen
    "pause_satz": (0.28, 0.45),    # Sekunden zwischen Abschnitten
}

# Nachträgliche Tempoänderung klein halten: alles über ~10 % erzeugt
# hörbare Artefakte (metallisch, "Roboter").
TEMPO_GRENZEN = (0.95, 1.05)

EINSTELLUNGEN = {
    "exaggeration": 0.6,   # Ausdrucksstärke (0.5 = neutral)
    "cfg_weight": 0.5,     # Bindung an Text/Referenz
    "temperature": 0.9,    # etwas Variation = menschlicher
    "max_woerter": 28,     # Wörter pro Abschnitt
}


def teile_text(text, max_woerter=EINSTELLUNGEN["max_woerter"]):
    """Fasst Sätze zu Abschnitten zusammen, ohne max_woerter zu überschreiten."""
    text = re.sub(r"\s+", " ", text.strip())
    saetze = [s.strip() for s in re.findall(r"[^.!?…]+[.!?…]*", text) if s.strip()]
    abschnitte, aktuell = [], []
    for s in saetze:
        n = len(s.split())
        if aktuell and len(" ".join(aktuell).split()) + n > max_woerter:
            abschnitte.append(" ".join(aktuell))
            aktuell = []
        aktuell.append(s)
    if aktuell:
        abschnitte.append(" ".join(aktuell))
    # Überlange Einzelsätze an Kommas teilen
    ergebnis = []
    for a in abschnitte:
        if len(a.split()) > max_woerter + 8 and "," in a:
            teile = [t.strip() for t in a.split(",") if t.strip()]
            puffer = ""
            for t in teile:
                kandidat = f"{puffer}, {t}" if puffer else t
                if puffer and len(kandidat.split()) > max_woerter:
                    ergebnis.append(puffer + ",")
                    puffer = t
                else:
                    puffer = kandidat
            ergebnis.append(puffer)
        else:
            ergebnis.append(a)
    return ergebnis


def schneide(wav, sr, schwelle=0.012):
    """Stille am Rand entfernen, dabei Ein-/Ausklang stehen lassen."""
    idx = np.where(np.abs(wav) > schwelle)[0]
    if len(idx) == 0:
        return wav
    a = max(0, idx[0] - int(0.04 * sr))
    b = min(len(wav), idx[-1] + int(0.12 * sr))
    return wav[a:b]


def blende(wav, sr, ms=12):
    n = min(int(sr * ms / 1000), len(wav) // 2)
    if n > 0:
        r = np.linspace(0, 1, n, dtype=wav.dtype)
        wav = wav.copy()
        wav[:n] *= r
        wav[-n:] *= r[::-1]
    return wav


def raumklang(n, pegel_db=-70):
    """Leises, gefiltertes Rauschen: echte Aufnahmen sind nie digital still."""
    x = np.random.randn(n).astype(np.float32)
    x = np.convolve(x, np.ones(8) / 8, mode="same")  # weicher, weniger Zischen
    return x / (np.abs(x).max() + 1e-9) * (10 ** (pegel_db / 20))


_WHISPER = None


def verstaendlichkeit(wav, sr, soll):
    """0..1: wie gut die Spracherkennung den Solltext wiedererkennt.
    Gibt None zurück, wenn faster-whisper nicht installiert ist."""
    global _WHISPER
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    import difflib
    if _WHISPER is None:
        _WHISPER = WhisperModel("small", device="cpu", compute_type="int8")
    x = np.interp(np.arange(0, len(wav), sr / 16000), np.arange(len(wav)), wav).astype(np.float32)
    segs, _ = _WHISPER.transcribe(x, language="de", beam_size=5)
    ist = " ".join(s.text for s in segs)
    norm = lambda t: re.sub(r"[^a-zäöüß ]", "", t.lower().replace("-", " ")).split()
    return difflib.SequenceMatcher(None, " ".join(norm(soll)), " ".join(norm(ist))).ratio()


def lade_modell():
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    geraet = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Lade Modell ({geraet}) …", file=sys.stderr)
    return ChatterboxMultilingualTTS.from_pretrained(device=geraet)


def erzeuge(tts, text, ausgabe, referenz=STANDARD_REFERENZ, tempo=1.0,
            ausdruck=EINSTELLUNGEN["exaggeration"], cfg=EINSTELLUNGEN["cfg_weight"],
            temp=EINSTELLUNGEN["temperature"], max_woerter=EINSTELLUNGEN["max_woerter"],
            seed=None, tempo_angleichen=True, versuche=3, schwelle=0.93):
    import torch
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
    sr = tts.sr

    teile = []
    abschnitte = teile_text(text, max_woerter)
    for n, abschnitt in enumerate(abschnitte, 1):
        print(f"[{n}/{len(abschnitte)}] {abschnitt}", file=sys.stderr)
        # Mehrere Versuche: Versprecher/verschluckte Wörter automatisch aussortieren
        bester, beste_note = None, -1.0
        for v in range(1, max(1, versuche) + 1):
            wav = tts.generate(abschnitt, language_id="de", audio_prompt_path=referenz,
                               exaggeration=ausdruck, cfg_weight=cfg, temperature=temp)
            wav = blende(schneide(wav.squeeze().cpu().numpy().astype(np.float32), sr), sr)
            note = verstaendlichkeit(wav, sr, abschnitt) if versuche > 1 else None
            if note is None:
                bester = wav
                break
            print(f"    Versuch {v}: Verständlichkeit {note:.0%}", file=sys.stderr)
            if note > beste_note:
                bester, beste_note = wav, note
            if note >= schwelle:
                break
        teile.append(bester)
        if n < len(abschnitte):
            teile.append(np.zeros(int(random.uniform(*PROFIL["pause_satz"]) * sr), np.float32))
    roh = np.concatenate(teile)
    roh = roh + raumklang(len(roh))

    woerter = len(re.findall(r"\w+", text))
    ist_wpm = woerter / (len(roh) / sr) * 60
    faktor = tempo
    if tempo_angleichen:
        faktor *= min(max(PROFIL["wpm"] / ist_wpm, TEMPO_GRENZEN[0]), TEMPO_GRENZEN[1])
    print(f"Ist {ist_wpm:.0f} Wörter/min -> Tempo x{faktor:.2f}", file=sys.stderr)

    filter_ = []
    if abs(faktor - 1) > 0.005:
        filter_.append(f"rubberband=tempo={faktor:.4f}:formant=preserved:pitchq=quality:window=short")
    filter_ += [
        "highpass=f=70",
        "equalizer=f=160:t=q:w=1:g=1.5",
        "equalizer=f=4000:t=q:w=1.5:g=1.5",
        "acompressor=threshold=-22dB:ratio=2.5:attack=10:release=120:makeup=1.5",
        "loudnorm=I=-14:TP=-1.5:LRA=7",
    ]
    endung = os.path.splitext(ausgabe)[1].lower()
    codec = ["-c:a", "pcm_s24le"] if endung == ".wav" else ["-b:a", "256k"]
    with tempfile.TemporaryDirectory() as tmp:
        rohpfad = os.path.join(tmp, "roh.wav")
        sf.write(rohpfad, roh, sr, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", rohpfad,
                        "-af", ",".join(filter_), "-ar", "48000", *codec, ausgabe], check=True)
    print(f"Fertig: {ausgabe}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="?", help="Zu sprechender Text")
    ap.add_argument("-i", "--input", help="Textdatei statt Text")
    ap.add_argument("-o", "--output", default="ausgabe.mp3", help=".mp3 oder .wav")
    ap.add_argument("--referenz", default=STANDARD_REFERENZ)
    ap.add_argument("--tempo", type=float, default=1.0, help="zusätzlicher Tempofaktor, z. B. 1.05")
    ap.add_argument("--ausdruck", type=float, default=EINSTELLUNGEN["exaggeration"])
    ap.add_argument("--cfg", type=float, default=EINSTELLUNGEN["cfg_weight"])
    ap.add_argument("--temp", type=float, default=EINSTELLUNGEN["temperature"])
    ap.add_argument("--max-woerter", type=int, default=EINSTELLUNGEN["max_woerter"])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--versuche", type=int, default=3,
                    help="Versuche pro Abschnitt; der verständlichste wird genommen (1 = aus)")
    ap.add_argument("--kein-tempo", action="store_true", help="Tempo nicht nachträglich ändern")
    args = ap.parse_args()

    text = open(args.input, encoding="utf-8").read() if args.input else args.text
    if not text:
        ap.error("Bitte Text oder --input angeben")
    tts = lade_modell()
    erzeuge(tts, text, args.output, referenz=args.referenz, tempo=args.tempo,
            ausdruck=args.ausdruck, cfg=args.cfg, temp=args.temp, max_woerter=args.max_woerter,
            seed=args.seed, tempo_angleichen=not args.kein_tempo, versuche=args.versuche)


if __name__ == "__main__":
    main()
