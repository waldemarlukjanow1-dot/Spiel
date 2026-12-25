"""Booty Beat Challenge 2.0 - zeichnet ein Frame.

Layout (9:16):  oben Überschrift + BPM  |  Mitte Figur (von hinten)  |  unten 3 Bahnen LEFT/BOTH/RIGHT
Ende: Figur dreht sich um - ein Mann mit hochgezogener Augenbraue (🤨).
"""
import math
import random

import skia

import timeline as tl

B, H = 1080, 1920
MX = B / 2

# --- Spielfeld unten ---------------------------------------------------------
FELD = skia.Rect(80, 1350, 1000, 1895)
OBEN_Y = 1372                    # hier tauchen Tiles auf
HIT_Y = 1788                     # Trefferlinie
TEMPO = (HIT_Y - OBEN_Y) / 1.6   # 1,6 s Vorschau: genug Zeit zum Erkennen
KURZ_PX = 48
LANE = {tl.L: (104, 380), tl.B: (402, 678), tl.R: (700, 976)}
FARBE = {tl.L: (0, 225, 255), tl.R: (255, 50, 170), tl.B: (255, 196, 30)}
NAME = {tl.L: "LEFT", tl.B: "BOTH", tl.R: "RIGHT"}

# --- Figur -------------------------------------------------------------------
UNTEN_SKALA = 0.58               # Unterkörper-Pfade (aus v1) werden hierhin skaliert
TAILLE_Y = 840
BACKE_MITTE = {tl.L: (MX - 0.58 * 165, 934), tl.R: (MX + 0.58 * 165, 934)}

SHIRT, SHIRT_D, STREIFEN = (182, 189, 226), (162, 169, 210), (44, 50, 96)
HAUT, HAUT_D, HAUT_DD = (236, 186, 152), (214, 156, 124), (176, 118, 92)
HAAR, HAAR_H, HAAR_D = (150, 70, 52), (182, 98, 74), (104, 44, 32)
BRAUE_F = (96, 44, 32)
HOSE, HOSE_HELL, HOSE_D, FALTE = (48, 52, 92), (80, 88, 144), (34, 37, 68), (20, 22, 42)


def col(rgb, a=255):
    return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(max(0, min(255, a))))


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def blur(r):
    return skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r)


def paint(farbe, a=255, **kw):
    return skia.Paint(AntiAlias=True, Color=col(farbe, a), **kw)


def strich(farbe, breite, a=255, **kw):
    return skia.Paint(AntiAlias=True, Color=col(farbe, a), StrokeWidth=breite,
                      Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap, **kw)


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp01(x)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def ease_out_back(x):
    x = clamp01(x)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def schrift(name, groesse):
    tf = skia.FontMgr().matchFamilyStyle(name, skia.FontStyle()) or skia.Typeface("DejaVu Sans")
    f = skia.Font(tf, groesse)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


# ---------------------------------------------------------------- Pfade (Unterkörper aus v1)
def pfad_huefte():
    p = skia.Path()
    p.moveTo(-205, 1088)
    p.cubicTo(-250, 1130, -298, 1180, -300, 1275)
    p.cubicTo(-302, 1350, -296, 1400, -288, 1450)
    p.lineTo(-255, 1700); p.lineTo(-232, 1955); p.lineTo(-30, 1955)
    p.cubicTo(-24, 1700, -12, 1560, -6, 1515)
    p.quadTo(0, 1497, 6, 1515)
    p.cubicTo(12, 1560, 24, 1700, 30, 1955)
    p.lineTo(232, 1955); p.lineTo(255, 1700); p.lineTo(288, 1450)
    p.cubicTo(296, 1400, 302, 1350, 300, 1275)
    p.cubicTo(298, 1180, 250, 1130, 205, 1088)
    p.close()
    return p


def pfad_backe(s):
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


# ---------------------------------------------------------------- Pfade (Oberkörper, Kopf)
def pfad_shirt(vorne):
    p = skia.Path()
    saum = 856 if vorne else 846
    p.moveTo(-46, 556)
    p.cubicTo(-90, 560, -140, 568, -165, 590)
    p.cubicTo(-190, 612, -205, 650, -216, 700)
    p.lineTo(-160, 716); p.lineTo(-150, 690)
    p.cubicTo(-140, 750, -128, 800, -123, saum)
    p.lineTo(123, saum)
    p.cubicTo(128, 800, 140, 750, 150, 690)
    p.lineTo(160, 716); p.lineTo(216, 700)
    p.cubicTo(205, 650, 190, 612, 165, 590)
    p.cubicTo(140, 568, 90, 560, 46, 556)
    if vorne:
        p.cubicTo(30, 590, -30, 590, -46, 556)
    else:
        p.cubicTo(20, 566, -20, 566, -46, 556)
    p.close()
    return p


def pfad_arm(s):
    p = skia.Path()
    p.moveTo(s * 164, 712)
    p.lineTo(s * 214, 700)
    p.cubicTo(s * 226, 780, s * 236, 850, s * 238, 905)
    p.cubicTo(s * 250, 930, s * 252, 965, s * 240, 982)
    p.cubicTo(s * 228, 994, s * 210, 988, s * 206, 960)
    p.cubicTo(s * 202, 940, s * 200, 920, s * 198, 902)
    p.cubicTo(s * 192, 840, s * 178, 770, s * 164, 712)
    p.close()
    return p


def pfad_wade(s):
    p = skia.Path()
    p.moveTo(s * 146, 1326)
    p.cubicTo(s * 160, 1400, s * 156, 1470, s * 112, 1610)
    p.lineTo(s * 66, 1610)
    p.cubicTo(s * 46, 1500, s * 26, 1420, s * 20, 1326)
    p.close()
    return p


def pfad_haar_hinten():
    p = skia.Path()
    p.moveTo(-63, 500)
    p.cubicTo(-76, 440, -62, 382, 0, 382)
    p.cubicTo(62, 382, 76, 440, 63, 500)
    p.cubicTo(42, 524, -42, 524, -63, 500)
    p.close()
    return p


def pfad_gesicht():
    p = skia.Path()
    p.moveTo(-62, 445)
    p.lineTo(-61, 482)
    p.cubicTo(-58, 516, -34, 546, 0, 549)
    p.cubicTo(34, 546, 58, 516, 61, 482)
    p.lineTo(62, 445)
    p.cubicTo(64, 352, -64, 352, -62, 445)
    p.close()
    return p


def pfad_haar_vorne():
    p = skia.Path()
    p.moveTo(-67, 455)
    p.cubicTo(-76, 396, -50, 370, 0, 369)
    p.cubicTo(50, 370, 76, 396, 67, 455)
    p.lineTo(61, 446)
    p.cubicTo(57, 402, 34, 392, 0, 394)
    p.cubicTo(-34, 392, -57, 402, -61, 446)
    p.close()
    return p


def pfad_bart():
    p = skia.Path()
    p.moveTo(-62, 470)
    p.cubicTo(-61, 512, -38, 550, 0, 552)
    p.cubicTo(38, 550, 61, 512, 62, 470)
    p.cubicTo(54, 492, 40, 503, 26, 503)
    p.lineTo(12, 497)
    p.lineTo(-12, 497)
    p.lineTo(-26, 503)
    p.cubicTo(-40, 503, -54, 492, -62, 470)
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
        self.shirt = {False: pfad_shirt(False), True: pfad_shirt(True)}
        self.arm = {-1: pfad_arm(-1), 1: pfad_arm(1)}
        self.wade = {-1: pfad_wade(-1), 1: pfad_wade(1)}
        self.haar_hinten = pfad_haar_hinten()
        self.gesicht = pfad_gesicht()
        self.haar_vorne = pfad_haar_vorne()
        self.bart = pfad_bart()
        self.f_titel1 = schrift("Inter Display Black", 84)
        self.f_titel2 = schrift("Inter Display Black", 132)
        self.f_klein = schrift("Inter Display ExtraBold", 32)
        self.f_lane = schrift("Inter Display ExtraBold", 34)
        rng = random.Random(3)
        self.teilchen = [[(rng.uniform(math.pi * 1.1, math.pi * 1.9), rng.uniform(220, 560),
                           rng.uniform(3, 6.5)) for _ in range(14)] for _ in self.evs]

    # ------------------------------------------------------------ Zeit-Hilfen
    def _blitz(self, t, seite):
        f, halt = 0.0, 0.0
        for e in self.evs:
            if seite is not None and e["spur"] not in (seite, tl.B):
                continue
            if e["t0"] <= t:
                f = max(f, math.exp(-(t - e["t0"]) / 0.22))
                if e["lang"] and t <= e["t1"]:
                    halt = 1.0
        return f, halt

    def _beide_aktiv(self, t):
        return any(e["spur"] == tl.B and e["t0"] <= t <= e["t1"] + 0.05 for e in self.evs)

    def _kick(self, t):
        if t < tl.VORLAUF or t > tl.SPIEL_ENDE or tl.PAUSE[0] <= t < tl.PAUSE[1]:
            return 0.0
        return math.exp(-(((t - tl.VORLAUF) % tl.BEAT) / 0.14))

    def _wackeln(self, t):
        dx = dy = 0.0
        for e in self.evs:
            d = t - e["t0"]
            if e["stark"] and 0 <= d < 0.25:
                a = 4 * math.exp(-d / 0.08)
                dx += a * math.sin(d * 90)
                dy += a * math.cos(d * 110)
        d = t - tl.T_BRAUE1        # Pointe: kräftiger Ruck beim "Boom"
        if 0 <= d < 0.4:
            a = 14 * math.exp(-d / 0.1)
            dx += a * math.sin(d * 70)
            dy += a * math.cos(d * 85)
        return dx, dy

    # ------------------------------------------------------------ Hintergrund
    def _hintergrund(self, t):
        c = self.c
        k = self._kick(t)
        c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear(
            [(0, 0), (0, H)], [skia.Color(10, 6, 24), skia.Color(24, 10, 44), skia.Color(8, 6, 18)], [0, 0.55, 1])))
        c.drawCircle(MX, 820, 640, skia.Paint(Shader=skia.GradientShader.MakeRadial(
            (MX, 820), 640, [skia.Color(96, 64, 170, int(150 + 50 * k)), skia.Color(52, 28, 100, 80),
                             skia.Color(0, 0, 0, 0)], [0, 0.6, 1])))
        for x, farbe in ((12, (160, 90, 255)), (B - 12, (0, 200, 255))):
            c.drawLine(x, 0, x, H, strich(farbe, 6, 80 + 140 * k, MaskFilter=blur(10 + 8 * k)))
        # Bühne: leichter Bodenschein unter der Figur
        c.drawOval(skia.Rect(MX - 260, 1300, MX + 260, 1380), paint((120, 80, 255), 60, MaskFilter=blur(30)))

    # ------------------------------------------------------------ Überschrift
    def _titel(self, t, alpha):
        if alpha <= 0:
            return
        c = self.c
        k = self._kick(t)
        pop = ease_out_back(t / 0.7)
        a = alpha * clamp01(t / 0.25)
        c.save()
        c.translate(MX, 175)
        c.scale(0.55 + 0.45 * pop, 0.55 + 0.45 * pop)
        z1, z2 = "CAN YOU FOLLOW", "THE BEAT?"
        w1, w2 = self.f_titel1.measureText(z1), self.f_titel2.measureText(z2)
        c.drawString(z1, -w1 / 2, -38, self.f_titel1, paint((255, 255, 255), 255 * a))
        gold = skia.GradientShader.MakeLinear([(0, -10), (0, 100)], [col((255, 238, 120), 255 * a), col((255, 150, 20), 255 * a)])
        c.drawString(z2, -w2 / 2, 92, self.f_titel2, paint(FARBE[tl.B], (120 + 110 * k) * a, MaskFilter=blur(14 + 10 * k)))
        c.drawString(z2, -w2 / 2, 92, self.f_titel2, skia.Paint(AntiAlias=True, Shader=gold))
        c.restore()
        # BPM-Anzeige
        ab = alpha * clamp01((t - 0.35) / 0.3)
        if ab > 0:
            r = skia.RRect.MakeRectXY(skia.Rect(MX - 96, 300, MX + 96, 350), 25, 25)
            c.drawRRect(r, paint((255, 255, 255), 26 * ab))
            c.drawRRect(r, strich((255, 255, 255), 2, 90 * ab))
            c.drawCircle(MX - 62, 325, 8 + 4 * k, paint(FARBE[tl.R], (150 + 105 * k) * ab, MaskFilter=blur(2 + 4 * k)))
            txt = f"{tl.BPM} BPM"
            w = self.f_klein.measureText(txt)
            c.drawString(txt, MX - w / 2 + 14, 337, self.f_klein, paint((255, 255, 255), 235 * ab))

    # ------------------------------------------------------------ Figur
    def _figur(self, t, cl, cr):
        c = self.c
        # Dreh-Phase: 0..0,5 Rückseite schmaler werdend, 0,5..1 Vorderseite breiter werdend
        p = ease((t - tl.T_DREH0) / (tl.T_DREH1 - tl.T_DREH0))
        vorne = p >= 0.5
        sx = max(0.02, abs(math.cos(math.pi * p)))
        c.save()
        c.translate(MX, 0)
        hop = -14 * math.sin(math.pi * p) if 0 < p < 1 else 0.0
        c.translate(0, hop)
        c.scale(sx, 1)
        if not vorne:
            # Sekundärbewegung: Hüfte hebt sich minimal und kippt zur angespannten Seite
            c.translate(0, -3.0 * max(cl, cr))
            c.translate(0, 950); c.rotate(-(cr - cl) * 1.0); c.translate(0, -950)
        self._randlicht()
        self._beine()
        if vorne:
            self._unterkoerper_vorne()
            self._oberkoerper(True)
            self._kopf_vorne(t)
        else:
            self._unterkoerper_hinten(t, cl, cr)
            self._oberkoerper(False)
            self._kopf_hinten()
        # Seitliche Schattierung während der Drehung (wirkt räumlicher)
        if 0 < p < 1:
            schatten = (1 - sx) * 160
            c.drawRect(skia.Rect(-260, 360, 260, 1650), paint((10, 6, 24), schatten))
        c.restore()

    def _unten_transform(self):
        c = self.c
        c.translate(0, TAILLE_Y)
        c.scale(UNTEN_SKALA, UNTEN_SKALA)
        c.translate(0, -1088)

    def _randlicht(self):
        c = self.c
        rim = paint((150, 100, 255), 110, MaskFilter=blur(18))
        c.save(); self._unten_transform()
        c.drawPath(self.huefte, rim)
        for s in (-1, 1):
            c.drawPath(self.backe[s], rim)
        c.restore()
        c.drawPath(self.shirt[False], rim)
        c.drawCircle(0, 455, 82, rim)

    def _beine(self):
        c = self.c
        for s in (-1, 1):
            c.drawPath(self.wade[s], paint(HOSE_D))
            c.drawLine(s * 100, 1350, s * 92, 1560, strich(HOSE_HELL, 26, 60, MaskFilter=blur(14)))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(s * 89 - 40, 1598, s * 89 + 40, 1640), 18, 18),
                        paint((176, 184, 226)))

    def _unterkoerper_hinten(self, t, cl, cr):
        c = self.c
        c.save(); self._unten_transform()
        c.drawPath(self.huefte, paint(HOSE_D))
        for s in (-1, 1):
            c.drawLine(s * 150, 1540, s * 135, 1930, strich(HOSE_HELL, 60, 90, MaskFilter=blur(30)))
        for s, ca in ((-1, cl), (1, cr)):
            self._backe(t, s, ca)
        tief = min(cl, cr)
        c.drawLine(0, 1110, 0, 1478, strich(FALTE, 4 + 4 * tief, 200 + 55 * tief))
        c.drawRect(skia.Rect(-209, 1072, 209, 1112), paint(HOSE_D))
        c.drawLine(-208, 1112, 208, 1112, strich(FALTE, 3, 160))
        c.restore()

    def _unterkoerper_vorne(self):
        c = self.c
        c.save(); self._unten_transform()
        c.drawPath(self.huefte, paint(HOSE_D))
        for s in (-1, 1):
            c.drawLine(s * 150, 1250, s * 130, 1930, strich(HOSE_HELL, 90, 110, MaskFilter=blur(36)))
        c.drawLine(0, 1300, 0, 1500, strich(FALTE, 4, 120, MaskFilter=blur(3)))
        c.drawRect(skia.Rect(-209, 1072, 209, 1112), paint(HOSE_D))
        c.restore()

    def _backe(self, t, s, ca):
        c = self.c
        seite = tl.L if s < 0 else tl.R
        flash, halt = self._blitz(t, seite)
        flash *= ca > 0.05
        c.save()
        # Anspannen: Backe wird fester -> schmaler, hebt sich, rückt zur Mitte
        px, py = s * 150, 1120
        c.translate(px + (-s) * 14 * ca, py - 22 * ca)
        c.scale(1 - 0.11 * ca, 1 - 0.10 * ca)
        c.translate(-px, -py)
        pfad = self.backe[s]
        glanz = mix(HOSE_HELL, (118, 128, 200), 0.6 * ca)
        rad = 205 * (1 - 0.16 * ca)
        c.drawPath(pfad, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
            (s * 165, 1250 - 14 * ca), rad, [col(glanz), col(HOSE), col(HOSE_D)], [0, 0.6, 1])))
        c.save()
        c.clipPath(pfad, doAntiAlias=True)
        if ca > 0.01:   # seitliche Delle + straffer Glanz oben
            c.drawOval(skia.Rect(s * 300 - 36, 1245, s * 300 + 36, 1385), paint(FALTE, 255 * ca, MaskFilter=blur(14)))
            c.drawOval(skia.Rect(s * 230 - 60, 1150, s * 230 + 60, 1210), paint((150, 160, 230), 80 * ca, MaskFilter=blur(20)))
        c.drawLine(s * 8, 1120, s * 8, 1470, strich(FALTE, 18, 110 + 100 * ca, MaskFilter=blur(9)))
        c.drawPath(self.falte[s], strich(FALTE, 26, 150, MaskFilter=blur(12)))
        c.restore()
        c.drawPath(self.falte[s], strich(FALTE, 4 + 2.5 * ca, 210 + 45 * ca))
        a = 255 * min(1.0, 0.9 * flash + 0.4 * halt * ca)
        if a > 3:
            farbe = FARBE[tl.B] if self._beide_aktiv(t) else FARBE[seite]
            c.drawPath(pfad, strich(farbe, 9, a, MaskFilter=blur(10)))
            c.drawPath(pfad, strich(mix(farbe, (255, 255, 255), 0.5), 3.5, a * 0.85))
        c.restore()

    def _oberkoerper(self, vorne):
        c = self.c
        for s in (-1, 1):
            c.drawPath(self.arm[s], skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
                [(s * 236, 0), (s * 170, 0)], [col(HAUT), col(HAUT_D)])))
            c.drawLine(s * 214, 830, s * 222, 845, strich(HAUT_DD, 2, 120))     # Ellbogen-Andeutung
        c.drawRect(skia.Rect(-30, 515, 30, 570), paint(HAUT_D if not vorne else HAUT))   # Hals
        sh = self.shirt[vorne]
        c.drawPath(sh, paint(SHIRT))
        c.save()
        c.clipPath(sh, doAntiAlias=True)
        unten = skia.Path()
        unten.moveTo(-260, 700); unten.cubicTo(-100, 790, 100, 790, 260, 700)
        unten.lineTo(260, 900); unten.lineTo(-260, 900); unten.close()
        c.drawPath(unten, paint(SHIRT_D))
        for s in (-1, 1):
            c.drawLine(s * 168, 596, s * 205, 700, strich(STREIFEN, 5))
            c.drawLine(s * 148, 700, s * 126, 846, strich((140, 146, 190), 3, 120))   # Seitennaht
        c.restore()
        if vorne:   # Rundhals-Kragen
            k = skia.Path(); k.moveTo(-46, 556); k.cubicTo(-30, 590, 30, 590, 46, 556)
            c.drawPath(k, strich(STREIFEN, 9))
        else:
            k = skia.Path(); k.moveTo(-46, 556); k.cubicTo(-20, 566, 20, 566, 46, 556)
            c.drawPath(k, strich(STREIFEN, 8))
        c.drawLine(-121, 848 if not vorne else 858, 121, 848 if not vorne else 858, strich(SHIRT_D, 4))

    def _ohren(self):
        for s in (-1, 1):
            self.c.drawOval(skia.Rect(s * 66 - 11, 450, s * 66 + 11, 490), paint(HAUT_D))
            self.c.drawOval(skia.Rect(s * 66 - 5, 458, s * 66 + 5, 482), paint(HAUT_DD, 120))

    def _dutt(self, y=386):
        c = self.c
        c.drawCircle(0, y, 32, paint(HAAR))
        c.drawCircle(-8, y - 8, 14, paint(HAAR_H, 120, MaskFilter=blur(6)))
        c.drawOval(skia.Rect(-26, y + 20, 26, y + 32), paint(HAAR_D))

    def _kopf_hinten(self):
        c = self.c
        self._ohren()
        self._dutt()
        c.drawPath(self.haar_hinten, paint(HAAR))
        c.save()
        c.clipPath(self.haar_hinten, doAntiAlias=True)
        for x0 in (-48, -24, 0, 24, 48):          # Haarsträhnen zum Dutt
            p = skia.Path(); p.moveTo(x0 * 1.3, 515); p.quadTo(x0 * 1.1, 450, 0, 410)
            c.drawPath(p, strich(HAAR_H, 3, 120))
        c.drawOval(skia.Rect(-70, 480, 70, 540), paint(HAAR_D, 110, MaskFilter=blur(10)))
        c.restore()

    def _kopf_vorne(self, t):
        c = self.c
        k = ease((t - tl.T_BRAUE0) / (tl.T_BRAUE1 - tl.T_BRAUE0))     # 0..1: 🤨
        c.save()
        c.translate(0, 470); c.rotate(-3.5 * k); c.translate(0, -470)
        self._dutt(380)
        self._ohren()
        c.drawPath(self.gesicht, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
            (-12, 455), 95, [col(mix(HAUT, (255, 255, 255), 0.12)), col(HAUT), col(HAUT_D)], [0, 0.65, 1])))
        # Bart (kurz, gepflegt)
        c.save()
        c.clipPath(self.gesicht, doAntiAlias=True)
        c.drawPath(self.bart, paint(HAAR_D, 175))
        c.drawPath(self.bart, strich(HAAR_D, 6, 90, MaskFilter=blur(4)))
        c.restore()
        c.drawPath(self.haar_vorne, paint(HAAR))
        for s in (-1, 1):   # Koteletten (gehen in den Bart über)
            kp = skia.Path(); kp.moveTo(s * 61, 444); kp.lineTo(s * 61.5, 482)
            c.drawPath(kp, strich(HAAR_D, 6, 170, MaskFilter=blur(1.5)))
        p = skia.Path(); p.moveTo(-40, 390); p.quadTo(0, 381, 40, 390)
        c.drawPath(p, strich(HAAR_H, 3, 140))
        # Nase
        nase = skia.Path(); nase.moveTo(-2, 452); nase.cubicTo(-5, 468, -11, 480, -10, 486); nase.quadTo(0, 493, 10, 486)
        c.drawPath(nase, strich(HAUT_DD, 2.6, 200))
        c.drawOval(skia.Rect(-12, 479, 12, 494), paint(HAUT_DD, 50, MaskFilter=blur(4)))
        # Augen: links (vom Betrachter) weiter offen, rechts zusammengekniffen
        self._auge(-25, 456, 7.5 + 1.8 * k, k, False)
        self._auge(25, 456, 7.5 - 3.4 * k, k, True)
        # Augenbrauen
        self._braue(-1, k)
        self._braue(1, k)
        # Stirnfalten über der hochgezogenen Braue
        if False:
            for i in range(2):
                f = skia.Path(); y = 408 - 7 * i
                f.moveTo(-44, y + 4); f.quadTo(-27, y - 3, -12, y + 2)
                c.drawPath(f, strich(HAUT_DD, 2, 150 * k))
        # Schnurrbart + Mund (flach, leicht schief)
        sb = skia.Path(); sb.moveTo(-22, 507); sb.quadTo(0, 497, 22, 507)
        c.drawPath(sb, strich(HAAR_D, 6, 200))
        lippe = skia.Path(); lippe.moveTo(-13, 517); lippe.quadTo(0, 526, 13, 516); lippe.quadTo(0, 519, -13, 517)
        c.drawPath(lippe, paint((196, 120, 104), 230))
        mund = skia.Path(); mund.moveTo(-16, 516 + 1.5 * k); mund.quadTo(0, 516, 16, 514 - 2.5 * k)
        c.drawPath(mund, strich((110, 52, 44), 3.2))
        c.restore()

    def _auge(self, x, y, ry, k, kneifen):
        c = self.c
        ry = max(2.0, ry)
        form = skia.Path()
        form.moveTo(x - 14, y + 1)
        form.quadTo(x, y - 2 * ry, x + 14, y + 1)
        form.quadTo(x, y + 1.4 * ry, x - 14, y + 1)
        form.close()
        c.drawPath(form, paint((250, 246, 242)))
        c.save()
        c.clipPath(form, doAntiAlias=True)
        c.drawCircle(x + 1, y, 6.8, paint((92, 64, 40)))
        c.drawCircle(x + 1, y, 3.1, paint((14, 10, 10)))
        c.drawCircle(x - 1.5, y - 2.5, 1.6, paint((255, 255, 255), 230))
        c.restore()
        ober = skia.Path(); ober.moveTo(x - 15, y + 1); ober.quadTo(x, y - 2 * ry, x + 15, y + 1)
        c.drawPath(ober, strich((60, 34, 28), 3))
        unter = skia.Path(); unter.moveTo(x - 12, y + 2); unter.quadTo(x, y + 1.4 * ry, x + 12, y + 2)
        c.drawPath(unter, strich(HAUT_DD, 1.6, 160))
        if kneifen:   # Unterlid schiebt sich hoch (skeptischer Blick)
            c.drawPath(unter, strich(HAUT_DD, 2.2, 120 * k))

    def _braue(self, s, k):
        c = self.c
        innen_x, aussen_x, y = s * 11, s * 45, 433
        p = skia.Path()
        p.moveTo(innen_x, y + 3)
        p.quadTo(s * 28, y - 8, aussen_x, y + 2)
        p.lineTo(aussen_x, y - 3)
        p.quadTo(s * 28, y - 14, innen_x, y - 5)
        p.close()
        c.save()
        if s < 0:   # hochgezogen und gewölbt
            c.translate(0, -12 * k)
            c.translate(innen_x, y); c.rotate(11 * k); c.translate(-innen_x, -y)
        else:       # gesenkt, innen tiefer (misstrauisch)
            c.translate(0, 4 * k)
            c.translate(aussen_x, y); c.rotate(-11 * k); c.translate(-aussen_x, -y)
        c.drawPath(p, paint(BRAUE_F))
        c.restore()

    # ------------------------------------------------------------ Spielfeld unten
    def _spielfeld(self, t, alpha):
        if alpha <= 0:
            return
        c = self.c
        c.saveLayerAlpha(None, int(255 * alpha))
        k = self._kick(t)
        r = skia.RRect.MakeRectXY(FELD, 34, 34)
        c.drawRRect(r, paint((8, 5, 20), 225))
        c.drawRRect(r, strich((150, 100, 255), 3, 120 + 80 * k, MaskFilter=blur(4)))
        c.save()
        c.clipRRect(r, doAntiAlias=True)
        for spur, (x0, x1) in LANE.items():
            c.drawRect(skia.Rect(x0, OBEN_Y - 30, x1, FELD.bottom()), paint(FARBE[spur], 14))
            c.drawLine(x0, OBEN_Y, x0, FELD.bottom(), strich(FARBE[spur], 2, 50))
            c.drawLine(x1, OBEN_Y, x1, FELD.bottom(), strich(FARBE[spur], 2, 50))
        # Takt-Linien laufen mit
        for i in range(-1, 3):
            tb = tl.VORLAUF + (math.floor((t - tl.VORLAUF) / (4 * tl.BEAT)) + i) * 4 * tl.BEAT
            y = HIT_Y - (tb - t) * TEMPO
            if OBEN_Y < y < HIT_Y and tb < tl.SPIEL_ENDE:
                c.drawLine(LANE[tl.L][0], y, LANE[tl.R][1], y, strich((255, 255, 255), 2, 26))
        # Tiles
        for e in self.evs:
            t0, t1 = e["t0"], e["t1"]
            laenge = max(KURZ_PX, (t1 - t0) * TEMPO) if e["lang"] else KURZ_PX
            unten = HIT_Y - (t0 - t) * TEMPO
            oben = unten - laenge
            if oben > HIT_Y or unten < OBEN_Y - 60:
                continue
            a = 1.0
            if t > t0:
                if e["lang"]:
                    unten = HIT_Y
                    if oben >= HIT_Y - 4:
                        continue
                else:
                    a = max(0.0, 1 - (t - t0) / 0.12)
                    if a <= 0:
                        continue
                    unten, oben = HIT_Y, HIT_Y - KURZ_PX
            # oben sanft einblenden
            a *= clamp01((unten - OBEN_Y + 40) / 80)
            self._tile(e["spur"], oben, unten, e["lang"], a)
        c.restore()
        # Trefferlinie + Pads + Beschriftung
        c.drawLine(FELD.left() + 18, HIT_Y, FELD.right() - 18, HIT_Y, strich((255, 255, 255), 2, 80))
        for spur, (x0, x1) in LANE.items():
            aktiv = self._spur_aktiv(t, spur)
            fl = self._spur_blitz(t, spur)
            pad = skia.RRect.MakeRectXY(skia.Rect(x0 + 8, HIT_Y - 18, x1 - 8, HIT_Y + 18), 18, 18)
            c.drawRRect(pad, paint(FARBE[spur], 40 + 200 * aktiv))
            c.drawRRect(pad, strich(FARBE[spur], 4, 150 + 105 * max(aktiv, fl), MaskFilter=blur(2 + 10 * fl)))
            w = self.f_lane.measureText(NAME[spur])
            c.drawString(NAME[spur], (x0 + x1) / 2 - w / 2, 1858, self.f_lane,
                         paint(mix(FARBE[spur], (255, 255, 255), 0.25 + 0.5 * aktiv), 200 + 55 * aktiv))
        # Funken + Schockwelle
        for idx, e in enumerate(self.evs):
            d = t - e["t0"]
            if not 0 <= d < 0.45:
                continue
            x0, x1 = LANE[e["spur"]]
            farbe = FARBE[e["spur"]]
            for i, (w, v, gr) in enumerate(self.teilchen[idx]):
                ox = x0 + (x1 - x0) * (i + 0.5) / len(self.teilchen[idx])
                x = ox + math.cos(w) * v * d * 0.5
                y = HIT_Y + math.sin(w) * v * d + 900 * d * d
                c.drawCircle(x, y, gr * (1 - d / 0.9), paint(mix(farbe, (255, 255, 255), 0.4), 255 * (1 - d / 0.45) ** 1.5))
            rr = 20 + d * 300
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0 - rr * 0.15, HIT_Y - rr * 0.22, x1 + rr * 0.15, HIT_Y + rr * 0.22), 28, 28),
                        strich(farbe, 3, 200 * (1 - d / 0.45)))
        c.restore()

    def _spur_aktiv(self, t, spur):
        w = 0.0
        for e in self.evs:
            if e["spur"] == spur and e["t0"] <= t <= e["t1"] + 0.15:
                w = max(w, 1.0 if t <= e["t1"] else 1 - (t - e["t1"]) / 0.15)
        return w

    def _spur_blitz(self, t, spur):
        return max([math.exp(-(t - e["t0"]) / 0.2) for e in self.evs if e["spur"] == spur and e["t0"] <= t] or [0.0])

    def _tile(self, spur, oben, unten, lang, a):
        c = self.c
        x0, x1 = LANE[spur]
        farbe = FARBE[spur]
        r = skia.RRect.MakeRectXY(skia.Rect(x0 + 12, oben, x1 - 12, unten), 16, 16)
        c.drawRRect(r, paint(farbe, 140 * a, MaskFilter=blur(14)))
        c.drawRRect(r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
            [(0, oben), (0, unten)], [col(farbe, 110 * a), col(mix(farbe, (255, 255, 255), 0.3), 250 * a)])))
        c.drawRRect(r, strich((255, 255, 255), 3, 210 * a))
        if lang:
            xm = (x0 + x1) / 2
            if unten - oben > 40:
                c.drawLine(xm, oben + 18, xm, unten - 18, strich((255, 255, 255), 8, 170 * a))

    # ------------------------------------------------------------ Verbindung Spielfeld <-> Figur
    def _strahlen(self, t, alpha):
        c = self.c
        for e in self.evs:
            d = t - e["t0"]
            if not 0 <= d < 0.35 and not (e["lang"] and e["t0"] <= t <= e["t1"]):
                continue
            st = (math.exp(-d / 0.15) if d < 0.35 else 0) + (0.25 if e["lang"] and t <= e["t1"] else 0)
            x0, x1 = LANE[e["spur"]]
            ziele = [tl.L, tl.R] if e["spur"] == tl.B else [e["spur"]]
            for z in ziele:
                bx, by = BACKE_MITTE[z]
                p = skia.Path()
                p.moveTo((x0 + x1) / 2, OBEN_Y - 20)
                p.quadTo((x0 + x1) / 2, 1250, bx, by + 70)
                c.drawPath(p, strich(FARBE[e["spur"]], 10, 120 * st * alpha, MaskFilter=blur(10)))
                c.drawPath(p, strich(mix(FARBE[e["spur"]], (255, 255, 255), 0.5), 2.5, 160 * st * alpha))

    # ------------------------------------------------------------ Frame
    def frame(self, t):
        c = self.c
        c.clear(skia.Color(0, 0, 0))
        dx, dy = self._wackeln(t)
        c.save()
        c.translate(dx, dy)
        # Kamera: am Ende Fahrt aufs Gesicht
        z = ease((t - tl.T_ZOOM0) / (tl.T_ZOOM1 - tl.T_ZOOM0))
        c.save()
        if z > 0:
            wx, wy, sx_, sy_ = MX, 465, MX, 860
            zoom = 1 + 2.25 * z
            c.translate(wx + (sx_ - wx) * z, wy + (sy_ - wy) * z)
            c.scale(zoom, zoom)
            c.translate(-wx, -wy)
        self._hintergrund(t)
        im_spiel = t <= tl.SPIEL_ENDE
        cl = tl.anspannung(self.evs, tl.L, t) if im_spiel or t < tl.T_DREH0 else 0.0
        cr = tl.anspannung(self.evs, tl.R, t) if im_spiel or t < tl.T_DREH0 else 0.0
        ui = 1 - ease((t - tl.SPIEL_ENDE - 0.15) / 0.45)
        if ui > 0:
            self._strahlen(t, ui)
        self._figur(t, cl, cr)
        c.restore()
        self._spielfeld(t, ui)
        self._titel(t, 1 - ease((t - tl.T_ZOOM0) / 0.4))
        c.restore()
        return self.surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
