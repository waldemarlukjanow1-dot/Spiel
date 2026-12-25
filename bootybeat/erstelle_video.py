#!/usr/bin/env python3
"""Rendert booty_beat_challenge.mp4 (1080x1920, 60 fps, H.264 + AAC) und eine kleine Vorschau.

    python erstelle_video.py [-o booty_beat_challenge.mp4] [--vorschau booty_beat_vorschau.mp4]
"""
import argparse, json, os, re, subprocess, sys, tempfile

import soundfile as sf

import timeline as tl
import render
import musik

FPS = 60


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output", default="booty_beat_challenge_v2.mp4")
    ap.add_argument("--vorschau", default="booty_beat_vorschau_v2.mp4")
    args = ap.parse_args()
    tmp = tempfile.mkdtemp()

    # Ton aus derselben Zeitachse
    wav = os.path.join(tmp, "beat.wav")
    sf.write(wav, musik.tonspur(), musik.SR)
    mess = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af",
                           "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(re.search(r"\{[^{}]*\}", mess[mess.rfind("{") - 1:]).group(0))
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true")

    video = os.path.join(tmp, "v.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                           "-s", f"{render.B}x{render.H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-profile:v", "high", video], stdin=subprocess.PIPE)
    r = render.Renderer()
    n = int(round(tl.DAUER * FPS))
    for f in range(n):
        ff.stdin.write(r.frame(f / FPS).tobytes())
        if f % 120 == 0:
            print(f"Frame {f}/{n}", file=sys.stderr)
    ff.stdin.close(); ff.wait()

    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-af", ln,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-t", f"{tl.DAUER}", "-movflags", "+faststart", args.output], check=True)
    if args.vorschau:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.output, "-vf", "scale=540:960",
                        "-r", "30", "-c:v", "libx264", "-crf", "26", "-preset", "medium", "-c:a", "aac",
                        "-b:a", "96k", "-movflags", "+faststart", args.vorschau], check=True)
    print("Fertig:", args.output, args.vorschau)


if __name__ == "__main__":
    main()
