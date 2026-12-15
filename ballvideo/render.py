"""Zeichnet die Simulation Frame für Frame (Skia, Kantenglättung) und gibt RGBA-Bilder aus."""
import math
import random

import numpy as np
import skia

import sim

B, H = 1080, 1920
R_PX = 486.0                 # Außenkreis-Radius in Pixeln
MX, MY = B / 2, 900.0        # Kreismittelpunkt auf dem Bildschirm

FARBEN = [                   # Ballfarben je Generation (aus dem Video abgelesen)
    (214, 60, 240),          # Magenta
    (46, 230, 176),          # Türkis
    (255, 84, 20),           # Orange
    (124, 128, 255),         # Blau-Violett
    (255, 214, 40),          # Gelb
    (255, 70, 150),          # Pink
    (90, 230, 70),           # Grün
]
EFFEKT_DAUER = 0.35
GEAR_OMEGA = math.radians(-40)


def P(x, y):
    return MX + x * R_PX, MY - y * R_PX


def farbe(gen):
    return FARBEN[gen % len(FARBEN)]


def c4(rgb, a=255):
    return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(a))


def mische(rgb, ziel, k):
    return tuple(int(a + (b - a) * k) for a, b in zip(rgb, ziel))


class Renderer:
    def __init__(self):
        self.surface = skia.Surface(B, H)
        self.canvas = self.surface.getCanvas()
        rng = random.Random(7)
        # feste "Gebrauchsspuren" (kleine dunkle Punkte) auf den Armen, in Armkoordinaten
        self.flecken = [[(rng.uniform(0.04, 0.98), rng.uniform(-0.3, 0.3), rng.uniform(1.0, 2.2))
                         for _ in range(22)] for _ in range(2)]
        self.zahnrad = self._zahnrad_pfad()

    # --- Elemente ---------------------------------------------------------
    def _ring(self):
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                       StrokeWidth=sim.RING_T * R_PX * 1.15, Color=skia.Color(245, 245, 245))
        self.canvas.drawCircle(MX, MY, R_PX * sim.RING_R, p)

    def _arm(self, i, t):
        pts = sim.arm_punkte(i, t, 120)
        pfad = skia.Path()
        x0, y0 = P(*pts[0])
        pfad.moveTo(x0, y0)
        for q in pts[1:]:
            pfad.lineTo(*P(*q))
        w = sim.ARM_T * R_PX
        cx, cy, psi0, s = sim.arm_geometrie(i, t)
        mcx, mcy = P(cx, cy)
        # Schattenkante
        self.canvas.drawPath(pfad, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                              StrokeWidth=w + 2, StrokeCap=skia.Paint.kRound_Cap,
                                              Color=skia.Color(70, 70, 72)))
        # Metallkörper: radialer Verlauf quer über die Armbreite
        r_in, r_out = (sim.ARM_A * R_PX - w / 2), (sim.ARM_A * R_PX + w / 2)
        shader = skia.GradientShader.MakeRadial(
            (mcx, mcy), r_out,
            [skia.Color(112, 106, 110), skia.Color(146, 139, 143), skia.Color(184, 177, 181),
             skia.Color(164, 157, 161), skia.Color(118, 112, 116)],
            [r_in / r_out - 0.001, r_in / r_out + 0.12 * w / r_out, 0.5 * (r_in + r_out) / r_out,
             (r_out - 0.25 * w) / r_out, 1.0])
        self.canvas.drawPath(pfad, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                              StrokeWidth=w - 1.5, StrokeCap=skia.Paint.kRound_Cap,
                                              Shader=shader))
        # Flecken
        fp = skia.Paint(AntiAlias=True, Color=skia.Color(60, 60, 64, 170))
        for u, quer, rad in self.flecken[i]:
            ang = psi0 + s * sim.ARM_SPAN * u
            rr = sim.ARM_A + quer * sim.ARM_T
            self.canvas.drawCircle(*P(cx + rr * math.cos(ang), cy + rr * math.sin(ang)), rad, fp)

    def _zahnrad_pfad(self):
        z, r_aussen, r_innen = 16, sim.GEAR_R * R_PX * 1.06, sim.GEAR_R * R_PX * 0.84
        pfad = skia.Path()
        for k in range(z):
            a0 = 2 * math.pi * k / z
            breite = 2 * math.pi / z
            punkte = [(r_innen, a0 - 0.5 * breite), (r_innen, a0 - 0.27 * breite),
                      (r_aussen, a0 - 0.21 * breite), (r_aussen, a0 + 0.21 * breite),
                      (r_innen, a0 + 0.27 * breite), (r_innen, a0 + 0.5 * breite)]
            for j, (r, a) in enumerate(punkte):
                x, y = r * math.cos(a), r * math.sin(a)
                if k == 0 and j == 0:
                    pfad.moveTo(x, y)
                else:
                    pfad.lineTo(x, y)
        pfad.close()
        return pfad

    def _zahnrad(self, t):
        c = self.canvas
        c.save()
        c.translate(MX, MY)
        c.rotate(math.degrees(-GEAR_OMEGA * t))
        rad = sim.GEAR_R * R_PX
        c.drawPath(self.zahnrad, skia.Paint(AntiAlias=True, Color=skia.Color(80, 80, 84),
                                            Style=skia.Paint.kStroke_Style, StrokeWidth=2.5))
        sh = skia.GradientShader.MakeRadial((-rad * 0.3, -rad * 0.3), rad * 1.4,
                                            [skia.Color(255, 255, 255), skia.Color(226, 226, 230),
                                             skia.Color(190, 190, 196)], [0, 0.6, 1])
        c.drawPath(self.zahnrad, skia.Paint(AntiAlias=True, Shader=sh))
        loch = skia.Paint(AntiAlias=True, Color=skia.Color(40, 40, 44))
        for k in range(6):
            a = 2 * math.pi * k / 6 + math.pi / 6
            c.drawCircle(rad * 0.55 * math.cos(a), rad * 0.55 * math.sin(a), rad * 0.11, loch)
        c.drawCircle(0, 0, rad * 0.30, skia.Paint(AntiAlias=True, Color=skia.Color(150, 150, 156)))
        c.drawCircle(0, 0, rad * 0.30, skia.Paint(AntiAlias=True, Color=skia.Color(70, 70, 76),
                                                  Style=skia.Paint.kStroke_Style, StrokeWidth=3))
        c.drawCircle(0, 0, rad * 0.13, skia.Paint(AntiAlias=True, Color=skia.Color(96, 96, 102)))
        c.restore()

    def _ball(self, x, y, gen, skala=1.0, alpha=255, quetsch=1.0, q_winkel=0.0):
        px, py = P(x, y)
        r = sim.BALL_R * R_PX * skala
        base = farbe(gen)
        druck = max(0.0, (1.0 - quetsch) / (1.0 - sim.QUETSCH_MIN))   # 0..1
        hell = mische(base, (255, 255, 255), 0.55 + 0.25 * druck)
        dunkel = mische(base, (0, 0, 0), 0.45)
        c = self.canvas
        c.save()
        c.translate(px, py)
        if quetsch < 0.999:
            # Verformung: in Druckrichtung platt, quer dazu breiter (Volumen bleibt ungefähr)
            c.rotate(-math.degrees(q_winkel))
            c.scale(quetsch, 1.0 / math.sqrt(quetsch))
        glow = skia.GradientShader.MakeRadial((0, 0), r * 1.9, [c4(base, alpha * (0.35 + 0.4 * druck)), c4(base, 0)], [0.45, 1])
        c.drawCircle(0, 0, r * 1.9, skia.Paint(AntiAlias=True, Shader=glow))
        sh = skia.GradientShader.MakeRadial((-r * 0.35, -r * 0.4), r * 1.45,
                                            [c4(hell, alpha), c4(base, alpha), c4(dunkel, alpha)],
                                            [0.0, 0.45, 1.0])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=sh))
        c.drawCircle(-r * 0.33, -r * 0.38, r * 0.22,
                     skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, int(alpha * 0.85)),
                                MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.08)))
        c.restore()

    def _effekt(self, e, t, splitter):
        k = (t - e.t) / EFFEKT_DAUER
        if not 0 <= k <= 1:
            return
        px, py = P(e.x, e.y)
        base = farbe(e.gen)
        # Druckwellen (dunkelgraue Ringe)
        for j in range(3):
            kk = k * 1.25 - j * 0.12
            if 0 < kk < 1:
                rad = (0.05 + 0.09 * kk) * R_PX
                a = int(130 * (1 - kk))
                self.canvas.drawCircle(px, py, rad, skia.Paint(
                    AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3.5 * (1 - kk) + 1,
                    Color=skia.Color(150, 150, 160, a)))
        # Blitz
        if k < 0.45:
            a = int(235 * (1 - k / 0.45))
            rr = sim.BALL_R * R_PX * 2.6
            g = skia.GradientShader.MakeRadial((px, py), rr,
                                               [skia.Color(255, 255, 255, a), c4(mische(base, (255, 255, 255), 0.5), int(a * 0.6)),
                                                c4(base, 0)], [0, 0.55, 1])
            self.canvas.drawCircle(px, py, rr, skia.Paint(AntiAlias=True, Shader=g))
        # Splitter
        for (w, v, groesse, drall, form) in splitter:
            weg = v * (1 - (1 - k) ** 2.0) * 0.09 * R_PX
            sx, sy = px + math.cos(w) * weg, py + math.sin(w) * weg
            a = int(255 * (1 - k) ** 1.3)
            self.canvas.save()
            self.canvas.translate(sx, sy)
            self.canvas.rotate(math.degrees(drall * k * 6))
            s = groesse * (1 - 0.5 * k)
            pfad = skia.Path()
            if form:
                pfad.moveTo(-s, -s * 0.6); pfad.lineTo(s, -s * 0.2); pfad.lineTo(-s * 0.2, s); pfad.close()
            else:
                pfad.addRect(-s * 0.6, -s * 0.6, s * 0.6, s * 0.6)
            self.canvas.drawPath(pfad, skia.Paint(AntiAlias=True, Color=c4(mische(base, (255, 255, 255), 0.15), a)))
            self.canvas.restore()

    # --- Frame ---------------------------------------------------------------
    def frame(self, t, baelle, effekte):
        c = self.canvas
        c.clear(skia.Color(0, 0, 0))
        # Bälle zuerst, Ring/Arme/Zahnrad darüber: so sieht man nie einen Ball,
        # der in einen Halbkreis hineinragt (Überlappung wird verdeckt).
        for (x, y, gen, bid, geboren, quetsch, q_winkel) in baelle:
            alter = t - geboren
            skala = 1.0 if (alter > 0.12 or geboren == 0) else 0.35 + 0.65 * (alter / 0.12)
            self._ball(x, y, gen, skala, quetsch=quetsch, q_winkel=q_winkel)
        self._ring()
        self._arm(0, t)
        self._arm(1, t)
        self._zahnrad(t)
        for e, splitter in effekte:
            self._effekt(e, t, splitter)
        img = self.surface.makeImageSnapshot()
        return img.toarray(colorType=skia.kRGBA_8888_ColorType)


def splitter_fuer(e, idx):
    rng = random.Random(1000 + idx)
    return [(rng.uniform(0, 2 * math.pi), rng.uniform(0.25, 1.0), rng.uniform(3.0, 7.5),
             rng.uniform(-1, 1), rng.random() < 0.6) for _ in range(26)]
