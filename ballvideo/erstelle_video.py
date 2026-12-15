#!/usr/bin/env python3
"""Erzeugt das 15-Sekunden-Testvideo (1080x1920, 60 fps, H.264 + AAC).

    python erstelle_video.py [-o ausgabe.mp4] [--sekunden 15] [--seed 2 --winkel -1.5]
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np
import soundfile as sf

import sim, render, audio


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output", default="ball_test_15s.mp4")
    ap.add_argument("--sekunden", type=float, default=15.0)
    ap.add_argument("--seed", type=int, default=2)        # per suche.py gefunden:
    ap.add_argument("--winkel", type=float, default=-1.5)  # Zerplatzen wie in der Referenz
    args = ap.parse_args()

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
    for f in range(n):
        t = f / s.fps
        for idx, e in enumerate(s.ereignisse):
            if e.art == "platzen" and not any(e is x for x, _ in effekte):
                effekte.append((e, render.splitter_fuer(e, idx)))
        aktiv = [(e, sp) for e, sp in effekte if 0 <= t - e.t <= render.EFFEKT_DAUER]
        baelle = [(b.x, b.y, b.gen, b.id, b.geboren) for b in s.baelle]
        ff.stdin.write(render.Renderer.frame(r, t, baelle, aktiv).tobytes())
        if f % 60 == 0:
            print(f"Frame {f}/{n}, Bälle {len(baelle)}", file=sys.stderr)
        s.schritt()
    ff.stdin.close(); ff.wait()

    wav = os.path.join(tmp, "a.wav")
    sf.write(wav, audio.tonspur(s.ereignisse, args.sekunden), audio.SR)
    # Lautheit in zwei Durchgängen exakt auf -14 LUFS (TikTok-Standard)
    import json, re
    mess = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af",
                           "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(re.search(r"\{[^{}]*\}", mess[mess.rfind("{") - 1:]).group(0))
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav,
                    "-af", ln, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-t", f"{args.sekunden}", "-movflags", "+faststart", args.output], check=True)
    gruppen = sim.platz_gruppen(s.ereignisse)
    print("Zerplatzen:", [(round(a, 2), k) for a, k in gruppen], "Bälle am Ende:", len(s.baelle))
    print("Fertig:", args.output)


if __name__ == "__main__":
    main()
