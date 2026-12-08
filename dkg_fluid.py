"""Fluid-Rechnung ohne Ring und ohne Rutschenplatz q: ein unabhängiger Rechenweg und die Erklärung des Mechanismus „Reserve fängt Einzelverluste auf“.

Je Rutsche gilt: bis zur Frist abgefertigt = min über t von (Paketzahl der Rutsche mal Anteil F(t) der bis t angekommenen Pakete + Rate mal (Zeit bis zur Frist - t)),
höchstens die Paketzahl der Rutsche; verspätet ist der Rest. F ist stückweise linear (Knickpunkte 0, Beginn und Ende des Spitzenfensters, Ende des Anlieferfensters),
das Minimum liegt deshalb an den Knickpunkten. Zwei Fassungen: `*_bruch` rechnet mit Brüchen (Handbeispiel Teil A, exakt), `fluid_v` / `w_fluid` mit Gleitkomma für
die 12 Rutschen des Hub-Modells (feste Verzögerung L/2 = 30 Ticks von der Eingabe bis zur Rutsche, Rate 1/r)."""

from fractions import Fraction

import dkg_constants as C
import dkg_scenario as S

VERZOEGERUNG = C.L_RING // 2           # feste Laufzeit Eingabe bis Rutsche im Fluid-Modell des Hub-Modells


# ---- Brüche (Handbeispiel Teil A) ------------------------------------------------------------------------------------------------------------


def anteil_bis(t, spitze: bool, p, a, b, phi):
    """Anteil F(t) der Ankünfte bis t: gleichmäßig über [0, p) oder mit Anteil phi gleichverteilt im Fenster [a, b) und dem Rest gleichmäßig."""
    t = Fraction(t)
    if t >= p:
        return Fraction(1)
    if t <= 0:
        return Fraction(0)
    if not spitze:
        return t / p
    pts = [(Fraction(0), Fraction(0)), (Fraction(a), (1 - Fraction(phi)) * Fraction(a) / p),
           (Fraction(b), (1 - Fraction(phi)) * Fraction(b) / p + Fraction(phi)), (Fraction(p), Fraction(1))]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= t <= x1:
            return y0 + (y1 - y0) * (t - x0) / (x1 - x0)
    raise ValueError(t)


def abgefertigt_bruch(nc, spitze: bool, p, a, b, phi, mu, frist, ts=None):
    """Bis zur Frist abgefertigte Pakete einer Rutsche mit nc Paketen (Bruch). ts: Zeitpunkte des Minimums (Standard: die Knickpunkte und die Frist)."""
    ts = (0, a, b, p, frist) if ts is None else ts
    return min(min(nc * anteil_bis(t, spitze, p, a, b, phi) + mu * (frist - t) for t in ts if t <= frist), nc)


def fluid_spaet_bruch(n, anteile, spitze: bool, p, a, b, phi, mu, frist, ts=None):
    """(verspätete Pakete je Rutsche, Verspätungsanteil) im Fluid-Modell mit Brüchen."""
    je = tuple(max(n * x - abgefertigt_bruch(n * x, spitze, p, a, b, phi, mu, frist, ts), Fraction(0)) for x in anteile)
    return je, sum(je) / n


def w_bruch(n, anteile_bezug, anteile_regel, p, a, b, phi, mu, frist, ts=None):
    """Vier Zellen G (Bezug, gleichmäßig), S (Bezug, Spitze), Z (Regel, gleichmäßig), SZ (Regel, Spitze) und W = V_SZ - V_S - V_Z + V_G (Anteile, nicht Pp)."""
    zellen = {"G": (anteile_bezug, False), "S": (anteile_bezug, True), "Z": (anteile_regel, False), "SZ": (anteile_regel, True)}
    je, v = {}, {}
    for name, (anteile, sp) in zellen.items():
        je[name], v[name] = fluid_spaet_bruch(n, anteile, sp, p, a, b, phi, mu, frist, ts)
    return v["SZ"] - v["S"] - v["Z"] + v["G"], v, je


# ---- Gleitkomma für die 12 Rutschen des Hub-Modells --------------------------------------------------------------------------------------------


def _f_float(t: float, spitze: bool, p: int, phi: float, w: float) -> float:
    if t >= p:
        return 1.0
    if t <= 0:
        return 0.0
    if not spitze or phi == 0:
        return t / p
    a, b = p * (0.5 - w / 2.0), p * (0.5 + w / 2.0)
    xs = (0.0, a, b, float(p))
    fs = (0.0, (1 - phi) * a / p, (1 - phi) * b / p + phi, 1.0)
    for i in range(3):
        if t <= xs[i + 1]:
            if xs[i + 1] == xs[i]:
                return fs[i + 1]
            return fs[i] + (fs[i + 1] - fs[i]) * (t - xs[i]) / (xs[i + 1] - xs[i])
    return 1.0


def fluid_v(n: int, anteile, spitze: bool, delta: int, phi: float = C.SPITZE_STANDARD[0], w: float = C.SPITZE_STANDARD[1], p: int = C.P_FENSTER,
            r: int = C.R_MITTEL, verzoegerung: int = VERZOEGERUNG) -> float:
    """Verspätungsanteil in Pp im Fluid-Modell: je Rutsche min über die Knickpunkte t <= Tm = p + delta - verzoegerung von
    N_c F(t) + (Tm - t) / r, höchstens N_c; verspätet = N_c - abgefertigt; V = Summe über die Rutschen durch n."""
    tm = p + delta - verzoegerung
    a, b = p * (0.5 - w / 2.0), p * (0.5 + w / 2.0)
    knoten = [t for t in (0.0, a, b, float(p), float(tm)) if 0.0 <= t <= tm]
    mu = 1.0 / r
    spaet = 0.0
    for x in anteile:
        nc = n * x
        bedient = min(min(nc * _f_float(t, spitze, p, phi, w) + mu * (tm - t) for t in knoten), nc)
        spaet += max(nc - bedient, 0.0)
    return 100.0 * spaet / n


def anteile_je_rutsche(zuord, w) -> list[float]:
    """Anteil jeder Rutsche an allen Paketen (Summe der Zielgewichte der Rutsche durch die Summe aller Gewichte)."""
    last = S.last_je_rutsche(zuord, w)
    gesamt = float(sum(w))
    return [x / gesamt for x in last]


def w_fluid(rho: float, zufalls_seed: int, delta: int, phi: float = C.SPITZE_STANDARD[0], w: float = C.SPITZE_STANDARD[1], s: float = C.S_STANDARD,
            regel: str = "Z", bezug: str = "G", p: int = C.P_FENSTER, r: int = C.R_MITTEL) -> tuple[float, float, float, float]:
    """(W, V_S, V_Z, V_SZ) im Fluid-Modell in Pp; V_X relativ zur Zelle gleichmäßig mit dem Bezug. Die Zuordnung der Regel kommt aus dem Zufalls-Seed."""
    n = S.paketzahl(rho, p, r, s)
    gew = S.gewichte(s)
    sh_bezug = anteile_je_rutsche(S.zuordnung(bezug, gew), gew)
    sh_regel = anteile_je_rutsche(S.zuordnung(regel, gew, zufalls_seed), gew)
    basis = fluid_v(n, sh_bezug, False, delta, phi, w, p, r)
    vs = fluid_v(n, sh_bezug, True, delta, phi, w, p, r) - basis
    vz = fluid_v(n, sh_regel, False, delta, phi, w, p, r) - basis
    vsz = fluid_v(n, sh_regel, True, delta, phi, w, p, r) - basis
    return vsz - (vs + vz), vs, vz, vsz
