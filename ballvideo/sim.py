"""2D-Physiksimulation: Bälle in einem Kreis mit zwei gegenläufig rotierenden Bogen-Armen.

Alle Werte wurden aus dem Referenzvideo gemessen (Einheit: Radius des Außenkreises = 1).
Koordinaten: Mathematisch (x rechts, y oben), Ursprung = Kreismittelpunkt = Zahnrad.

Regeln:
- Keine Schwerkraft, Bälle fliegen mit ~konstanter Geschwindigkeit, elastische Stöße
  an Außenkreis, Zahnrad, Armen und untereinander.
- Wird ein Ball zwischen beiden Armen eingeklemmt, zerplatzt er und es entstehen
  4 neue Bälle der nächsten Farbe.
"""
import math
import random
from dataclasses import dataclass, field

# --- Gemessene Geometrie -----------------------------------------------------
RING_R = 1.0          # Mittellinie des weißen Außenkreises
RING_T = 0.011        # Linienstärke Außenkreis
BALL_R = 0.039        # Ballradius
ARM_A = 0.338         # Radius des Bogens, auf dem ein Arm liegt (Arm läuft durch die Mitte)
ARM_T = 0.061         # Armstärke
ARM_SPAN = math.radians(196)  # Bogenlänge eines Arms (Winkel ab Zahnrad)
GEAR_R = 0.12         # Zahnrad-Radius (für Kollision)

# --- Gemessene Bewegung -------------------------------------------------------
# Arm 1 (oben zu Beginn): Spitze bei 149°, dreht +72°/s, Bogen läuft gegen den Uhrzeigersinn
# Arm 2 (unten zu Beginn): Spitze bei -146°, dreht -100°/s, Bogen läuft im Uhrzeigersinn
ARMS = [
    {"phi0": math.radians(149), "omega": math.radians(72), "sweep": +1},
    {"phi0": math.radians(-146), "omega": math.radians(-100), "sweep": -1},
]
BALL_SPEED = 1.0      # Radien pro Sekunde
MAX_TEMPO_FAKTOR = 1.6  # nie schneller als 1,6x Normaltempo
KINDER = 4            # neue Bälle pro zerplatztem Ball
PAKET_ABSTAND = 0.22  # Paket erscheint so weit außerhalb der Platzstelle
PAKET_TEMPO = 0.3     # Anfangstempo des Pakets (Anteil vom Normaltempo)


def _hex_gitter(n=60, abstand=2.06 * 0.039):
    pts = []
    for i in range(-6, 7):
        for j in range(-6, 7):
            x = abstand * (i + 0.5 * j)
            y = abstand * (math.sqrt(3) / 2 * j)
            pts.append((x, y))
    pts.sort(key=lambda q: q[0] ** 2 + q[1] ** 2)
    return pts[:n]


HEX = _hex_gitter()
MAX_BAELLE = 140
QUETSCH = 0.8        # Ball platzt, wenn der Spalt kleiner als 80 % seines Durchmessers ist
SCHUTZZEIT = 0.6
# Choreografie wie im Referenzvideo: Die Arme schließen sich alle 2,09 s, zerplatzen
# lassen sie Bälle aber nur bei jedem zweiten Mal (1,1 s / 5,3 s / 9,4 s / 13,6 s).
# Bei den anderen Malen werden eingeklemmte Bälle nur herausgedrückt.
ZYKLUS = 2 * math.pi / abs(ARMS[0]["omega"] - ARMS[1]["omega"])
ERSTES_PLATZEN = 1.07


# Höchstzahl zerplatzender Bälle je Schließen (Zyklus-Nr.) wie in der Referenz:
# 1 Magenta, 3 Türkis, 1 Orange; danach frei (max. 6).
PLATZ_LIMIT = {0: 1, 2: 3, 4: 1}


def zyklus_nr(t):
    return round((t - ERSTES_PLATZEN) / ZYKLUS)


def platzen_erlaubt(t, zaehler):
    k = zyklus_nr(t)
    return k % 2 == 0 and zaehler.get(k, 0) < PLATZ_LIMIT.get(k, 6)      # neu entstandene Bälle können so lange nicht zerplatzen


def arm_winkel(i, t):
    a = ARMS[i]
    return a["phi0"] + a["omega"] * t


def arm_geometrie(i, t):
    """Mittelpunkt des Bogens, Startwinkel (am Zahnrad), Laufrichtung."""
    phi = arm_winkel(i, t)
    cx, cy = ARM_A * math.cos(phi), ARM_A * math.sin(phi)
    return cx, cy, phi + math.pi, ARMS[i]["sweep"]


def naechster_punkt_arm(i, t, px, py):
    """Nächster Punkt auf der Mittellinie des Arms zu (px, py)."""
    cx, cy, psi0, s = arm_geometrie(i, t)
    dx, dy = px - cx, py - cy
    psi = math.atan2(dy, dx)
    u = (s * (psi - psi0)) % (2 * math.pi)
    if u <= ARM_SPAN:
        d = math.hypot(dx, dy) or 1e-9
        return cx + ARM_A * dx / d, cy + ARM_A * dy / d
    # Endpunkte (Kappen)
    pts = []
    for uu in (0.0, ARM_SPAN):
        ang = psi0 + s * uu
        pts.append((cx + ARM_A * math.cos(ang), cy + ARM_A * math.sin(ang)))
    return min(pts, key=lambda q: (q[0] - px) ** 2 + (q[1] - py) ** 2)


def arm_punkte(i, t, n=96):
    """Punkte der Arm-Mittellinie (für das Rendering)."""
    cx, cy, psi0, s = arm_geometrie(i, t)
    return [(cx + ARM_A * math.cos(psi0 + s * ARM_SPAN * k / (n - 1)),
             cy + ARM_A * math.sin(psi0 + s * ARM_SPAN * k / (n - 1))) for k in range(n)]


@dataclass
class Ball:
    x: float
    y: float
    vx: float
    vy: float
    gen: int
    geboren: float = 0.0
    id: int = 0
    geist_bis: float = -1.0   # bis dahin gleitet der Ball über einen Arm hinweg
    geist_arm: int = -1       # 0/1 = dieser Arm, 2 = beide


@dataclass
class Ereignis:
    t: float
    art: str          # "platzen", "arm", "wand", "ball", "zahnrad"
    x: float = 0.0
    y: float = 0.0
    gen: int = 0
    staerke: float = 1.0


@dataclass
class Simulation:
    seed: int = 1
    start_x: float = -0.391
    start_y: float = 0.181
    start_winkel: float = -0.6
    fps: int = 60
    substeps: int = 10
    t: float = 0.0
    baelle: list = field(default_factory=list)
    ereignisse: list = field(default_factory=list)

    def __post_init__(self):
        self.rng = random.Random(self.seed)
        self._next_id = 0
        self._paket = None         # aktuelles Ballpaket (Mitte, Geschwindigkeit, Zeit, Anzahl)
        self._platzzaehler = {}    # zerplatzte Bälle je Zyklus
        self._add(self.start_x, self.start_y,
                  BALL_SPEED * math.cos(self.start_winkel), BALL_SPEED * math.sin(self.start_winkel), 0)

    def _add(self, x, y, vx, vy, gen):
        b = Ball(x, y, vx, vy, gen, self.t, self._next_id)
        if self.t > 0:
            # neu entstandene Bälle gleiten anfangs über die Arme, statt herausgeschleudert zu werden
            b.geist_arm, b.geist_bis = 2, self.t + 0.3
        self.baelle.append(b)
        self._next_id += 1

    def schritt(self):
        """Simuliert ein Video-Frame."""
        dt = 1.0 / (self.fps * self.substeps)
        for _ in range(self.substeps):
            self._substep(dt)
            self.t += dt

    def _substep(self, dt):
        t = self.t
        zerplatzt = []
        for b in self.baelle:
            b.x += b.vx * dt
            b.y += b.vy * dt
            # Außenkreis
            d = math.hypot(b.x, b.y)
            lim = RING_R - RING_T / 2 - BALL_R
            if d > lim:
                nx, ny = b.x / d, b.y / d
                vn = b.vx * nx + b.vy * ny
                if vn > 0:
                    b.vx -= 2 * vn * nx
                    b.vy -= 2 * vn * ny
                    self.ereignisse.append(Ereignis(t, "wand", b.x, b.y, b.gen, vn))
                b.x, b.y = nx * lim, ny * lim
            # Zahnrad
            lim = GEAR_R + BALL_R
            if d < lim:
                nx, ny = b.x / (d or 1e-9), b.y / (d or 1e-9)
                vn = b.vx * nx + b.vy * ny
                if vn < 0:
                    b.vx -= 2 * vn * nx
                    b.vy -= 2 * vn * ny
                    self.ereignisse.append(Ereignis(t, "zahnrad", b.x, b.y, b.gen, -vn))
                b.x, b.y = nx * lim, ny * lim
            # Arme
            kontakte = []
            abstaende = []
            for i in range(2):
                if t < b.geist_bis and b.geist_arm in (i, 2):
                    # solange der Ball den Arm noch überlappt, Gleiten verlängern (kein Ruck am Ende)
                    qx, qy = naechster_punkt_arm(i, t, b.x, b.y)
                    if math.hypot(b.x - qx, b.y - qy) < ARM_T / 2 + BALL_R:
                        b.geist_bis = max(b.geist_bis, t + 0.03)
                    abstaende.append(1.0)
                    continue
                qx, qy = naechster_punkt_arm(i, t, b.x, b.y)
                dx, dy = b.x - qx, b.y - qy
                dist = math.hypot(dx, dy)
                abstaende.append(dist)
                lim = ARM_T / 2 + BALL_R
                if dist < lim:
                    nx, ny = (dx / dist, dy / dist) if dist > 1e-9 else (1.0, 0.0)
                    w = ARMS[i]["omega"]
                    sx, sy = -w * qy, w * qx          # Geschwindigkeit der Armoberfläche
                    rvx, rvy = b.vx - sx, b.vy - sy
                    vn = rvx * nx + rvy * ny
                    if vn < 0:
                        b.vx = sx + rvx - 2 * vn * nx
                        b.vy = sy + rvy - 2 * vn * ny
                        self.ereignisse.append(Ereignis(t, "arm", b.x, b.y, b.gen, -vn))
                    b.x, b.y = qx + nx * lim, qy + ny * lim
                    kontakte.append((nx, ny))
            if len(kontakte) == 2:
                (n1x, n1y), (n2x, n2y) = kontakte
                # Nur echtes Einklemmen: Spalt zwischen den Armen deutlich kleiner als der Ball
                spalt = abstaende[0] + abstaende[1] - ARM_T
                if n1x * n2x + n1y * n2y < -0.2 and spalt < QUETSCH * 2 * BALL_R:
                    if t - b.geboren > SCHUTZZEIT and platzen_erlaubt(t, self._platzzaehler):
                        zerplatzt.append(b)
                        k = zyklus_nr(t)
                        self._platzzaehler[k] = self._platzzaehler.get(k, 0) + 1
                    else:
                        # Nicht platzen: Ball gleitet fließend über den schnelleren Arm,
                        # statt ruckartig durch ihn hindurchgedrückt zu werden
                        b.geist_arm = 2
                        b.geist_bis = t + 0.25
            # Geschwindigkeit sanft auf Sollwert halten (wie in der Referenz)
            s = math.hypot(b.vx, b.vy) or 1e-9
            # Neue Bälle starten langsam als Paket und werden in ~1,2 s auf Normaltempo gebracht
            ziel = BALL_SPEED * (PAKET_TEMPO + (1 - PAKET_TEMPO) * min(1.0, (t - b.geboren) / 1.2)) \
                if b.geboren > 0 else BALL_SPEED
            k = 1 + (ziel / s - 1) * min(1.0, 6.0 * dt)
            # harte Obergrenze: eingeklemmte Bälle dürfen nicht "aufgepumpt" werden
            k = min(k, MAX_TEMPO_FAKTOR * ziel / s)
            b.vx *= k
            b.vy *= k

        # Ball-Ball-Stöße
        bl = self.baelle
        for i in range(len(bl)):
            a = bl[i]
            for j in range(i + 1, len(bl)):
                c = bl[j]
                dx, dy = c.x - a.x, c.y - a.y
                if abs(dx) > 2 * BALL_R or abs(dy) > 2 * BALL_R:
                    continue
                d2 = dx * dx + dy * dy
                if d2 < (2 * BALL_R) ** 2 and d2 > 1e-12:
                    d = math.sqrt(d2)
                    nx, ny = dx / d, dy / d
                    rv = (c.vx - a.vx) * nx + (c.vy - a.vy) * ny
                    if rv < 0:
                        a.vx += rv * nx; a.vy += rv * ny
                        c.vx -= rv * nx; c.vy -= rv * ny
                        self.ereignisse.append(Ereignis(self.t, "ball", a.x, a.y, a.gen, -rv))
                    ueber = (2 * BALL_R - d) / 2
                    a.x -= nx * ueber; a.y -= ny * ueber
                    c.x += nx * ueber; c.y += ny * ueber

        for b in zerplatzt:
            if b not in self.baelle:
                continue
            self.baelle.remove(b)
            self.ereignisse.append(Ereignis(self.t, "platzen", b.x, b.y, b.gen))
            self._spawne(b)

    def _spawne(self, b):
        """Neue Bälle erscheinen wie im Video als dicht gepacktes Paket außerhalb der
        Arme und lösen sich dann langsam auf. Mehrere Bälle, die kurz nacheinander
        platzen, füllen dasselbe Paket."""
        frei = MAX_BAELLE - len(self.baelle)
        n = max(0, min(KINDER, frei))
        p = self._paket
        if p is None or self.t - p["t"] > 0.25:
            d = math.hypot(b.x, b.y) or 1e-9
            ox, oy = b.x / d, b.y / d
            r = min(d + PAKET_ABSTAND, 0.78)
            w = math.atan2(oy, ox) + self.rng.uniform(-0.3, 0.3)
            p = self._paket = {"x": ox * r, "y": oy * r, "t": self.t, "n": 0,
                               "vx": math.cos(w), "vy": math.sin(w)}
        for k in range(n):
            hx, hy = HEX[p["n"] % len(HEX)]
            p["n"] += 1
            # langsame Explosion: gemeinsame Drift + radial vom Paketmittelpunkt weg
            d = math.hypot(hx, hy)
            if d < 1e-6:
                w = self.rng.uniform(0, 2 * math.pi)
                rx, ry = math.cos(w), math.sin(w)
            else:
                rx, ry = hx / d, hy / d
            vx = BALL_SPEED * (0.2 * p["vx"] + 0.4 * rx)
            vy = BALL_SPEED * (0.2 * p["vy"] + 0.4 * ry)
            self._add(p["x"] + hx, p["y"] + hy, vx, vy, b.gen + 1)


def simuliere(dauer=15.0, **kw):
    sim = Simulation(**kw)
    frames = []
    for _ in range(int(round(dauer * sim.fps))):
        frames.append([(b.x, b.y, b.gen, b.id, b.geboren) for b in sim.baelle])
        sim.schritt()
    return sim, frames


def platz_gruppen(ereignisse, fenster=0.4):
    zeiten = [e.t for e in ereignisse if e.art == "platzen"]
    gruppen = []
    for z in zeiten:
        if not gruppen or z - gruppen[-1][-1] > fenster:
            gruppen.append([z])
        else:
            gruppen[-1].append(z)
    return [(g[0], len(g)) for g in gruppen]
