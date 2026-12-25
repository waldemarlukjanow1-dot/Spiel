"""Zeichnet ein Frame: Neon-Hintergrund, Charakter von hinten (Stil nach Vorlage), Piano-Tiles."""
import math
import random

import numpy as np
import skia

import timeline as tl

B, H = 1080, 1920
MX = B / 2
HIT_Y = 780                     # Trefferlinie
TEMPO = HIT_Y / 0.9             # Tiles brauchen 0,9 s von oben bis zur Linie
KURZ_PX = 70                    # Mindestlänge einer kurzen Tile
LANE = {tl.L: (MX - 312, MX - 12), tl.R: (MX + 12, MX + 312), tl.B: (MX - 312, MX + 312)}
FARBE = {tl.L: (0, 229, 255), tl.R: (255, 46, 170), tl.B: (255, 196, 30)}

# Farben aus der Vorlage
SHIRT, SHIRT_D, STREIFEN = (182, 189, 226), (164, 171, 212), (44, 50, 96)
HAUT, HAUT_D = (234, 184, 150), (214, 156, 124)
HOSE, HOSE_HELL, HOSE_D, FALTE = (48, 52, 92), (78, 86, 140), (34, 37, 68), (20, 22, 42)


def col(rgb, a=255):
    return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(max(0, min(255, a))))


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def blur(r):
    return skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r)


# ---------------------------------------------------------------- Charakter-Pfade
def pfad_huefte():
    p = skia.Path()
    p.moveTo(-205, 1088)
    p.cubicTo(-250, 1130, -298, 1180, -300, 1275)
    p.cubicTo(-302, 1350, -296, 1400, -288, 1450)
    p.lineTo(-255, 1700); p.lineTo(-224, 1940); p.lineTo(-24, 1940)
    p.cubicTo(-22, 1700, -12, 1560, -6, 1515)
    p.quadTo(0, 1497, 6, 1515)
    p.cubicTo(12, 1560, 22, 1700, 24, 1940)
    p.lineTo(224, 1940); p.lineTo(255, 1700); p.lineTo(288, 1450)
    p.cubicTo(296, 1400, 302, 1350, 300, 1275)
    p.cubicTo(298, 1180, 250, 1130, 205, 1088)
    p.close()
    return p


def pfad_backe(s):
    """s = -1 links, +1 rechts. Etwas voller als in der Vorlage."""
    p = skia.Path()
    p.moveTo(s * 3, 1112)
    p.cubicTo(s * 60, 1096, s * 228, 1102, s * 288, 1192)
    p.cubicTo(s * 326, 1252, s * 326, 1386, s * 288, 1446)
    p.cubicTo(s * 244, 1502, s * 120, 1512, s * 58, 1495)
    p.cubicTo(s * 24, 1487, s * 4, 1474, s * 3, 1442)
    p.close()
    return p


def pfad_falte(s):
    p = skia.Path()
    p.moveTo(s * 286, 1449)
    p.cubicTo(s * 244, 1502, s * 120, 1512, s * 58, 1495)
    p.cubicTo(s * 30, 1488, s * 14, 1480, s * 8, 1468)
    return p


def pfad_shirt():
    p = skia.Path()
    p.moveTo(-320, -80)
    p.cubicTo(-345, 0, -362, 60, -366, 140)
    p.lineTo(-374, 330); p.lineTo(-366, 532)
    p.lineTo(-236, 538)
    p.cubicTo(-226, 760, -214, 950, -207, 1094)
    p.lineTo(207, 1094)
    p.cubicTo(214, 950, 226, 760, 236, 538)
    p.lineTo(366, 532); p.lineTo(374, 330); p.lineTo(366, 140)
    p.cubicTo(362, 60, 345, 0, 320, -80)
    p.close()
    return p


def pfad_arm(s):
    p = skia.Path()
    p.moveTo(s * 362, 520)
    p.lineTo(s * 366, 700)
    p.cubicTo(s * 366, 770, s * 330, 790, s * 300, 788)
    p.cubicTo(s * 262, 786, s * 240, 760, s * 238, 700)
    p.lineTo(s * 236, 520)
    p.close()
    return p


class Renderer:
    def __init__(self):
        self.surface = skia.Surface(B, H)
        self.c = self.surface.getCanvas()
        self.evs = tl.ereignisse()
        self.huefte = pfad_huefte()
        self.backe = {-1: pfad_backe(-1), 1: pfad_backe(1)}
        self.falte = {-1: pfad_falte(-1), 1: pfad_falte(1)}
        self.shirt = pfad_shirt()
        self.arm = {-1: pfad_arm(-1), 1: pfad_arm(1)}
        self.teilchen = []
        rng = random.Random(3)
        for e in self.evs:
            self.teilchen.append([(rng.uniform(math.pi * 1.05, math.pi * 1.95), rng.uniform(250, 720),
                                   rng.uniform(3, 7), rng.uniform(-1, 1)) for _ in range(16)])

    # ------------------------------------------------------------ Hilfen
    def _zeitpunkte(self, t):
        """Ereignisse im Kreis (Loop): liefert (e, idx, t0, t1) mit verschobenen Zeiten."""
        for idx, e in enumerate(self.evs):
            for v in (-tl.DAUER, 0.0, tl.DAUER):
                yield e, idx, e["t0"] + v, e["t1"] + v

    def _blitz(self, t, seite):
        """Aufleuchten beim Anspannen (Neon-Flash) + Glühen während des Haltens."""
        f, halt = 0.0, 0.0
        for e, _, t0, t1 in self._zeitpunkte(t):
            if seite is not None and e["spur"] not in (seite, tl.B):
                continue
            if t0 <= t:
                f = max(f, math.exp(-(t - t0) / 0.18))
                if e["lang"] and t <= t1:
                    halt = 1.0
        return f, halt

    def _wackeln(self, t):
        dx = dy = 0.0
        for e, _, t0, _ in self._zeitpunkte(t):
            if e["stark"] and 0 <= t - t0 < 0.25:
                a = (9 if abs(e["t0"] - tl.DROP) < 1e-6 else 4) * math.exp(-(t - t0) / 0.07)
                dx += a * math.sin((t - t0) * 95)
                dy += a * math.cos((t - t0) * 120)
        return dx, dy

    def _kick(self, t):
        if tl.PAUSE[0] <= t < tl.PAUSE[1]:
            return 0.0
        return math.exp(-((t % tl.BEAT) / 0.12))

    # ------------------------------------------------------------ Hintergrund
    def _hintergrund(self, t):
        c = self.c
        k = self._kick(t)
        c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear(
            [(0, 0), (0, H)], [skia.Color(8, 6, 18), skia.Color(20, 10, 38)])))
        # Spot hinter dem Charakter (hebt die dunkle Hose vom Hintergrund ab)
        c.drawCircle(MX, 1330, 820, skia.Paint(Shader=skia.GradientShader.MakeRadial(
            (MX, 1330), 820, [skia.Color(70, 46, 130, int(170 + 50 * k)), skia.Color(40, 22, 80, 90),
                              skia.Color(0, 0, 0, 0)], [0, 0.55, 1])))
        # Neonleisten am Rand, pulsieren mit der Kick
        for x, farbe in ((14, (150, 80, 255)), (B - 14, (0, 200, 255))):
            p = skia.Paint(AntiAlias=True, Color=col(farbe, 90 + 140 * k), StrokeWidth=6,
                           Style=skia.Paint.kStroke_Style, MaskFilter=blur(10 + 8 * k))
            c.drawLine(x, 0, x, H, p)
        # dezentes Bodenraster
        rp = skia.Paint(AntiAlias=True, Color=skia.Color(120, 80, 255, 26), StrokeWidth=2)
        for i in range(1, 9):
            y = 1500 + i * i * 6
            c.drawLine(0, y, B, y, rp)

    # ------------------------------------------------------------ Charakter
    def _charakter(self, t, cl, cr):
        c = self.c
        c.save()
        # Sekundärbewegung: Hüfte hebt sich minimal und kippt zur angespannten Seite
        winkel = -(cr - cl) * 0.9
        c.translate(MX, -4.0 * max(cl, cr))
        c.translate(0, 1300); c.rotate(winkel); c.translate(0, -1300)

        # Randlicht (Rim-Light) hinter dem Körper
        rim = skia.Paint(AntiAlias=True, Color=skia.Color(140, 90, 255, 120), MaskFilter=blur(22))
        c.drawPath(self.huefte, rim)
        for s in (-1, 1):
            c.drawPath(self.backe[s], rim)

        # Oberkörper (Shirt wie in der Vorlage)
        for s in (-1, 1):
            c.drawPath(self.arm[s], skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
                [(s * 366, 0), (s * 236, 0)], [col(HAUT), col(HAUT_D)])))
        c.drawPath(self.shirt, skia.Paint(AntiAlias=True, Color=col(SHIRT)))
        c.save()
        c.clipPath(self.shirt, doAntiAlias=True)
        unten = skia.Path()
        unten.moveTo(-400, 520); unten.cubicTo(-150, 640, 150, 640, 400, 520)
        unten.lineTo(400, 1200); unten.lineTo(-400, 1200); unten.close()
        c.drawPath(unten, skia.Paint(AntiAlias=True, Color=col(SHIRT_D)))
        st = skia.Paint(AntiAlias=True, Color=col(STREIFEN), StrokeWidth=7, Style=skia.Paint.kStroke_Style)
        for s in (-1, 1):
            c.drawLine(s * 340, 120, s * 348, 525, st)
        c.restore()

        # Hüfte/Beine (Leggings, blickdicht)
        c.drawPath(self.huefte, skia.Paint(AntiAlias=True, Color=col(HOSE_D)))
        for s in (-1, 1):   # Oberschenkel-Glanz
            c.drawLine(s * 150, 1540, s * 135, 1930, skia.Paint(
                AntiAlias=True, Color=col(HOSE_HELL, 90), StrokeWidth=60, MaskFilter=blur(30)))

        # Backen
        for s, ca in ((-1, cl), (1, cr)):
            self._backe(t, s, ca)
        # Mittelfalte, wird bei beidseitigem Anspannen tiefer
        tief = min(cl, cr)
        c.drawLine(0, 1110, 0, 1478, skia.Paint(AntiAlias=True, Color=col(FALTE, 200 + 55 * tief),
                                               StrokeWidth=4 + 4 * tief, StrokeCap=skia.Paint.kRound_Cap))
        # Bund + Shirt-Saum
        c.drawRect(skia.Rect(-209, 1078, 209, 1110), skia.Paint(AntiAlias=True, Color=col(HOSE_D)))
        c.drawLine(-208, 1110, 208, 1110, skia.Paint(AntiAlias=True, Color=col(FALTE, 160), StrokeWidth=3))
        c.drawRect(skia.Rect(-208, 1082, 208, 1096), skia.Paint(AntiAlias=True, Color=col(mix(SHIRT_D, STREIFEN, 0.15))))
        c.restore()

    def _backe(self, t, s, ca):
        c = self.c
        seite = tl.L if s < 0 else tl.R
        flash, halt = self._blitz(t, seite)
        flash *= ca > 0.05
        c.save()
        # Anspannen: Backe wird fester -> etwas schmaler, hebt sich, rückt zur Mitte
        px, py = s * 150, 1120
        c.translate(px + (-s) * 12 * ca, py - 18 * ca)
        c.scale(1 - 0.095 * ca, 1 - 0.085 * ca)
        c.translate(-px, -py)
        pfad = self.backe[s]
        # Grundform mit Volumen-Verlauf, Glanz wird beim Anspannen kleiner und heller
        glanz = mix(HOSE_HELL, (110, 120, 190), 0.6 * ca)
        rad = 205 * (1 - 0.16 * ca)
        c.drawPath(pfad, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
            (s * 165, 1250 - 12 * ca), rad, [col(glanz), col(HOSE), col(HOSE_D)], [0, 0.6, 1])))
        c.save()
        c.clipPath(pfad, doAntiAlias=True)
        # seitliche Delle (typisch beim Anspannen)
        if ca > 0.01:
            c.drawOval(skia.Rect(s * 300 - 34, 1250, s * 300 + 34, 1380),
                       skia.Paint(AntiAlias=True, Color=col(FALTE, 255 * ca), MaskFilter=blur(14)))
            c.drawOval(skia.Rect(s * 230 - 60, 1150, s * 230 + 60, 1210),
                       skia.Paint(AntiAlias=True, Color=col((140, 150, 220), 70 * ca), MaskFilter=blur(20)))
        # Schatten an der Innenseite zur Mitte hin
        c.drawLine(s * 8, 1120, s * 8, 1470, skia.Paint(AntiAlias=True, Color=col(FALTE, 110 + 100 * ca),
                                                      StrokeWidth=18, MaskFilter=blur(9)))
        # weicher Schatten unten (Gesäßfalte)
        c.drawPath(self.falte[s], skia.Paint(AntiAlias=True, Color=col(FALTE, 150), StrokeWidth=26,
                                             Style=skia.Paint.kStroke_Style, MaskFilter=blur(12)))
        c.restore()
        # Gesäßfalte als Linie
        c.drawPath(self.falte[s], skia.Paint(AntiAlias=True, Color=col(FALTE, 210 + 45 * ca),
                                             StrokeWidth=3.5 + 2 * ca, Style=skia.Paint.kStroke_Style,
                                             StrokeCap=skia.Paint.kRound_Cap))
        # Neon-Flash in Spurfarbe
        a = 255 * min(1.0, 0.85 * flash + 0.35 * halt * ca)
        if a > 3:
            farbe = FARBE[tl.B] if self._aktiv_beide(t) else FARBE[seite]
            c.drawPath(pfad, skia.Paint(AntiAlias=True, Color=col(farbe, a), StrokeWidth=7,
                                        Style=skia.Paint.kStroke_Style, MaskFilter=blur(9)))
            c.drawPath(pfad, skia.Paint(AntiAlias=True, Color=col(mix(farbe, (255, 255, 255), 0.5), a * 0.8),
                                        StrokeWidth=2.5, Style=skia.Paint.kStroke_Style))
        c.restore()

    def _aktiv_beide(self, t):
        for e, _, t0, t1 in self._zeitpunkte(t):
            if e["spur"] == tl.B and t0 <= t <= t1 + (0.0 if e["lang"] else 0.08):
                return True
        return False

    # ------------------------------------------------------------ Spiel-Oberfläche
    def _spielfeld(self, t):
        c = self.c
        k = self._kick(t)
        # dunkle, halbtransparente Bahnen über dem Oberkörper
        for spur in (tl.L, tl.R):
            x0, x1 = LANE[spur]
            r = skia.RRect.MakeRectXY(skia.Rect(x0, -20, x1, HIT_Y + 40), 22, 22)
            c.drawRRect(r, skia.Paint(AntiAlias=True, Color=skia.Color(6, 4, 16, 185)))
            c.drawRRect(r, skia.Paint(AntiAlias=True, Color=col(FARBE[spur], 60 + 40 * k), StrokeWidth=2.5,
                                      Style=skia.Paint.kStroke_Style))
            # Taktlinien laufen mit
            for i in range(-1, 4):
                tb = (math.floor(t / (4 * tl.BEAT)) + i) * 4 * tl.BEAT
                y = HIT_Y - (tb - t) * TEMPO
                if 0 < y < HIT_Y:
                    c.drawLine(x0 + 10, y, x1 - 10, y, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 28), StrokeWidth=2))

        # Tiles
        for e, idx, t0, t1 in self._zeitpunkte(t):
            laenge = max(KURZ_PX, (t1 - t0) * TEMPO) if e["lang"] else KURZ_PX
            unten = HIT_Y - (t0 - t) * TEMPO
            oben = unten - laenge
            if oben > HIT_Y or unten < -10:
                continue
            alpha = 1.0
            if t > t0:                                     # Tile wird an der Linie "verbraucht"
                if e["lang"]:
                    unten = HIT_Y
                    if oben >= HIT_Y - 4:
                        continue
                else:
                    alpha = max(0.0, 1 - (t - t0) / 0.09)
                    if alpha <= 0:
                        continue
                    unten, oben = HIT_Y, HIT_Y - KURZ_PX
            self._tile(e["spur"], oben, unten, e["lang"], alpha)

        # Trefferlinie + Pads
        for spur in (tl.L, tl.R):
            x0, x1 = LANE[spur]
            ca = tl.anspannung(self.evs, spur, t)
            flash, _ = self._blitz(t, spur)
            farbe = FARBE[tl.B] if self._aktiv_beide(t) and ca > 0.05 else FARBE[spur]
            r = skia.RRect.MakeRectXY(skia.Rect(x0 + 6, HIT_Y - 16, x1 - 6, HIT_Y + 16), 16, 16)
            c.drawRRect(r, skia.Paint(AntiAlias=True, Color=col(farbe, 40 + 200 * ca)))
            c.drawRRect(r, skia.Paint(AntiAlias=True, Color=col(farbe, 140 + 115 * max(ca, flash)),
                                      StrokeWidth=4, Style=skia.Paint.kStroke_Style, MaskFilter=blur(2 + 10 * flash)))
        c.drawLine(LANE[tl.L][0] - 20, HIT_Y, LANE[tl.R][1] + 20, HIT_Y, skia.Paint(
            AntiAlias=True, Color=skia.Color(255, 255, 255, 70), StrokeWidth=2))

        # Funken bei jedem Treffer
        for e, idx, t0, _ in self._zeitpunkte(t):
            dt = t - t0
            if not 0 <= dt < 0.45:
                continue
            x0, x1 = LANE[e["spur"]]
            farbe = FARBE[e["spur"]]
            for i, (w, v, gr, dreh) in enumerate(self.teilchen[idx]):
                ox = x0 + (x1 - x0) * (i + 0.5) / len(self.teilchen[idx])
                x = ox + math.cos(w) * v * dt * 0.5
                y = HIT_Y + math.sin(w) * v * dt + 900 * dt * dt
                a = 255 * (1 - dt / 0.45) ** 1.5
                c.drawCircle(x, y, gr * (1 - dt / 0.45 * 0.5),
                             skia.Paint(AntiAlias=True, Color=col(mix(farbe, (255, 255, 255), 0.4), a)))
            # Schockwelle
            rr = 30 + dt * 420
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0 - rr * 0.2, HIT_Y - rr * 0.25, x1 + rr * 0.2, HIT_Y + rr * 0.25), 30, 30),
                        skia.Paint(AntiAlias=True, Color=col(farbe, 200 * (1 - dt / 0.45)), StrokeWidth=3,
                                   Style=skia.Paint.kStroke_Style))

    def _tile(self, spur, oben, unten, lang, alpha):
        c = self.c
        x0, x1 = LANE[spur]
        farbe = FARBE[spur]
        r = skia.RRect.MakeRectXY(skia.Rect(x0 + 10, oben, x1 - 10, unten), 18, 18)
        c.drawRRect(r, skia.Paint(AntiAlias=True, Color=col(farbe, 150 * alpha), MaskFilter=blur(14)))
        c.drawRRect(r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
            [(0, oben), (0, unten)], [col(farbe, 120 * alpha), col(mix(farbe, (255, 255, 255), 0.25), 245 * alpha)])))
        c.drawRRect(r, skia.Paint(AntiAlias=True, Color=col((255, 255, 255), 200 * alpha), StrokeWidth=3,
                                  Style=skia.Paint.kStroke_Style))
        if lang:   # Halte-Tile: heller Kern in der Mitte
            xm = (x0 + x1) / 2
            c.drawLine(xm, oben + 18, xm, unten - 18, skia.Paint(AntiAlias=True, Color=col((255, 255, 255), 170 * alpha),
                                                                 StrokeWidth=8, StrokeCap=skia.Paint.kRound_Cap))
        if spur == tl.B:   # Beide: zwei Punkte zeigen "links + rechts"
            for x in ((LANE[tl.L][0] + LANE[tl.L][1]) / 2, (LANE[tl.R][0] + LANE[tl.R][1]) / 2):
                c.drawCircle(x, unten - 26, 9, skia.Paint(AntiAlias=True, Color=col((255, 255, 255), 230 * alpha)))

    # ------------------------------------------------------------ Frame
    def frame(self, t):
        c = self.c
        c.clear(skia.Color(0, 0, 0))
        dx, dy = self._wackeln(t)
        c.save()
        c.translate(dx, dy)
        self._hintergrund(t)
        cl, cr = tl.anspannung(self.evs, tl.L, t), tl.anspannung(self.evs, tl.R, t)
        self._charakter(t, cl, cr)
        self._spielfeld(t)
        c.restore()
        return self.surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
