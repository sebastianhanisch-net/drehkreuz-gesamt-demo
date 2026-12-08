"""Zweitumsetzung des Hub-Modells allein nach KERN.md. Schnittstelle: simuliere(konfig, zufalls_seed)."""

import bisect
import decimal
import hashlib
import math

try:
    from zweit_rng import strom
    from zweit_takt import laufe
except ImportError:  # als Paket importiert
    from .zweit_rng import strom
    from .zweit_takt import laufe

STANDARD = {
    "rho": 0.75, "n": None, "p": 20000, "q": 2, "k": 4, "g": 4, "r": 24, "art": "geo",
    "s": 0.5, "regel": "G", "zaehlgrenze": 3, "phi": 0.0, "w": 0.2, "ende": None, "warm": 0,
}

D = 36
C = 12


def gewichte(s):
    ctx = decimal.Context(prec=45)
    ex = decimal.Decimal(repr(float(s)))
    gew = []
    for d in range(D):
        pw = ctx.power(decimal.Decimal(d + 1), ex)
        wert = ctx.divide(decimal.Decimal(10 ** 9), pw)
        gew.append(int(wert.to_integral_value(rounding=decimal.ROUND_HALF_EVEN)))
    return gew


def zuordnung_lpt(gew, grenze):
    """G (grenze = Zählgrenze) bzw. L (grenze = None). Liefert (Rutsche je Ziel, Lasten)."""
    reihe = sorted(range(D), key=lambda d: (-gew[d], d))
    last = [0] * C
    anz = [0] * C
    zu = [0] * D
    for d in reihe:
        best = None
        for c in range(C):
            if grenze is not None and anz[c] >= grenze:
                continue
            if best is None or last[c] < last[best]:
                best = c
        zu[d] = best
        last[best] += gew[d]
        anz[best] += 1
    return zu, last


def zuordnung(regel, gew, zaehlgrenze, seed):
    if regel == "K":
        return [d // 3 for d in range(D)]
    if regel == "P":
        return [(5 * (d // 3)) % 12 for d in range(D)]
    if regel == "Z":
        perm = list(range(D))
        strom(seed, 4, 0).shuffle(perm)
        zu = [0] * D
        for i in range(D):
            zu[perm[i]] = i // 3
        return zu
    if regel == "G":
        if zaehlgrenze * C < D:
            raise ValueError("Zählgrenze zu klein")
        return zuordnung_lpt(gew, zaehlgrenze)[0]
    if regel == "L":
        return zuordnung_lpt(gew, None)[0]
    raise ValueError("unbekannte Regel " + str(regel))


def paketzahl(k):
    if k["n"] is not None:
        return int(k["n"])
    gew = gewichte(k["s"])
    summe = sum(gew)
    _, last = zuordnung_lpt(gew, 3)
    m_g = max(last)
    x = ((k["rho"] * k["p"]) * float(summe)) / (k["r"] * float(m_g))
    return int(math.floor(x + 0.5))


def ankuenfte(k, seed, N):
    p = k["p"]
    st = strom(seed, 1, 0)
    u = sorted(st.random() for _ in range(N))
    phi, w = k["phi"], k["w"]
    out = []
    if phi > 0:
        a = p * (0.5 - w / 2.0)
        b = p * (0.5 + w / 2.0)
        F = [0.0, ((1 - phi) * a) / p, (((1 - phi) * b) / p) + phi, 1.0]
        X = [0.0, a, b, float(p)]
    for ui in u:
        if phi > 0:
            x = float(p)
            for i in range(3):
                if ui < F[i + 1]:
                    x = X[i] + ((ui - F[i]) / (F[i + 1] - F[i])) * (X[i + 1] - X[i])
                    break
        else:
            x = p * ui
        out.append(min(int(math.floor(x)), p - 1))
    return out


def ziele(seed, N, gew):
    st = strom(seed, 2, 0)
    summe = sum(gew)
    kum = []
    acc = 0
    for x in gew:
        acc += x
        kum.append(acc)
    out = []
    for _ in range(N):
        u = st.below(summe)
        d = bisect.bisect_right(kum, u)  # kleinstes d mit u < kum[d]
        out.append(min(d, D - 1))
    return out


def raeumzeiten(k, seed, anzahl):
    folgen = []
    for c in range(C):
        if k["art"] == "det":
            folgen.append([int(k["r"])] * anzahl[c])
        else:
            st = strom(seed, 3, c)
            r = int(k["r"])
            f = []
            for _ in range(anzahl[c]):
                z = 1
                while st.below(r) != 0:
                    z += 1
                f.append(z)
            folgen.append(f)
    return folgen


def simuliere(konfig, zufalls_seed):
    k = dict(STANDARD)
    k.update({a: b for a, b in konfig.items()})
    seed = int(zufalls_seed) % (1 << 64)
    gew = gewichte(k["s"])
    N = paketzahl(k)
    arr = ankuenfte(k, seed, N)
    zd = ziele(seed, N, gew)
    assign = zuordnung(k["regel"], gew, k["zaehlgrenze"], seed)
    chute = [assign[d] for d in zd]
    anzahl = [0] * C
    for c in chute:
        anzahl[c] += 1
    svc = raeumzeiten(k, seed, anzahl)
    erg = laufe(k["p"], k["q"], k["k"], k["g"], k["ende"], k["warm"], arr, chute, svc)
    erg.update({"arr": arr, "chute_of": chute, "E": {"arr": arr, "chute": chute, "zd": zd, "svc": svc, "assign": assign, "n": N},
                "par": {"n": N}, "konfig": k})
    return erg


def pruefsumme(werte):
    return hashlib.sha256(",".join(str(int(x)) for x in werte).encode("utf-8")).hexdigest()


def pruefsumme_svc(svc):
    return hashlib.sha256(";".join(",".join(str(int(x)) for x in f) for f in svc).encode("utf-8")).hexdigest()


def zusammenfassung(erg):
    E = erg["E"]
    hs = {
        "arr": pruefsumme(E["arr"]), "zd": pruefsumme(E["zd"]), "chute": pruefsumme(E["chute"]),
        "svc": pruefsumme_svc(E["svc"]), "ind": pruefsumme(erg["ind"]), "disc": pruefsumme(erg["disc"]),
        "loaded": pruefsumme(erg["loaded"]), "miss": pruefsumme(erg["miss"]), "stat": pruefsumme(erg["stat"]),
    }
    zaehler = {key: erg[key] for key in ("fenster", "summe_n", "t_ende", "leer", "in_ring", "queue", "n_rutsche", "insys")}
    N = E["n"]
    erste = [[erg["arr"][i], erg["chute_of"][i], erg["ind"][i], erg["disc"][i], erg["loaded"][i], erg["miss"][i], erg["stat"][i]]
             for i in range(min(5, N))]
    return {"n": N, "assign": E["assign"], "hash": hs, "zaehler": zaehler, "erste": erste}
