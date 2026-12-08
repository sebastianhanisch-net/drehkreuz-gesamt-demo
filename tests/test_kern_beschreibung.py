"""KERN.md ist vollständig genug: eine Umsetzung nur aus dem Text (hier bewusst schlicht und ohne Hilfsstrukturen des Kerns geschrieben) gibt dieselben Zahlen.

Die Umsetzung benutzt weder `dkg_scenario` noch `dkg_algorithm` noch `dkg_rng`; sie hält sich an die Abschnitte 2 bis 8 von KERN.md (Ablauf Tick für Tick, ohne Ereigniswarteschlange).
Verglichen werden die Eingaben (Ankünfte, Ziele, Räumzeiten, Zuordnung) und alle Zeitstempel auf 120 Konfigurationen des Abgleichs."""

import decimal
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KONFIGS = json.loads((ROOT / "kern_abgleich_konfigs.json").read_text(encoding="utf-8"))
M = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15


def mische(x):
    z = (x + GAMMA) & M
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M
    return z ^ (z >> 31)


class Strom:
    def __init__(self, seed, zweck, nr):
        h = mische(seed & M)
        h = mische(h ^ (((zweck + 1) * GAMMA) & M))
        h = mische(h ^ (((nr + 1) * GAMMA) & M))
        self.z = h

    def u64(self):
        self.z = (self.z + GAMMA) & M
        return mische(self.z - GAMMA)          # mische addiert GAMMA selbst: gleicher Ausgabeschritt wie in KERN.md Abschnitt 3

    def zufall(self):
        return (self.u64() >> 11) / float(1 << 53)

    def unter(self, n):
        return self.u64() % n


def gewichte(s):
    ctx = decimal.Context(prec=45)
    out = []
    for d in range(36):
        x = ctx.divide(decimal.Decimal(10 ** 9), ctx.power(decimal.Decimal(d + 1), decimal.Decimal(repr(float(s)))))
        out.append(int(x.quantize(decimal.Decimal(1), rounding=decimal.ROUND_HALF_EVEN, context=ctx)))
    return out


def lpt(w, grenze):
    last, anz, res = [0] * 12, [0] * 12, [0] * 36
    for d in sorted(range(36), key=lambda d: (-w[d], d)):
        kand = [c for c in range(12) if grenze is None or anz[c] < grenze]
        c = min(kand, key=lambda c: (last[c], c))
        res[d] = c
        last[c] += w[d]
        anz[c] += 1
    return res


def zuordnung(regel, w, seed, grenze):
    if regel == "K":
        return [d // 3 for d in range(36)]
    if regel == "P":
        return [(5 * (d // 3)) % 12 for d in range(36)]
    if regel == "Z":
        perm = list(range(36))
        st = Strom(seed, 4, 0)
        for i in range(35, 0, -1):
            j = st.unter(i + 1)
            perm[i], perm[j] = perm[j], perm[i]
        res = [0] * 36
        for i, d in enumerate(perm):
            res[d] = i // 3
        return res
    return lpt(w, None if regel == "L" else grenze)


def runde(z, n):
    q, rest = divmod(z, n)
    return q if 2 * rest < n or (2 * rest == n and q % 2 == 0) else q + 1


def ankunft(u, p, phi, w):
    if phi == 0:
        x = p * u
    else:
        a, b = p * (0.5 - w / 2.0), p * (0.5 + w / 2.0)
        F = (0.0, ((1 - phi) * a) / p, (((1 - phi) * b) / p) + phi, 1.0)
        X = (0.0, a, b, float(p))
        x = float(p)
        for i in range(3):
            if u < F[i + 1]:
                x = X[i] + ((u - F[i]) / (F[i + 1] - F[i])) * (X[i + 1] - X[i])
                break
    return min(int(x // 1), p - 1)


def eingaben(k, seed):
    w = gewichte(k["s"])
    zo = zuordnung(k["regel"], w, seed, k["zaehlgrenze"])
    if k["n"] is not None:
        n = k["n"]
    else:
        gl = lpt(w, 3)
        mg = max(sum(w[d] for d in range(36) if gl[d] == c) for c in range(12))
        n = int((((k["rho"] * k["p"]) * sum(w)) / (k["r"] * mg) + 0.5) // 1)
    st = Strom(seed, 1, 0)
    us = sorted(st.zufall() for _ in range(n))
    arr = [ankunft(u, k["p"], k["phi"], k["w"]) for u in us]
    st = Strom(seed, 2, 0)
    ges = sum(w)
    zd = []
    for _ in range(n):
        u = st.unter(ges)
        acc = 0
        for d in range(36):
            acc += w[d]
            if u < acc:
                break
        zd.append(d)
    chute = [zo[d] for d in zd]
    svc = []
    for c in range(12):
        m = chute.count(c)
        if k["art"] == "det":
            svc.append([k["r"]] * m)
        else:
            st = Strom(seed, 3, c)
            folge = []
            for _ in range(m):
                v = 1
                while st.unter(k["r"]) != 0:
                    v += 1
                folge.append(v)
            svc.append(folge)
    return n, arr, zd, chute, svc, zo


def ring(k, arr, chute, svc):
    L, kk, g, q = 60, k["k"], k["g"], k["q"]
    cpos = [5 * c + 2 for c in range(12)]
    spos = [(5 * runde(12 * j, kk)) % 60 for j in range(kk)]
    n = len(arr)
    grenze = k["ende"] if k["ende"] is not None else k["p"] + 80000
    bis_leer = k["ende"] is None
    ind, disc, loaded, miss, stat = [-1] * n, [-1] * n, [-1] * n, [0] * n, [-1] * n
    tray = [-1] * L
    schlange, im_system, naechste = [], 0, 0
    rutsche = [[] for _ in range(12)]              # Pakete in der Rutsche, vorn = in Räumung
    ende_der_raeumung = [None] * 12
    benutzt = [0] * 12
    letzte = [-10 ** 9] * kk
    summe_n = fenster = 0
    t = 0
    while t < grenze:
        leer = (not any(x >= 0 for x in tray)) and not schlange and all(e is None for e in ende_der_raeumung) and naechste >= n
        if bis_leer and leer:
            break
        if not any(x >= 0 for x in tray) and not schlange:
            kandidaten = [grenze]
            if naechste < n:
                kandidaten.append(arr[naechste])
            kandidaten += [e for e in ende_der_raeumung if e is not None]
            ziel = min(kandidaten)
            if ziel > t:
                summe_n += im_system * (ziel - t)
                t = ziel
                if t >= grenze:
                    break
        for c in range(12):                                          # Schritt 2
            if ende_der_raeumung[c] == t:
                x = rutsche[c].pop(0)
                loaded[x] = t
                im_system -= 1
                if k["warm"] <= t < (k["ende"] if k["ende"] is not None else grenze):
                    fenster += 1
                if rutsche[c]:
                    ende_der_raeumung[c] = t + svc[c][benutzt[c]]
                    benutzt[c] += 1
                else:
                    ende_der_raeumung[c] = None
        while naechste < n and arr[naechste] == t:                  # Schritt 3
            schlange.append(naechste)
            naechste += 1
            im_system += 1
        for c in range(12):                                          # Schritt 4
            j = (cpos[c] - t) % 60
            x = tray[j]
            if x >= 0 and chute[x] == c:
                if len(rutsche[c]) < q:
                    tray[j] = -1
                    disc[x] = t
                    rutsche[c].append(x)
                    if len(rutsche[c]) == 1:
                        ende_der_raeumung[c] = t + svc[c][benutzt[c]]
                        benutzt[c] += 1
                else:
                    miss[x] += 1
        for s in range(kk):                                          # Schritt 5
            j = (spos[s] - t) % 60
            if t - letzte[s] >= g and tray[j] < 0 and schlange:
                x = schlange.pop(0)
                tray[j] = x
                ind[x] = t
                stat[x] = s
                letzte[s] = t
        summe_n += im_system
        t += 1
        if bis_leer and not any(x >= 0 for x in tray) and not schlange and all(e is None for e in ende_der_raeumung) and naechste >= n:
            break
    return {"ind": ind, "disc": disc, "loaded": loaded, "miss": miss, "stat": stat, "fenster": fenster, "summe_n": summe_n, "t_ende": t}


@pytest.mark.parametrize("i", range(0, 240, 2))
def test_umsetzung_nur_aus_kern_md(i):
    import dkg_algorithm as A
    import dkg_scenario as S
    eintrag = KONFIGS[i]
    k, seed = eintrag["konfig"], eintrag["zufalls_seed"]
    n, arr, zd, chute, svc, zo = eingaben(k, seed)
    res = A.simuliere(S.Konfig.aus_dict(k), seed)
    assert (n, arr, zd, chute, svc, zo) == (res["n"], res["E"]["arr"], res["E"]["zd"], res["E"]["chute"], res["E"]["svc"], list(res["E"]["assign"]))
    mein = ring(k, arr, chute, svc)
    for feld in ("ind", "disc", "loaded", "miss", "stat", "fenster", "summe_n", "t_ende"):
        assert mein[feld] == res[feld], (i, feld)
