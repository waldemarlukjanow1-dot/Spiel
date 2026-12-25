"""Eigener Elektro-Beat (komplett synthetisch, frei nutzbar), aus derselben Zeitachse wie das Bild.

Kick 4/4, Clap auf 2 und 4, Hi-Hats, Bass, Pad, Snare-Roll + Riser vor dem Drop.
Jede Tile spielt eine Note (wie bei Piano Tiles): links tief, rechts hoch, beide = Zweiklang,
lange Tiles klingen lange.
"""
import numpy as np

import timeline as tl

SR = 48000
RNG = np.random.default_rng(5)


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def band(sig, lo, hi):
    """Bandpass per FFT (für kurze Rausch-Samples)."""
    spec = np.fft.rfft(sig)
    f = np.fft.rfftfreq(len(sig), 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, len(sig))


def kick(stark=False):
    t = np.arange(int(0.45 * SR)) / SR
    f = 46 + 115 * np.exp(-t / 0.035)
    ton = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.32 if stark else 0.24))
    klick = band(RNG.normal(0, 1, len(t)), 1500, 6000) * np.exp(-t / 0.004) * 0.5
    return np.tanh(1.6 * (ton + klick)) * (1.15 if stark else 1.0)


def clap(gain=1.0):
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    rausch = band(RNG.normal(0, 1, n), 900, 6500)
    huell = np.zeros(n)
    for k, d in enumerate((0.0, 0.011, 0.022)):
        huell += np.where(t >= d, np.exp(-(t - d) / (0.008 if k < 2 else 0.11)), 0)
    koerper = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.4
    return (rausch * huell * 0.55 + koerper) * gain


def hat(offen=False):
    n = int((0.25 if offen else 0.06) * SR)
    t = np.arange(n) / SR
    return band(RNG.normal(0, 1, n), 7000, 16000) * np.exp(-t / (0.08 if offen else 0.018)) * 0.35


def crash():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    return band(RNG.normal(0, 1, n), 4500, 16000) * np.exp(-t / 0.5) * 0.35


def saege(freq, dauer, max_hz=2500, verstimm=0.0):
    t = np.arange(int(dauer * SR)) / SR
    out = np.zeros_like(t)
    for f in (freq * (1 - verstimm), freq * (1 + verstimm)):
        k = 1
        while k * f < max_hz:
            out += np.sin(2 * np.pi * k * f * t) / k
            k += 1
    return out


def pluck(freqs, dauer, lang):
    """Tile-Note: heller Pluck, lange Tiles mit Sustain."""
    halt = dauer if lang else 0.0
    n = int((halt + 0.45) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for k in range(1, 14):
            if k * f > 12000:
                break
            abkl = np.exp(-t * (6 + 3.0 * k))
            if lang:   # Sustain-Anteil der unteren Obertöne bis zum Tile-Ende
                sus = np.where(t < halt, 0.55 / k ** 1.3, 0.55 / k ** 1.3 * np.exp(-(t - halt) / 0.12))
                abkl = np.maximum(abkl, sus)
            out += np.sin(2 * np.pi * k * f * t + k) * abkl / k
    out *= np.minimum(1, t / 0.002)
    return out * 0.32 / max(1, len(freqs) ** 0.5)


def tonspur():
    T = tl.DAUER
    rest = 2.0
    n = int((T + rest) * SR)
    drums = np.zeros(n)
    musik = np.zeros(n)
    tiles = np.zeros(n)
    sidechain = np.ones(n)

    def lege(buf, sig, t, g=1.0):
        i = int(round(t * SR))
        m = min(len(sig), n - i)
        if m > 0:
            buf[i:i + m] += sig[:m] * g

    pause0, pause1 = tl.PAUSE
    for b in range(tl.TAKTE * 4):
        t = b * tl.BEAT
        takt = b // 4
        in_pause = pause0 - 1e-6 <= t < pause1 - 1e-6
        if not in_pause:
            lege(drums, kick(stark=abs(t - tl.DROP) < 1e-6), t, 0.9)
            k = int(round(t * SR))
            m = min(int(0.3 * SR), n - k)
            duck = 1 - 0.65 * np.exp(-np.arange(m) / SR / 0.09)
            sidechain[k:k + m] = np.minimum(sidechain[k:k + m], duck)
            if b % 2 == 1:
                lege(drums, clap(), t, 0.7)
        # Hi-Hats
        if takt >= 2 and not in_pause:
            lege(drums, hat(offen=takt >= 8), t + tl.BEAT / 2, 0.8 if takt >= 8 else 0.6)
        if takt >= 4 and not in_pause:
            for s16 in (1, 3):
                lege(drums, hat(), t + s16 * tl.BEAT / 4, 0.35)
    # Snare-Roll + Riser in der Pause vor dem Drop
    n_roll = int(round((pause1 - pause0) / (tl.BEAT / 4)))
    for i in range(n_roll):
        lege(drums, clap(0.25 + 0.75 * i / n_roll), pause0 + i * tl.BEAT / 4, 0.45)
    lang = int((pause1 - pause0 + 0.5) * SR)
    riser = RNG.normal(0, 1, lang)
    stueck = int(0.05 * SR)
    for k in range(0, lang, stueck):
        x = k / lang
        riser[k:k + stueck] = band(riser[k:k + stueck], 300 + 6000 * x, 1200 + 9000 * x) * (0.05 + 0.4 * x ** 2)
    lege(drums, riser, pause0 - 0.5, 0.5)
    lege(drums, crash(), tl.DROP, 1.0)

    # Bass (8tel) und Pad
    for takt in range(tl.TAKTE):
        akk = tl.AKKORDE[takt]
        t_takt = takt * 4 * tl.BEAT
        grund = midi_hz(tl.BASS[akk])
        for e in range(8):
            t = t_takt + e * tl.BEAT / 2
            if pause0 - 1e-6 <= t < pause1 - 1e-6:
                continue
            ton = saege(grund * (2 if e % 2 else 1), tl.BEAT / 2 * 0.9, 900)
            tt = np.arange(len(ton)) / SR
            lege(musik, ton * np.exp(-tt / 0.18) * np.minimum(1, tt / 0.004), t, 0.22)
        pad = np.zeros(int(4 * tl.BEAT * SR))
        for pc in akk:
            pad += saege(midi_hz(48 + pc), 4 * tl.BEAT, 1800, 0.004)
        tt = np.arange(len(pad)) / SR
        hull = np.minimum(1, tt / 0.08) * np.minimum(1, (4 * tl.BEAT - tt) / 0.08)
        lege(musik, pad * hull, t_takt, 0.035 if takt != 7 else 0.05)

    # Tile-Noten
    for e in tl.ereignisse():
        lege(tiles, pluck([midi_hz(m) for m in e["noten"]], e["t1"] - e["t0"], e["lang"]), e["t0"], 1.0)

    mix = drums + musik * sidechain + tiles
    # Loop: Ausklang nach dem Ende kommt an den Anfang (nahtlos)
    N = int(round(T * SR))
    mix[:n - N] += mix[N:]
    mix = mix[:N]
    mix = np.tanh(mix * 1.2) / np.tanh(1.2)
    return np.stack([mix, mix], axis=1).astype(np.float32)
