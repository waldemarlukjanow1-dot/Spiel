#!/usr/bin/env python3
"""Erzeugt das 15-Sekunden-Testvideo (1080x1920, 60 fps, H.264 + AAC).

    python erstelle_video.py [-o ausgabe.mp4] [--sekunden 15] [--seed 1 --winkel 0.1]

Optional mit Bildwechsel: ab --wechsel Sekunden dreht sich --bild per Spin-Übergang
ins Bild und überdeckt alles; gleichzeitig startet --sound (Samples unverändert).
    python erstelle_video.py --bild taube.jpg --sound furz.mp4 --wechsel 10
"""
import argparse, copy, os, subprocess, sys, tempfile
import numpy as np
import soundfile as sf

import sim, render, audio, uebergang


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output", default="ball_test_15s.mp4")
    ap.add_argument("--sekunden", type=float, default=15.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--winkel", type=float, default=0.1)  # Startrichtung des ersten Balls
    ap.add_argument("--bild", help="Bild, das per Spin-Übergang alles überdeckt")
    ap.add_argument("--sound", help="Audio/Video, dessen Ton ab --wechsel unverändert läuft")
    ap.add_argument("--wechsel", type=float, default=10.0, help="Zeitpunkt des Übergangs (s)")
    ap.add_argument("--spin", type=float, default=0.7, help="Dauer der Spin-Transition (s)")
    ap.add_argument("--rand", type=int, default=40, help="Pixel, die vom Bildrand abgeschnitten werden")
    ap.add_argument("--versatz", type=float, default=0.0,
                    help="Arm-Stellung zeitlich verschieben (s), damit ein Quetschen auf den Schnitt fällt")
    ap.add_argument("--quetsch-halbtoene", type=float, default=0.0,
                    help="Quetsch-/Platzsound so viele Halbtöne höher (Chipmunk), z. B. 6")
    args = ap.parse_args()
    sim.ARM_VERSATZ = args.versatz
    audio.QUETSCH_HALBTOENE = args.quetsch_halbtoene
    mit_wechsel = bool(args.bild or args.sound)
    ende_baelle = args.wechsel if mit_wechsel else args.sekunden
    bild = uebergang.lade_bild(args.bild, render.B, render.H, args.rand) if args.bild else None

    s = sim.Simulation(seed=args.seed, start_winkel=args.winkel)
    r = render.Renderer()
    n = int(round(args.sekunden * s.fps))
    tmp = tempfile.mkdtemp()
    video = os.path.join(tmp, "v.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                           "-s", f"{render.B}x{render.H}", "-r", str(s.fps), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-profile:v", "high", "-movflags", "+faststart", video], stdin=subprocess.PIPE)
    effekte = []
    eingefroren = False
    for f in range(n):
        t = f / s.fps
        if bild is not None and t >= args.wechsel + args.spin:
            ff.stdin.write(bild.tobytes())      # nur noch das Bild, keine Bälle mehr
            continue
        for idx, e in enumerate(s.ereignisse):
            if e.art == "platzen" and not any(e is x for x, _ in effekte):
                effekte.append((e, render.splitter_fuer(e, idx)))
        aktiv = [(e, sp) for e, sp in effekte if 0 <= t - e.t <= render.EFFEKT_DAUER]
        baelle = [(b.x, b.y, b.gen, b.id, b.geboren, b.quetsch, b.q_winkel) for b in s.baelle]
        rgba = render.Renderer.frame(r, t, baelle, aktiv)
        if bild is not None and t >= args.wechsel:
            rgba = uebergang.spin(rgba, bild, (t - args.wechsel) / args.spin)
        ff.stdin.write(rgba.tobytes())
        if f % 60 == 0:
            print(f"Frame {f}/{n}, Bälle {len(baelle)}", file=sys.stderr)
        if mit_wechsel and t + 1 / s.fps >= args.wechsel:
            # Nach dem Schnitt läuft die Szene nur weiter, solange dabei niemand gefangen wird
            # oder platzt: Kurz vor dem letzten Quetschen friert sie ein - es findet nie statt.
            if not eingefroren:
                probe = copy.deepcopy(s)
                n_alt = len(probe.ereignisse)
                probe.schritt()
                if any(e.art in ("gefangen", "platzen") for e in probe.ereignisse[n_alt:]):
                    eingefroren = True
                    print(f"Szene eingefroren bei {t:.3f} s (letztes Quetschen verhindert)", file=sys.stderr)
                else:
                    s = probe
            continue
        s.schritt()
    ff.stdin.close(); ff.wait()

    # Ball-Ton nur bis zum Wechsel (danach keine Ballgeräusche mehr)
    ereignisse = [e for e in s.ereignisse if e.t < ende_baelle]
    wav = os.path.join(tmp, "a.wav")
    sf.write(wav, audio.tonspur(ereignisse, ende_baelle), audio.SR)
    sr = audio.SR
    if args.sound:
        sr = uebergang.abtastrate(args.sound)   # Ausgabe in der Rate des Sounds -> kein Resampling
    ball = os.path.join(tmp, "ball.wav")
    # Lautheit in zwei Durchgängen exakt auf -14 LUFS (TikTok-Standard) - nur der Ball-Teil
    import json, re
    mess = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af",
                           "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(re.search(r"\{[^{}]*\}", mess[mess.rfind("{") - 1:]).group(0))
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", ln, "-ar", str(sr),
                    "-ac", "2", "-c:a", "pcm_f32le", ball], check=True)
    spur, _ = sf.read(ball, dtype="float32", always_2d=True)
    gesamt = np.zeros((int(round(args.sekunden * sr)), 2), dtype=np.float32)
    k = min(len(spur), int(round(ende_baelle * sr)))
    spur = spur[:k]
    if mit_wechsel:   # 15 ms Ausblenden, damit der Ball-Ton beim Schnitt nicht knackt
        f_len = min(k, int(0.015 * sr))
        spur[k - f_len:] *= np.linspace(1, 0, f_len, dtype=np.float32)[:, None]
    gesamt[:k] = spur
    if args.sound:
        roh = uebergang.lade_ton_unveraendert(args.sound, tmp)   # Originalsamples, 1:1
        start = int(round(args.wechsel * sr))
        stueck = roh[:len(gesamt) - start]
        gesamt[start:start + len(stueck)] = stueck            # ersetzt (nicht gemischt)
    final = os.path.join(tmp, "final.wav")
    sf.write(final, gesamt, sr, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", final,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", str(sr),
                    "-t", f"{args.sekunden}", "-movflags", "+faststart", args.output], check=True)
    gruppen = sim.platz_gruppen(s.ereignisse)
    print("Zerplatzen:", [(round(a, 2), k) for a, k in gruppen], "Bälle am Ende:", len(s.baelle))
    print("Fertig:", args.output)


if __name__ == "__main__":
    main()
