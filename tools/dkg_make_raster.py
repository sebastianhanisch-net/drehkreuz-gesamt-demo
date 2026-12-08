"""Vorrechnen der Raster R (Reserve über Auslastung, q, Frist), N5 (Bezug G gegen L) und N2 (Fluid gegen Simulation) mit den Zufalls-Seeds 11400 bis 11499 (N2: die ersten 20).

    <test-venv>\\python.exe -X utf8 -B tools\\dkg_make_raster.py [--teil NAME ...] [--check] [--procs 2] [--list]

Teile (je unter 8 Minuten mit zwei Prozessen; Dateien `data\\raster_<Teil>.json`):
  r_q1, r_q2, r_q4, r_qinf   Raster über ρ ∈ 0,50 bis 0,95 (Schritt 0,05) und 1,05, 1,15; Spitze φ 0,5 / w 0,2, k 4, g 4, r 24 (geometrisch), s 0,5;
                             Sammelfristen δ ∈ DELTAS aus einem Lauf je Zelle; Zuordnung Z gegen den Bezug G (alle q), K gegen G (nur q = 2), Z gegen den Bezug L (q = 2 und unendlich = N5).
  n2_qinf, n2_q2, n2_q1      N2: fünf Varianten V1 bis V5 × sieben ρ, 20 Zufalls-Seeds (11400 bis 11419), je q; dazu die Fluid-Rechnung ohne Ring (dkg_fluid.w_fluid) auf denselben Zufalls-Seeds.
Zellenschlüssel in den Dateien: `q=<q>|rho=<ρ>|<Bezug><Regel>` (R, N5: `GZ`, `GK`, `LZ`) bzw. `<Variante>|rho=<ρ>` (N2). Werte sind je Frist δ (Reihenfolge `delta`) Listen:
V_G, V_S, V_Z, V_SZ, W in Pp aller Pakete (Mittel über die Zufalls-Seeds), `se_*` Standardfehler, `klasse` (+1 signifikant positiv, −1 signifikant negativ, 0 nicht signifikant),
`W_h1` und `W_h2` (Mittel von W über die erste und zweite Hälfte der Zufalls-Seeds: zeigt die Stichprobenabhängigkeit der Höhe), `identitaet_max` (nur LZ: größte Abweichung von
W_L − W_G = V_S(G) − V_S(L) je Zufalls-Seed)."""

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dkg_vorrechnen as V  # noqa: E402

import dkg_constants as C  # noqa: E402
import dkg_evaluation as EV  # noqa: E402
import dkg_experiment as X  # noqa: E402
import dkg_fluid as FL  # noqa: E402
import dkg_scenario as S  # noqa: E402

RHO_R = C.RHO_RASTER_BREIT                       # 0,50 bis 0,95 und 1,05, 1,15
FRISTEN_R = X.fristen_sammel(C.DELTAS)
I400 = C.DELTAS.index(400)
I1500 = C.DELTAS.index(1500)
PHI, W_SPITZE = C.SPITZE_STANDARD
N2_RHOS = (0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15)
N2_VARIANTEN = {"V1": (0.5, 0.2, 400, 0.5), "V2": (0.3, 0.3, 400, 0.5), "V3": (0.6, 0.1, 0, 0.5), "V4": (0.5, 0.2, 1000, 0.5), "V5": (0.5, 0.2, 400, 0.8)}   # (phi, w, delta, s)
N2_SEEDS = C.BAU_SEEDS[:20]
Q_TEILE = {"r_q1": 1, "r_q2": 2, "r_q4": 4, "r_qinf": C.UNENDLICH}
N2_TEILE = {"n2_qinf": C.UNENDLICH, "n2_q2": 2, "n2_q1": 1}
KOMBI = {"GZ": ("G", "Z"), "GK": ("G", "K"), "LZ": ("L", "Z")}


def regeln_von(q: int) -> tuple:
    """Zusätzliche Zuordnungen neben G und Z: K nur bei q = 2; L (Bezug) bei q = 2 und unendlich."""
    return (("K",) if q == 2 else ()) + (("L",) if q in (2, C.UNENDLICH) else ())


def kombis_von(q: int) -> tuple:
    return ("GZ",) + (("GK",) if q == 2 else ()) + (("LZ",) if q in (2, C.UNENDLICH) else ())


# ---- R und N5 --------------------------------------------------------------------------------------------------------------------------------


def r_aufgabe(arg):
    """(q, ρ, Zufalls-Seed): Zahl der verspäteten Pakete je Frist δ in den Zellen F (gleichmäßig) und S (Spitze) mit den Regeln G, Z, ggf. K, L; und die Paketzahl n."""
    q, rho, seed = arg
    konfig = S.Konfig(rho=rho, q=q, k=C.K_STANDARD, g=C.G_STANDARD, r=C.R_MITTEL, art="geo", s=C.S_STANDARD, regel="G", phi=PHI, w=W_SPITZE)
    n = S.paketzahl_von(konfig)
    basis = replace(konfig, n=n, rho=None)
    z = {"n": n}
    for regel in ("G", "Z") + regeln_von(q):
        for spitze in (False, True):
            k = replace(basis, regel=regel, phi=PHI if spitze else 0.0)
            z[("S|" if spitze else "F|") + regel], n_zelle = X.lauf_zelle(k, seed, FRISTEN_R)
            assert n_zelle == n
    return z


def r_teil(q: int, procs: int) -> dict:
    aufgaben = [(q, rho, sd) for rho in RHO_R for sd in V.SEEDS]
    erg = V.parallel(r_aufgabe, aufgaben, procs)
    out = {"_meta": {"teil": "R und N5 für q=%s" % V.QNAME[q], "q": V.QNAME[q], "zufalls_seeds": [V.SEEDS[0], V.SEEDS[-1]], "n_seeds": len(V.SEEDS),
                     "delta": list(C.DELTAS), "rho": list(RHO_R), "phi": PHI, "w": W_SPITZE, "k": C.K_STANDARD, "g": C.G_STANDARD, "r": C.R_MITTEL, "s": C.S_STANDARD,
                     "kombinationen": {k: "Bezug %s, Regel %s" % KOMBI[k] for k in kombis_von(q)}}}
    for i, rho in enumerate(RHO_R):
        out.update(r_auswertung(q, rho, erg[i * len(V.SEEDS):(i + 1) * len(V.SEEDS)]))
    return out


def r_auswertung(q: int, rho: float, zs: list) -> dict:
    """Zellen (Schlüssel -> Eintrag) für ein (q, ρ) aus den Ergebnissen von `r_aufgabe` über die Zufalls-Seeds."""
    out, tab = {}, {}
    for kombi in kombis_von(q):
        bezug, regel = KOMBI[kombi]
        je_seed = [X.w_je_frist(z, bezug, regel) for z in zs]               # [Seed][Frist] -> Dict
        tab[kombi] = je_seed
        zellen = [V.zelle_statistik([ze[j] for ze in je_seed], mit_haelften=True) for j in range(len(C.DELTAS))]
        eintrag = {"n": zs[0]["n"], "delta": list(C.DELTAS)}
        for feld in ("V_G", "V_S", "V_Z", "V_SZ", "W", "se_V_G", "se_V_S", "se_V_Z", "se_V_SZ", "se_W", "klasse", "W_h1", "W_h2"):
            eintrag[feld] = [c[feld] for c in zellen]
        if kombi == "LZ":
            eintrag["identitaet_max"] = max(abs((l_["W"] - g_["W"]) - (g_["V_S"] - l_["V_S"])) for gs, ls in zip(tab["GZ"], je_seed) for g_, l_ in zip(gs, ls))
        out["q=%s|rho=%.2f|%s" % (V.QNAME[q], rho, kombi)] = eintrag
    return out


# ---- N2 --------------------------------------------------------------------------------------------------------------------------------------


def n2_aufgabe(arg):
    v, rho, q, seed = arg
    phi, w, delta, s = N2_VARIANTEN[v]
    konfig = S.Konfig(rho=rho, q=q, k=C.K_STANDARD, g=C.G_STANDARD, r=C.R_MITTEL, art="geo", s=s, regel="G", phi=phi, w=w)
    return X.vier_zellen(konfig, seed, X.fristen_sammel((delta,)), "G", "Z")


def n2_teil(q: int, procs: int) -> dict:
    aufgaben = [(v, rho, q, sd) for v in N2_VARIANTEN for rho in N2_RHOS for sd in N2_SEEDS]
    erg = V.parallel(n2_aufgabe, aufgaben, procs)
    out = {"_meta": {"teil": "N2 für q=%s" % V.QNAME[q], "q": V.QNAME[q], "zufalls_seeds": [N2_SEEDS[0], N2_SEEDS[-1]], "n_seeds": len(N2_SEEDS),
                     "varianten": {v: {"phi": p[0], "w": p[1], "delta": p[2], "s": p[3]} for v, p in N2_VARIANTEN.items()}, "rho": list(N2_RHOS),
                     "k": C.K_STANDARD, "g": C.G_STANDARD, "r": C.R_MITTEL, "bezug": "G", "regel": "Z"}}
    i = 0
    for v in N2_VARIANTEN:
        for rho in N2_RHOS:
            k, e = n2_auswertung(v, rho, erg[i * len(N2_SEEDS):(i + 1) * len(N2_SEEDS)])
            out[k] = e
            i += 1
    return out


def n2_auswertung(v: str, rho: float, zs: list) -> tuple:
    """(Schlüssel, Eintrag) einer N2-Zelle aus den Ergebnissen von `n2_aufgabe` über die Zufalls-Seeds; dazu die Fluid-Rechnung auf denselben Zufalls-Seeds."""
    phi, w, delta, s = N2_VARIANTEN[v]
    st = V.zelle_statistik([X.w_je_frist(z, "G", "Z")[0] for z in zs])
    st["n"] = zs[0]["n"]
    st["W_fluid"] = EV.mittel_se([FL.w_fluid(rho, sd, delta, phi, w, s)[0] for sd in N2_SEEDS])[0]
    return "%s|rho=%.2f" % (v, rho), st


def teile() -> dict:
    t = {}
    for name, q in Q_TEILE.items():
        t[name] = (lambda procs, q=q: r_teil(q, procs))
    for name, q in N2_TEILE.items():
        t[name] = (lambda procs, q=q: n2_teil(q, procs))
    return t




if __name__ == "__main__":
    sys.exit(V.cli("Raster R, N5, N2 (Dateien data/raster_<Teil>.json)", teile(), "raster_"))
