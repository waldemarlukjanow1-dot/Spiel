"""Bild-Übergang (Spin-Transition) und unveränderte Übernahme eines Sounds."""
import json
import os
import subprocess

import numpy as np
import skia
import soundfile as sf
from PIL import Image


def lade_bild(pfad, b, h, rand):
    """Bild laden, Rand (z. B. Screenshot-Rahmen) abschneiden und formatfüllend zuschneiden."""
    im = Image.open(pfad).convert("RGB")
    w0, h0 = im.size
    im = im.crop((rand, rand, w0 - rand, h0 - rand))
    w0, h0 = im.size
    s = max(b / w0, h / h0)
    im = im.resize((round(w0 * s), round(h0 * s)), Image.LANCZOS)
    x, y = (im.width - b) // 2, (im.height - h) // 2
    im = im.crop((x, y, x + b, y + h))
    return np.dstack([np.asarray(im), np.full((h, b), 255, np.uint8)])


def _ease(k):
    return 1 - (1 - k) ** 3        # schnell rein, weich auslaufen


def spin(hintergrund, bild, k):
    """Bild dreht sich (2 Umdrehungen) und wächst von 0 auf volle Größe über die Szene."""
    k = max(0.0, min(1.0, k))
    if k >= 1.0:
        return bild
    e = _ease(k)
    h, b = bild.shape[:2]
    surf = skia.Surface(b, h)
    c = surf.getCanvas()
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(hintergrund), colorType=skia.kRGBA_8888_ColorType), 0, 0)
    img = skia.Image.fromarray(np.ascontiguousarray(bild), colorType=skia.kRGBA_8888_ColorType)
    c.save()
    c.translate(b / 2, h / 2)
    c.rotate(-720 * (1 - e))
    c.scale(max(e, 1e-3), max(e, 1e-3))
    c.translate(-b / 2, -h / 2)
    c.drawImageRect(img, skia.Rect(0, 0, b, h), skia.SamplingOptions(skia.FilterMode.kLinear),
                    skia.Paint(AntiAlias=True))
    c.restore()
    return surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)


def abtastrate(pfad):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                          "stream=sample_rate", "-of", "json", pfad], capture_output=True, text=True).stdout
    return int(json.loads(out)["streams"][0]["sample_rate"])


def lade_ton_unveraendert(pfad, tmp):
    """Tonspur nur dekodieren: keine Lautstärke-, Filter- oder Tempoänderung, kein Resampling."""
    wav = os.path.join(tmp, "sound_orig.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", pfad, "-vn", "-ac", "2",
                    "-c:a", "pcm_f32le", wav], check=True)
    daten, _ = sf.read(wav, dtype="float32", always_2d=True)
    return daten
