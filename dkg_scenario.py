"""Szenario des Hub-Modells: Konfiguration, ganzzahlige Zielgewichte, Zuordnung Ziel -> Rutsche (G, K, Z, P, L), Ankünfte, Ziele und Räumzeiten
aus den Zufallsströmen. Nur Standardbibliothek. Die Regeln stehen in KERN.md (Abschnitte 2 bis 6); jede Eingabe ist eine reine Funktion von
(Konfiguration, Zufalls-Seed), so dass sich Spitze, Zuordnung und Rutschenbegrenzung einzeln abschalten lassen, ohne dass sich ein anderer Strom ändert."""

import bisect
import decimal
import functools
import math
from dataclasses import asdict, dataclass, fields

import dkg_constants as C
from dkg_rng import strom

# ---- Konfiguration -------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Konfig:
    """Eine Einstellung des Hub-Modells. Alle Felder haben Standardwerte (Standardeinstellung des Plans)."""

    rho: float | None = 0.75            # Auslastung rho_avg der heißesten Rutsche bei Bezug G; bestimmt die Paketzahl, wenn n None ist
    n: int | None = None                # feste Paketzahl (hat Vorrang vor rho)
    p: int = C.P_FENSTER                # Anlieferfenster in Ticks
    q: int = 2                          # Rutschenplätze (das Paket in Bedienung eingeschlossen); C.UNENDLICH = Rutschenbegrenzung aus
    k: int = C.K_STANDARD               # Eingabestellen
    g: int = C.G_STANDARD               # Mindestabstand zwischen zwei Eingaben einer Stelle in Ticks
    r: int = C.R_MITTEL                 # mittlere Räumzeit in Ticks
    art: str = "geo"                    # Räumzeit "geo" (geometrisch, Mittel r) oder "det" (konstant r)
    s: float = C.S_STANDARD             # Schiefe der Zielgewichte (Zipf), s = 0 gleichverteilt
    regel: str = "G"                    # Zuordnung Ziel -> Rutsche: G, K, Z, P oder L
    zaehlgrenze: int | None = C.ZAEHLGRENZE_G   # Zählgrenze der Regel G (höchstens so viele Ziele je Rutsche)
    phi: float = 0.0                    # Spitze: Anteil der Pakete im Spitzenfenster; 0 = Spitze aus
    w: float = 0.2                      # Spitze: Breite des Spitzenfensters als Anteil von p
    ende: int | None = None             # None: Lauf bis zur Leerung (höchstens p + 80 000 Ticks); sonst Lauf bis Tick ende - 1
    warm: int = 0                       # Beginn des Messfensters für die Zahl der Räumungen (Durchsatz)

    def als_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def aus_dict(d: dict) -> "Konfig":
        namen = {f.name for f in fields(Konfig)}
        unbekannt = set(d) - namen
        if unbekannt:
            raise ValueError("unbekannte Felder in der Konfiguration: %s" % sorted(unbekannt))
        return Konfig(**d)


# ---- Orte ----------------------------------------------------------------------------------------------------------------------------------


def runde_zur_geraden(zaehler: int, nenner: int) -> int:
    """Zähler/Nenner auf die nächste ganze Zahl gerundet, bei genau .5 zur geraden Zahl (wie Python round), rein ganzzahlig."""
    q, rest = divmod(zaehler, nenner)
    if 2 * rest < nenner:
        return q
    if 2 * rest > nenner:
        return q + 1
    return q if q % 2 == 0 else q + 1


def orte(k: int, L: int = C.L_RING, n_rutschen: int = C.N_RUTSCHEN) -> tuple[list[int], list[int]]:
    """Orte der Rutschen (5 c + 2) und der Eingabestellen (5 * Rundung(12 j / k)) im Standardring (L = 60, 12 Rutschen)."""
    if L != 60 or n_rutschen != 12:
        raise ValueError("Orte gibt es nur für den Standardring; andere Ringe brauchen explizite Orte")
    if not 1 <= k <= C.K_MAX:
        raise ValueError("k muss zwischen 1 und %d liegen" % C.K_MAX)
    cpos = [5 * c + 2 for c in range(n_rutschen)]
    spos = [(5 * runde_zur_geraden(12 * j, k)) % L for j in range(k)]
    return cpos, spos


def parameter(konfig: Konfig) -> dict:
    cpos, spos = orte(konfig.k)
    return {"L": C.L_RING, "C": C.N_RUTSCHEN, "k": konfig.k, "g": konfig.g, "q": konfig.q, "cpos": cpos, "spos": spos}


# ---- Zielgewichte und Zuordnung --------------------------------------------------------------------------------------------------------------

_KONTEXT = decimal.Context(prec=45)


@functools.lru_cache(maxsize=64)
def gewichte(s: float, n_ziele: int = C.N_ZIELE) -> tuple[int, ...]:
    """Ganzzahlige Zielgewichte: Gewicht des Ziels d ist die nächste ganze Zahl zu 10^9 / (d + 1)^s (Rechnung mit decimal, 45 Stellen:
    auf jeder Plattform dieselben Zahlen; die Potenz mit gebrochenem Exponenten aus der C-Bibliothek wäre es nicht)."""
    exponent = decimal.Decimal(repr(float(s)))
    out = []
    for d in range(n_ziele):
        wert = _KONTEXT.divide(decimal.Decimal(C.GEWICHT_EINS), _KONTEXT.power(decimal.Decimal(d + 1), exponent))
        out.append(int(wert.quantize(decimal.Decimal(1), rounding=decimal.ROUND_HALF_EVEN, context=_KONTEXT)))
    return tuple(out)


def zuordnung(regel: str, w, seed: int = 0, zaehlgrenze: int | None = C.ZAEHLGRENZE_G, n_rutschen: int = C.N_RUTSCHEN) -> tuple[int, ...]:
    """Rutsche je Ziel (Tupel der Länge len(w)).

    G: Longest-Processing-Time: Ziele nach (Gewicht absteigend, Index aufsteigend), jedes auf die Rutsche mit der kleinsten bisherigen Last
       (Gleichstand: kleinste Rutschennummer) unter den Rutschen mit weniger als `zaehlgrenze` Zielen (Standard 3).
    L: wie G ohne Zählgrenze. K: Ziel d auf Rutsche d // 3 (die schwersten Ziele klumpen). P: Rutsche (5 (d // 3)) mod 12 (Lasten wie K, Lage verstreut).
    Z: zufällige Permutation aus dem Strom (seed, Zweck 4, Nummer 0), je drei aufeinanderfolgende auf eine Rutsche.
    `w` darf ganzzahlig oder Gleitkomma sein (nur Summen und Vergleiche)."""
    n_ziele = len(w)
    if n_ziele % n_rutschen:
        raise ValueError("Zahl der Ziele muss ein Vielfaches der Rutschenzahl sein")
    je = n_ziele // n_rutschen
    if regel == "K":
        return tuple(d // je for d in range(n_ziele))
    if regel == "P":
        return tuple((5 * (d // je)) % n_rutschen for d in range(n_ziele))
    if regel == "Z":
        perm = list(range(n_ziele))
        strom(seed, C.ZWECK_ZUORDNUNG, 0).shuffle(perm)
        res = [0] * n_ziele
        for i, d in enumerate(perm):
            res[d] = i // je
        return tuple(res)
    if regel in ("G", "L"):
        grenze = None if regel == "L" else zaehlgrenze
        if grenze is not None and grenze * n_rutschen < n_ziele:
            raise ValueError("Zählgrenze %d lässt %d Ziele auf %d Rutschen nicht zu" % (grenze, n_ziele, n_rutschen))
        last = [0] * n_rutschen
        zahl = [0] * n_rutschen
        res = [0] * n_ziele
        for d in sorted(range(n_ziele), key=lambda d: (-w[d], d)):
            c = min((c for c in range(n_rutschen) if grenze is None or zahl[c] < grenze), key=lambda c: (last[c], c))
            res[d] = c
            last[c] += w[d]
            zahl[c] += 1
        return tuple(res)
    raise ValueError("unbekannte Zuordnungsregel: %r" % (regel,))


def last_je_rutsche(zuord, w, n_rutschen: int = C.N_RUTSCHEN) -> list:
    out = [0] * n_rutschen
    for d, c in enumerate(zuord):
        out[c] += w[d]
    return out


def zuordnung_von(konfig: Konfig, zufalls_seed: int) -> tuple[int, ...]:
    return zuordnung(konfig.regel, gewichte(konfig.s), zufalls_seed, konfig.zaehlgrenze)


def paketzahl(rho: float, p: int, r: int, s: float) -> int:
    """N = Rundung(rho * p / (r * m_G)); m_G ist der größte Rutschenanteil der Gewichte bei Regel G mit Zählgrenze 3.
    Rechenreihenfolge (Gleitkomma): ((rho * p) * Summe) / (r * Maximum), dann floor(x + 0,5)."""
    w = gewichte(s)
    last = last_je_rutsche(zuordnung("G", w), w)
    x = ((rho * p) * sum(w)) / (r * max(last))
    return int(math.floor(x + 0.5))


# ---- Ankünfte ------------------------------------------------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=512)
def gleichverteilte(zufalls_seed: int, n: int) -> tuple[float, ...]:
    """n sortierte Gleichverteilte aus dem Strom (Zufalls-Seed, Zweck 1, Nummer 0) (53 Bit, Ziehungsreihenfolge = Reihenfolge der Ziehung, dann sortiert)."""
    rng = strom(zufalls_seed, C.ZWECK_ANKUNFT, 0)
    return tuple(sorted(rng.random() for _ in range(n)))


def ankunftszeit(u: float, p: int, phi: float, w: float) -> int:
    """Quantilfunktion des Ankunftsprofils: gleichmäßig auf [0, p) (phi = 0) oder Anteil phi der Pakete gleichverteilt im Fenster
    [p (0,5 - w/2), p (0,5 + w/2)), der Rest gleichmäßig über [0, p). Ergebnis: ganzer Tick in 0 bis p - 1."""
    if phi == 0:
        x = p * u
    else:
        a = p * (0.5 - w / 2.0)
        b = p * (0.5 + w / 2.0)
        fs = (0.0, (1 - phi) * a / p, (1 - phi) * b / p + phi, 1.0)
        xs = (0.0, a, b, float(p))
        x = float(p)
        for i in range(3):
            if u < fs[i + 1]:
                x = xs[i] + (u - fs[i]) / (fs[i + 1] - fs[i]) * (xs[i + 1] - xs[i])
                break
    return min(int(math.floor(x)), p - 1)


def ankuenfte(zufalls_seed: int, n: int, p: int, phi: float = 0.0, w: float = 0.2) -> list[int]:
    return [ankunftszeit(u, p, phi, w) for u in gleichverteilte(zufalls_seed, n)]


# ---- Ziele ---------------------------------------------------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=512)
def ziele(zufalls_seed: int, n: int, s: float) -> tuple[int, ...]:
    """Ziel je Paket: u = below(Summe der Gewichte) aus dem Strom (Zufalls-Seed, Zweck 2, Nummer 0), Ziel = kleinstes d mit u < kumulierte Summe bis d."""
    w = gewichte(s)
    kum = []
    summe = 0
    for x in w:
        summe += x
        kum.append(summe)
    rng = strom(zufalls_seed, C.ZWECK_ZIEL, 0)
    return tuple(min(bisect.bisect_right(kum, rng.below(summe)), len(w) - 1) for _ in range(n))


# ---- Räumzeiten ----------------------------------------------------------------------------------------------------------------------------

_RAEUM: dict = {}


def raeumzeiten(zufalls_seed: int, c: int, r: int, art: str, n: int) -> list[int]:
    """Die ersten n Räumzeiten der Rutsche c: geometrisch = Zahl der Versuche bis below(r) == 0 aus dem Strom (Zufalls-Seed, Zweck 3, Nummer c),
    konstant = r. Die Folge ist ein Anfangsstück: die ersten n Werte hängen nicht davon ab, wie viele insgesamt gebraucht werden."""
    if art == "det":
        return [int(r)] * n
    if art != "geo":
        raise ValueError("unbekannte Räumzeitart: %r" % (art,))
    eintrag = _RAEUM.get((zufalls_seed, c, r))
    if eintrag is None:
        if len(_RAEUM) > 6000:
            _RAEUM.clear()
        eintrag = _RAEUM[(zufalls_seed, c, r)] = (strom(zufalls_seed, C.ZWECK_RAEUM, c), [])
    rng, liste = eintrag
    while len(liste) < n:
        versuche = 1
        while rng.below(r) != 0:
            versuche += 1
        liste.append(versuche)
    return liste[:n]


# ---- Eingaben eines Laufs --------------------------------------------------------------------------------------------------------------------


def paketzahl_von(konfig: Konfig) -> int:
    if konfig.n is not None:
        return int(konfig.n)
    if konfig.rho is None:
        raise ValueError("Konfiguration braucht n oder rho")
    return paketzahl(konfig.rho, konfig.p, konfig.r, konfig.s)


def eingaben(konfig: Konfig, zufalls_seed: int, zuord=None) -> dict:
    """Alle Zufallseingaben eines Laufs: Ankunftszeit, Ziel, Rutsche je Paket und die Räumzeitfolge je Rutsche (Länge = Zahl der Pakete der Rutsche).
    `zuord` überschreibt die Zuordnung (z. B. für Vergleiche); die Ströme ändern sich dadurch nicht."""
    n = paketzahl_von(konfig)
    zuord = zuordnung_von(konfig, zufalls_seed) if zuord is None else tuple(zuord)
    zd = ziele(zufalls_seed, n, konfig.s)
    chute = [zuord[d] for d in zd]
    anzahl = [0] * C.N_RUTSCHEN
    for c in chute:
        anzahl[c] += 1
    return {
        "arr": ankuenfte(zufalls_seed, n, konfig.p, konfig.phi, konfig.w),
        "chute": chute,
        "zd": list(zd),
        "svc": [raeumzeiten(zufalls_seed, c, konfig.r, konfig.art, anzahl[c]) for c in range(C.N_RUTSCHEN)],
        "assign": list(zuord),
        "n": n,
    }
