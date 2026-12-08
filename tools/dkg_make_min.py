"""Vorrechnen der Minimum- und Überdeckungs-Auswertung (Durchsatzmaß in Überlast, Faktoren Eingabe verengt E und Zuordnung Z, Überdeckungsanteil λ).

    <test-venv>\\python.exe -X utf8 -B tools\\dkg_make_min.py [--teil NAME ...] [--check] [--procs 2] [--list]

Offene Läufe über 16 000 Ticks mit Einschwingzeit 4 000, ρ_nom 1,2, Paketzahl N = Rundung(ρ_nom · 12 / r · 16 000) (N-Modus), Maß = Räumungen je Tick im Messfenster.
Die 51 verschiedenen Einstellungen (s, q, r, Eingabe verengt (k, g)) sind die der Vormessung (zwei Ziehungen, Duplikate entfernt) als feste Liste; Zufalls-Seeds 11400 bis 11499.
Vier Zellen je Einstellung und Zufalls-Seed: weit (k 4, g 4) oder eng, Zuordnung G oder Z. L_X = Verlust in % von X_ref (weit, G); W_X = L_EZ − (L_E + L_Z);
λ = −mittel(W_X) / mittel(min(L_E, L_Z)) (Definition des Plans 2.5; 0 additiv, 1 Minimum), Standardfehler durch Bootstrap über die Zufalls-Seeds
(2 000 Ziehungen, SplitMix64-Strom (20261213, Zweck 6, Nummer je Zelle)). Klasse und Strukturzelle kommen aus `dkg_evaluation.ueberdeckung` (reine Funktion).
Kontrollen mit denselben Rohdaten: künstlich additiv (X_EZ = X_E + X_Z − X_ref) und künstlich Minimum (X_EZ = min(X_E, X_Z)).

Teile: m1, m2, m3 (Einstellungen 0 bis 16, 17 bis 33, 34 bis 50; Dateien `data\\min_<Teil>.json`) und `zusammen` (aus den drei Dateien, `data\\min_zusammen.json`)."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dkg_vorrechnen as V  # noqa: E402

import dkg_constants as C  # noqa: E402
import dkg_evaluation as EV  # noqa: E402
import dkg_experiment as X  # noqa: E402
from dkg_rng import strom  # noqa: E402

T = 16000
WARM = 4000
RHO_NOM = 1.2
N_BOOT = 2000
BOOT_SEED = 20261213
ZWECK_BOOT = 6
# (s, q, r, k_eng, g_eng) der 51 verschiedenen Einstellungen der Vormessung (Ziehungen 20261211 und 20261212, Reihenfolge der Ziehung, Duplikate entfernt)
EINSTELLUNGEN = (
    (0.3, 1, 32, 1, 3), (0.7, 4, 32, 2, 4), (0.3, 1, 16, 2, 3), (0.3, 1, 32, 1, 2), (0.5, 4, 16, 2, 4), (0.5, 1, 32, 2, 3), (0.3, 2, 24, 2, 4), (0.3, 2, 32, 2, 4),
    (0.5, 4, 32, 2, 3), (0.5, 2, 16, 2, 3), (0.3, 1, 16, 1, 3), (0.7, 1, 32, 1, 2), (0.7, 2, 32, 2, 4), (0.3, 2, 16, 1, 3), (0.5, 2, 32, 2, 3), (0.7, 1, 16, 2, 4),
    (0.7, 2, 32, 1, 2), (0.5, 4, 16, 1, 2), (0.3, 1, 24, 2, 4), (0.7, 1, 32, 2, 4), (0.3, 2, 24, 1, 3), (0.5, 1, 24, 1, 3), (0.7, 4, 24, 2, 3), (0.7, 2, 16, 2, 3),
    (0.3, 4, 32, 1, 3), (0.3, 4, 24, 1, 2), (0.5, 4, 16, 2, 3), (0.3, 1, 32, 2, 3), (0.3, 4, 16, 2, 4), (0.7, 1, 24, 1, 3), (0.3, 4, 32, 2, 3), (0.5, 4, 32, 1, 2),
    (0.7, 1, 16, 1, 3), (0.7, 1, 32, 1, 3), (0.7, 4, 32, 2, 3), (0.3, 4, 16, 1, 3), (0.5, 2, 16, 1, 3), (0.7, 2, 24, 2, 4), (0.5, 4, 24, 1, 3), (0.3, 2, 16, 1, 2),
    (0.5, 1, 16, 1, 3), (0.5, 1, 32, 1, 2), (0.5, 2, 32, 1, 3), (0.7, 4, 16, 2, 4), (0.5, 2, 16, 1, 2), (0.7, 4, 32, 1, 2), (0.7, 2, 24, 2, 3), (0.7, 1, 24, 1, 2),
    (0.7, 4, 32, 1, 3), (0.3, 2, 32, 1, 2), (0.7, 1, 32, 2, 3))
M_TEILE = {"m1": range(0, 17), "m2": range(17, 34), "m3": range(34, 51)}


def min_aufgabe(arg):
    """(Index der Einstellung, Zufalls-Seed) -> Durchsatz (Räumungen je Tick) der vier Zellen weit|G, weit|Z, eng|G, eng|Z."""
    i, seed = arg
    s, q, r, k, g = EINSTELLUNGEN[i]
    out = {}
    for ename, (kk, gg) in (("weit", (4, 4)), ("eng", (k, g))):
        for regel in ("G", "Z"):
            out["%s|%s" % (ename, regel)] = X.durchsatz_zelle(X.offene_konfig(RHO_NOM, T, r, q, s, kk, gg, regel), seed)
    return out


def _bootstrap_se(w, mn, nr):
    """Standardfehler von λ = −mittel(W)/mittel(mn) durch Ziehen mit Zurücklegen über die Zufalls-Seeds (SplitMix64-Strom)."""
    n = len(w)
    rng = strom(BOOT_SEED, ZWECK_BOOT, nr)
    lams = []
    for _ in range(N_BOOT):
        idx = [rng.below(n) for _ in range(n)]
        sw = sum(w[j] for j in idx)
        sm = sum(mn[j] for j in idx)
        lams.append(-sw / sm if sm > 0 else 0.0)
    return EV.mittel_se(lams)[1]


def auswerten(ref, xe, xz, xez, nr) -> dict:
    """Kennzahlen einer Einstellung über die Zufalls-Seeds: Verluste, W_X, λ mit Bootstrap-Standardfehler, Klasse aus der reinen Funktion `ueberdeckung`."""
    le = [EV.verlust_prozent(r, x) for r, x in zip(ref, xe)]
    lz = [EV.verlust_prozent(r, x) for r, x in zip(ref, xz)]
    lez = [EV.verlust_prozent(r, x) for r, x in zip(ref, xez)]
    w = [c - (a + b) for a, b, c in zip(le, lz, lez)]
    mn = [min(a, b) for a, b in zip(le, lz)]
    le_m, lz_m, lez_m, mn_m = (EV.mittel_se(v)[0] for v in (le, lz, lez, mn))
    w_m, w_se = EV.mittel_se(w)
    if min(le_m, lz_m) < C.BODEN_PROZENT or mn_m <= 0:
        u = EV.ueberdeckung(w_m, le_m, lz_m)
        se_lam = None
    else:
        se_lam = _bootstrap_se(w, mn, nr)
        u = EV.ueberdeckung(w_m, mn_m, mn_m, se_lam)            # Zähler und Nenner wie im Plan: Mittel von W_X durch Mittel von min(L_E, L_Z)
    ref_m = EV.mittel_se(ref)[0]
    dmin = abs(EV.mittel_se(xez)[0] - min(EV.mittel_se(xe)[0], EV.mittel_se(xz)[0])) / ref_m
    return {"L_E": le_m, "L_Z": lz_m, "L_EZ": lez_m, "W_X": w_m, "se_W_X": w_se, "klasse_W": EV.klasse_w(w_m, w_se), "min_L": mn_m,
            "lam": None if u["lam"] is None else float(u["lam"]), "se_lam": se_lam, "klasse": u["klasse"], "struktur": u["struktur"], "m2_abstand": dmin}


def m_teil(indizes, procs: int) -> dict:
    aufgaben = [(i, sd) for i in indizes for sd in V.SEEDS]
    erg = V.parallel(min_aufgabe, aufgaben, procs, chunk=8)
    out = {"_meta": {"teil": "Überdeckung, Einstellungen %d bis %d" % (indizes[0], indizes[-1]), "zufalls_seeds": [V.SEEDS[0], V.SEEDS[-1]], "n_seeds": len(V.SEEDS),
                     "rho_nom": RHO_NOM, "t": T, "warm": WARM, "n_boot": N_BOOT}}
    n = len(V.SEEDS)
    for pos, i in enumerate(indizes):
        out["einstellung=%02d" % i] = m_auswertung(i, erg[pos * n:(pos + 1) * n])
    return out


def m_auswertung(i: int, zs: list) -> dict:
    """Eintrag einer Einstellung aus den Ergebnissen von `min_aufgabe` über die Zufalls-Seeds."""
    ref = [z["weit|G"] for z in zs]
    xe = [z["eng|G"] for z in zs]
    xz = [z["weit|Z"] for z in zs]
    xez = [z["eng|Z"] for z in zs]
    s, q, r, k, g = EINSTELLUNGEN[i]
    e = {"i": i, "s": s, "q": q, "r": r, "k": k, "g": g, "n_pakete": X.offene_konfig(RHO_NOM, T, r, q, s, 4, 4, "G").n}
    e.update(auswerten(ref, xe, xz, xez, i))
    if e["struktur"]:
        e["kontrolle_add"] = auswerten(ref, xe, xz, [a + b - c for a, b, c in zip(xe, xz, ref)], 1000 + 2 * i)
        e["kontrolle_min"] = auswerten(ref, xe, xz, [min(a, b) for a, b in zip(xe, xz)], 1001 + 2 * i)
    return e


def m_einstellung(i: int, procs: int = 1) -> dict:
    return m_auswertung(i, V.parallel(min_aufgabe, [(i, sd) for sd in V.SEEDS], procs, chunk=8))


# ---- Zusammenfassung aus den drei Dateien ----------------------------------------------------------------------------------------------------


def zusammen(procs: int = 1) -> dict:
    """Zählung über alle 51 Einstellungen (nur aus den gespeicherten Dateien min_m1 bis min_m3)."""
    zellen = []
    for name in M_TEILE:
        d = V.lade("min_" + name)
        zellen += [d[k] for k in sorted(d) if k.startswith("einstellung=")]
    zellen.sort(key=lambda e: e["i"])
    u = EV.ueberdeckung_zaehlung([{"struktur": e["struktur"], "klasse": e["klasse"], "lam": e["lam"]} for e in zellen])
    st = [e for e in zellen if e["struktur"]]
    n = len(st)
    n_neg = sum(1 for e in st if e["W_X"] < 0)
    n_sig_neg = sum(1 for e in st if e["klasse_W"] == -1)
    n_sig_pos = sum(1 for e in st if e["klasse_W"] == 1)
    n_teil = sum(1 for e in st if e["lam"] - 2 * e["se_lam"] > 0)            # mindestens teilweise überdeckt (N1-b)
    ka = [e["kontrolle_add"] for e in st]
    km = [e["kontrolle_min"] for e in st]
    return {
        "_meta": {"teil": "Überdeckung gesamt", "n_einstellungen": len(zellen), "n_seeds": len(V.SEEDS)},
        "zaehlung": {"struktur": u["struktur"], "m": u["m"], "klassen": u["klassen"], "lam_median": u["median"], "text": u["text"]},
        "w_x": {"negativ": n_neg, "sig_negativ": n_sig_neg, "sig_positiv": n_sig_pos, "n_struktur": n, "teilweise_ueberdeckt": n_teil},
        "kontrolle_add": {"summe_nah": sum(1 for e in ka if e["klasse"] == "Summe-nah"), "lam_median": EV.ueberdeckung_zaehlung(ka)["median"] if ka else 0.0},
        "kontrolle_min": {"minimum_nah": sum(1 for e in km if e["klasse"] == "Minimum-nah"), "lam_median": EV.ueberdeckung_zaehlung(km)["median"] if km else 0.0},
        "m2": {"gemessen": sum(1 for e in st if e["m2_abstand"] <= 0.05), "additive_kontrolle": sum(1 for e in ka if e["m2_abstand"] <= 0.05)},
        "boden": len(zellen) - n, "boden_nur_wegen_mittel_der_minima": sum(1 for e in zellen if not e["struktur"] and min(e["L_E"], e["L_Z"]) >= C.BODEN_PROZENT),
        "lam_min": min((e["lam"] for e in st), default=0.0), "lam_max": max((e["lam"] for e in st), default=0.0),
        "lam_ueber_1": sum(1 for e in st if e["lam"] > 1), "lam_unter_0": sum(1 for e in st if e["lam"] < 0),
        "median_ist_zahl": math.isfinite(u["median"]),
    }


def teile() -> dict:
    t = {name: (lambda procs, idx=list(idx): m_teil(idx, procs)) for name, idx in M_TEILE.items()}
    t["zusammen"] = zusammen
    return t


if __name__ == "__main__":
    sys.exit(V.cli("Minimum- und Überdeckungs-Auswertung (Dateien data/min_<Teil>.json)", teile(), "min_"))
