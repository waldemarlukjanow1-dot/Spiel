"""2D-Physiksimulation: Bälle in einem Kreis mit zwei gegenläufig rotierenden Bogen-Armen.

Alle Werte wurden aus dem Referenzvideo gemessen (Einheit: Radius des Außenkreises = 1).
Koordinaten: Mathematisch (x rechts, y oben), Ursprung = Kreismittelpunkt = Zahnrad.

Regeln:
- Keine Schwerkraft, Bälle fliegen mit ~konstanter Geschwindigkeit, elastische Stöße
  an Außenkreis, Zahnrad, Armen und untereinander.
- Gerät ein Ball zwischen die beiden Arme, wird er von ihnen mitgenommen und
  sichtbar zusammengedrückt. Ist er platt genug, zerplatzt er und es entstehen
  4 neue Bälle der nächsten Farbe. Das passiert JEDES Mal: 1 → 4 → 16 → …
  bis der Kreis voll ist.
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
PAKET_TEMPO = 0.55    # Anfangstempo neuer Bälle (Anteil vom Normaltempo)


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
MAX_BAELLE = 420       # Kreis ist dann gut gefüllt
QUETSCH_DAUER = 0.3    # Höchstdauer des Quetschens (normal platzt der Ball, sobald der Spalt zu eng wird)
QUETSCH_MIN = 0.35     # so platt wird der Ball, bevor er platzt (35 % der Dicke)
SCHUTZZEIT = 0.3       # frisch entstandene Bälle gleiten so lange über die Arme
NEU_OHNE_STOSS = 0.2   # ... und stoßen so lange noch nicht mit anderen Bällen
ZYKLUS = 2 * math.pi / abs(ARMS[0]["omega"] - ARMS[1]["omega"])   # Arme schließen sich alle 2,09 s


ARM_VERSATZ = 0.0     # verschiebt die Arm-Stellung zeitlich (s), z. B. damit ein Quetschen genau auf den Schnitt fällt


def arm_winkel(i, t):
    a = ARMS[i]
    return a["phi0"] + a["omega"] * (t + ARM_VERSATZ)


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
    gefangen: bool = False
    gefangen_seit: float = 0.0
    quetsch: float = 1.0      # 1 = rund, <1 = zusammengedrückt (für Physik und Bild)
    q_winkel: float = 0.0     # Richtung, in der gedrückt wird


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
        self._add(self.start_x, self.start_y,
                  BALL_SPEED * math.cos(self.start_winkel), BALL_SPEED * math.sin(self.start_winkel), 0)

    def _add(self, x, y, vx, vy, gen):
        b = Ball(x, y, vx, vy, gen, self.t, self._next_id)
        if self.t > 0:
            # neu entstandene Bälle gleiten anfangs über die Arme, statt herausgeschleudert zu werden
            b.geist_arm, b.geist_bis = 2, self.t + SCHUTZZEIT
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
            b.quetsch = 1.0
            kontakte = []
            for i in range(2):
                qx, qy = naechster_punkt_arm(i, t, b.x, b.y)
                dx, dy = b.x - qx, b.y - qy
                dist = math.hypot(dx, dy)
                lim = ARM_T / 2 + BALL_R
                if t < b.geist_bis and b.geist_arm in (i, 2):
                    if dist < lim:   # noch über dem Arm -> weitergleiten, kein Ruck
                        b.geist_bis = max(b.geist_bis, t + 0.03)
                    continue
                nx, ny = (dx / dist, dy / dist) if dist > 1e-9 else (1.0, 0.0)
                kontakte.append((i, qx, qy, nx, ny, dist))
            gequetscht = False
            if len(kontakte) == 2:
                (_, q1x, q1y, n1x, n1y, d1), (_, q2x, q2y, n2x, n2y, d2) = kontakte
                # Ball steckt zwischen beiden Armen, wenn der Platz zwischen ihnen kleiner
                # als der Ball ist (Summe der Abstände) und er von beiden Seiten berührt wird
                eng = d1 + d2 < 2 * (ARM_T / 2 + BALL_R) * 1.01 and n1x * n2x + n1y * n2y < -0.2
                # Einmal gefangen bleibt gefangen, bis der Ball gequetscht ist und platzt
                if eng or (b.gefangen and d1 + d2 < 2 * (ARM_T / 2 + BALL_R) * 2.0):
                    # Ball sitzt zwischen beiden Armen: Er wird mitgenommen und gequetscht
                    gequetscht = True
                    spalt = math.hypot(q2x - q1x, q2y - q1y) - ARM_T
                    if not b.gefangen:
                        b.gefangen_seit = t
                    tau = (t - b.gefangen_seit) / QUETSCH_DAUER
                    # Der Ball wird genau so platt, wie der Spalt zwischen den Armen eng ist:
                    # er füllt den Spalt aus und ragt nie in einen Halbkreis hinein.
                    b.quetsch = max(QUETSCH_MIN, min(1.0, spalt / (2 * BALL_R)))
                    b.q_winkel = math.atan2(q2y - q1y, q2x - q1x)
                    # sanft in die Mitte zwischen den Armen ziehen (kein Sprung)
                    mx, my = (q1x + q2x) / 2, (q1y + q2y) / 2
                    k = min(1.0, dt * 40)
                    b.x += (mx - b.x) * k
                    b.y += (my - b.y) * k
                    w1, w2 = ARMS[0]["omega"], ARMS[1]["omega"]
                    b.vx = (-w1 * q1y - w2 * q2y) / 2
                    b.vy = (w1 * q1x + w2 * q2x) / 2
                    if not b.gefangen:
                        b.gefangen = True
                        self.ereignisse.append(Ereignis(t, "gefangen", b.x, b.y, b.gen))
                    # Platzen, sobald der Spalt zu eng ist (oder spätestens nach QUETSCH_DAUER)
                    if spalt <= QUETSCH_MIN * 2 * BALL_R or tau >= 1.0:
                        zerplatzt.append(b)
            if not gequetscht:
                b.gefangen = False
                for (i, qx, qy, nx, ny, dist) in kontakte:
                    lim = ARM_T / 2 + BALL_R
                    if dist >= lim:
                        continue
                    w = ARMS[i]["omega"]
                    sx, sy = -w * qy, w * qx          # Geschwindigkeit der Armoberfläche
                    rvx, rvy = b.vx - sx, b.vy - sy
                    vn = rvx * nx + rvy * ny
                    if vn < 0:
                        b.vx = sx + rvx - 2 * vn * nx
                        b.vy = sy + rvy - 2 * vn * ny
                        self.ereignisse.append(Ereignis(t, "arm", b.x, b.y, b.gen, -vn))
                    b.x, b.y = qx + nx * lim, qy + ny * lim
            # Geschwindigkeit sanft auf Sollwert halten (wie in der Referenz)
            s = math.hypot(b.vx, b.vy) or 1e-9
            # Neue Bälle starten langsam als Paket und werden in ~1,2 s auf Normaltempo gebracht
            ziel = BALL_SPEED * (PAKET_TEMPO + (1 - PAKET_TEMPO) * min(1.0, (t - b.geboren) / 1.2)) \
                if b.geboren > 0 else BALL_SPEED
            k = 1 + (ziel / s - 1) * min(1.0, 6.0 * dt)
            # harte Obergrenze: eingeklemmte Bälle dürfen nicht "aufgepumpt" werden
            k = min(k, MAX_TEMPO_FAKTOR * ziel / s)
            if not gequetscht:
                b.vx *= k
                b.vy *= k

        # Ball-Ball-Stöße (Raster, damit auch Hunderte Bälle schnell bleiben)
        zelle = 2 * BALL_R
        raster = {}
        for b in self.baelle:
            raster.setdefault((int((b.x + 2) / zelle), int((b.y + 2) / zelle)), []).append(b)
        for (cx, cy), liste in raster.items():
            nachbarn = []
            for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1), (1, -1)):
                nachbarn.append(raster.get((cx + ox, cy + oy), ()))
            for a_i, a in enumerate(liste):
                for k, nl in enumerate(nachbarn):
                    kand = nl[a_i + 1:] if k == 0 else nl
                    for c in kand:
                        self._stoss(a, c)

        for b in zerplatzt:
            if b not in self.baelle:
                continue
            self.baelle.remove(b)
            self.ereignisse.append(Ereignis(self.t, "platzen", b.x, b.y, b.gen))
            self._spawne(b)

    def _stoss(self, a, c):
        if a.gefangen and c.gefangen:
            return                      # beide werden gerade gequetscht: dürfen sich überlappen
        t = self.t
        if t - a.geboren < NEU_OHNE_STOSS and a.geboren > 0 or t - c.geboren < NEU_OHNE_STOSS and c.geboren > 0:
            return                      # frisch entstandene Bälle quellen erst heraus
        dx, dy = c.x - a.x, c.y - a.y
        d2 = dx * dx + dy * dy
        if d2 >= (2 * BALL_R) ** 2 or d2 < 1e-12:
            return
        d = math.sqrt(d2)
        nx, ny = dx / d, dy / d
        rv = (c.vx - a.vx) * nx + (c.vy - a.vy) * ny
        if rv < 0:
            if not a.gefangen:
                a.vx += rv * nx; a.vy += rv * ny
            if not c.gefangen:
                c.vx -= rv * nx; c.vy -= rv * ny
        # Überlappung sanft auflösen (max. Weg je Teilschritt), damit nichts springt
        ueber = min((2 * BALL_R - d) / 2, 0.0025)
        if a.gefangen:
            c.x += nx * 2 * ueber; c.y += ny * 2 * ueber
        elif c.gefangen:
            a.x -= nx * 2 * ueber; a.y -= ny * 2 * ueber
        else:
            a.x -= nx * ueber; a.y -= ny * ueber
            c.x += nx * ueber; c.y += ny * ueber

    def _spawne(self, b):
        """Aus dem gequetschten Ball werden 4 neue: Sie quellen an der Quetschstelle
        heraus (kleines 2x2-Paket) und fliegen nach außen auseinander."""
        n = max(0, min(KINDER, MAX_BAELLE - len(self.baelle)))
        d = math.hypot(b.x, b.y) or 1e-9
        ox, oy = b.x / d, b.y / d
        px, py = b.x + ox * 0.05, b.y + oy * 0.05
        grund = math.atan2(oy, ox)
        for k in range(n):
            w = grund + (k - (n - 1) / 2) * 0.55 + self.rng.uniform(-0.15, 0.15)
            rx, ry = math.cos(w), math.sin(w)
            v = BALL_SPEED * 0.55
            self._add(px + rx * 1.05 * BALL_R, py + ry * 1.05 * BALL_R, v * rx, v * ry, b.gen + 1)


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
