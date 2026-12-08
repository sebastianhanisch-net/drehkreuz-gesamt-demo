"""Handwerte (Plan P4 Abschnitt 5, `handbeispiele_P4.py`): jede der 55 Prüfungen des Handbeispiels als Test, gerechnet mit den Modulen dieser Demo
(Brüche in dkg_fluid, Ring-Winzinstanz in dkg_algorithm, Protokollprüfer dkg_pruefer, Überdeckungsanteil in dkg_evaluation).

Teil A (Fluid mit Brüchen): zwei Rutschen, Fenster P = 100, Rate 1/4, Frist D = 120, Spitze = die Hälfte der Pakete im Fenster [40, 60). Teil B (Ring, L = 6, Rutschen an den
Orten 2 und 5, eine Eingabestelle, g = 1, Räumzeit 3, N = 8): Zahlen sind verspätete Pakete von 8. Teil C: Überdeckungsanteil und Bezug (Zahlen von Hand).
Die Zählung der Prüfungen steht am Ende (`test_55_pruefungen`); ist das Handbeispiel der Planung vorhanden, rechnet ein Test es nach und vergleicht Zahl für Zahl."""

import importlib.util
from fractions import Fraction as Fr
from pathlib import Path

import pytest

import dkg_algorithm as A
import dkg_evaluation as EV
import dkg_fluid as F
import dkg_pruefer as PR

HIER = Path(__file__).resolve().parent
PLAN_BEISPIEL = HIER.parent.parent / "lagersimulation-planung" / "plaene" / "handbeispiele_P4.py"

ZAEHLER = {"n": 0}


def pruefe(bedingung, text=""):
    assert bedingung, text
    ZAEHLER["n"] += 1


# ================================================================================ Teil A
P, MU, FRIST = 100, Fr(1, 4), 120
SP_A, SP_B, SP_PHI = 40, 60, Fr(1, 2)
G_ANTEILE = (Fr(1, 2), Fr(1, 2))
Z_ANTEILE = (Fr(3, 4), Fr(1, 4))
ZELLEN_A = {"G": (G_ANTEILE, False), "S": (G_ANTEILE, True), "Z": (Z_ANTEILE, False), "SZ": (Z_ANTEILE, True)}


def spaet_a(n, anteile, spitze, ts=None):
    return F.fluid_spaet_bruch(n, anteile, spitze, P, SP_A, SP_B, SP_PHI, MU, FRIST, ts)


def teil_a():
    out = {}
    for n in (40, 60):
        v, je = {}, {}
        for name, (a, sp) in ZELLEN_A.items():
            je[name], v[name] = spaet_a(n, a, sp)
        w = v["SZ"] - v["S"] - v["Z"] + v["G"]
        out[n] = (v, je, w)
        dicht = {name: spaet_a(n, a, sp, ts=range(0, FRIST + 1))[1] for name, (a, sp) in ZELLEN_A.items()}
        pruefe(dicht == v, "Minimum an den Knicken = Minimum über alle ganzzahligen Ticks")
        pruefe(all(0 <= x <= 1 for x in v.values()), "Anteile in [0, 1]")
    v40, je40, w40 = out[40]
    pruefe(v40["G"] == 0 and v40["S"] == 0 and v40["Z"] == 0, "N = 40: keine Einzelwirkung allein verspätet")
    pruefe(je40["SZ"] == (Fr(4), Fr(0)), "N = 40: beide zusammen: vier Pakete der Rutsche A verspätet, B keins")
    pruefe(v40["SZ"] == Fr(1, 10) and w40 == Fr(1, 10), "N = 40: V_SZ = 10 Pp und W = +10 Pp")
    v60, je60, w60 = out[60]
    pruefe(v60["G"] == 0, "N = 60: gleichmäßig und G: keine Verspätung")
    pruefe(je60["S"] == (Fr(4), Fr(4)) and v60["S"] == Fr(2, 15), "N = 60: Spitze allein: 4 + 4 von 60 = 13,33 Pp")
    pruefe(je60["Z"] == (Fr(15), Fr(0)) and v60["Z"] == Fr(1, 4), "N = 60: Z allein: 15 von 60 = 25 Pp")
    pruefe(je60["SZ"] == (Fr(16), Fr(0)) and v60["SZ"] == Fr(4, 15), "N = 60: beide: 16 von 60 = 26,67 Pp")
    pruefe(w60 == Fr(-35, 3) * Fr(1, 100), "N = 60: W = -11,67 Pp")
    verlauf = {}
    for n in range(20, 100, 4):
        vv = {name: spaet_a(n, a, sp)[1] for name, (a, sp) in ZELLEN_A.items()}
        verlauf[n] = vv["SZ"] - vv["S"] - vv["Z"] + vv["G"]
    null = [n for n, x in verlauf.items() if x == 0]
    pos = [n for n, x in verlauf.items() if x > 0]
    neg = [n for n, x in verlauf.items() if x < 0]
    pruefe(null == [20, 24, 28, 32] and pos == [36, 40, 44, 48, 52] and neg == list(range(56, 100, 4)), "Hockey-Stick: null, positiv, negativ")
    return out, verlauf


# ================================================================================ Teil B
CPOS, STATION, RZ, N_PK = (2, 5), 0, 3, 8
DEST_G = (0, 1, 0, 1, 0, 1, 0, 1)
DEST_Z = (0, 0, 1, 0, 0, 1, 0, 0)
ARR_GL = (0, 2, 4, 6, 8, 10, 12, 14)
ARR_SP = (0, 3, 7, 7, 7, 7, 11, 15)
Q_GROSS = 8


def mini(arr, dest, q, tmax=300):
    """Ring-Winzinstanz mit dem Simulator der Demo; das Ergebnis im Format des Handbeispiels (ein, ent, vlad, verp)."""
    n_je = [sum(1 for d in dest if d == c) for c in range(2)]
    E = {"arr": list(arr), "chute": list(dest), "svc": [[RZ] * n_je[0], [RZ] * n_je[1]]}
    par = {"L": 6, "C": 2, "k": 1, "g": 1, "q": q, "cpos": list(CPOS), "spos": [STATION]}
    res = A.lauf(E, par, tmax, bis_leer=True)
    res["E"], res["par"] = E, par
    return res


def lindley(arr, dest):
    ein, ent, vlad = [], [], []
    letzte = -10 ** 9
    ende = [0, 0]
    for a, c in zip(arr, dest):
        e = max(a, letzte + 1)
        letzte = e
        en = e + CPOS[c]
        v = max(en, ende[c]) + RZ
        ende[c] = v
        ein.append(e)
        ent.append(en)
        vlad.append(v)
    return ein, ent, vlad


def spaet_b(res, frist):
    return sum(1 for v in res["loaded"] if v > frist)


def pruefe_protokoll(res, q, dest):
    """Verstöße gegen die Eigenschaften des Handbeispiels: Bilanz, Belegung <= q, Reihenfolge je Rutsche, Mindestabstand, Little; dazu der Protokollprüfer der Demo."""
    arr, ein, ent, vlad = res["arr"], res["ind"], res["disc"], res["loaded"]
    fehler = sum(1 for v in vlad if v < 0)
    fehler += len(PR.pruefe(res["E"], res["par"], res)) if res["leer"] else 0
    for c in range(2):
        idx = [i for i in range(len(arr)) if dest[i] == c]
        fehler += sum(1 for a, b in zip(sorted(idx, key=lambda i: ent[i]), sorted(idx, key=lambda i: vlad[i])) if a != b)
    fehler += sum(1 for i in range(len(arr)) if vlad[i] - ent[i] < RZ or ent[i] <= ein[i] or ein[i] < arr[i])
    fehler += 0 if sum(v - a for a, v in zip(arr, vlad)) == res["summe_n"] else 1
    return fehler


def max_belegung_ok(res, q):
    """Rutschenbelegung <= q aus den Zeitstempeln: Zahl der Pakete einer Rutsche zwischen Entnahme (einschließlich) und Verladung (ausschließlich) zu jedem Tick."""
    for c in range(2):
        idx = [i for i in range(len(res["arr"])) if res["chute_of"][i] == c]
        for t in range(res["t_ende"] + 1):
            if sum(1 for i in idx if res["disc"][i] <= t < res["loaded"][i]) > q:
                return False
    return True


def zellen_tab(q):
    zellen = {"G": (ARR_GL, DEST_G), "S": (ARR_SP, DEST_G), "Z": (ARR_GL, DEST_Z), "SZ": (ARR_SP, DEST_Z)}
    sim = {k: mini(a, d, q) for k, (a, d) in zellen.items()}
    for k, (a, d) in zellen.items():
        pruefe(pruefe_protokoll(sim[k], q, d) == 0 and max_belegung_ok(sim[k], q), "Protokollprüfung q = %d, Zelle %s" % (q, k))
    tab = {}
    for delta in range(-4, 17):
        f = 16 + delta
        v = {k: spaet_b(sim[k], f) for k in sim}
        tab[delta] = (v, v["SZ"] - v["S"] - v["Z"] + v["G"])
    return zellen, sim, tab


def teil_b():
    zellen, sim1, tab1 = zellen_tab(1)
    _, sim2, tab2 = zellen_tab(2)
    v, w = tab2[4]
    pruefe((v["G"], v["S"], v["Z"], v["SZ"]) == (1, 1, 0, 1) and w == 1, "q = 2, delta = 4: (1 1 0 1), W = +1")
    v, w = tab2[6]
    pruefe((v["G"], v["S"], v["Z"], v["SZ"]) == (0, 1, 0, 0) and w == -1, "q = 2, delta = 6: (0 1 0 0), W = -1")
    pruefe(tab2[-4][1] == 2 and tab2[0][1] == 0, "q = 2: delta = -4: W = +2, delta = 0: W = 0")
    pruefe(all(tab1[d][1] < 0 for d in range(-3, 9)), "q = 1: W < 0 für delta = -3 bis 8")
    v, w = tab1[0]
    pruefe((v["G"], v["S"], v["Z"], v["SZ"]) == (3, 3, 4, 3) and w == -1, "q = 1, delta = 0: (3 3 4 3), W = -1")
    v, w = tab1[2]
    pruefe((v["G"], v["S"], v["Z"], v["SZ"]) == (1, 3, 2, 2) and w == -2, "q = 1, delta = 2: (1 3 2 2), W = -2")
    pruefe(sim1["Z"]["miss"][1] == 3 and sum(sim1["Z"]["miss"]) == 3, "q = 1, Zelle Z: Paket 1 verpasst dreimal, sonst keiner")
    for k, (a, d) in zellen.items():
        s = mini(a, d, Q_GROSS)
        ein, ent, vlad = lindley(a, d)
        pruefe(s["ind"] == ein and s["disc"] == ent and s["loaded"] == vlad, "q groß: Ring = Lindley-Rechnung, Zelle " + k)
        pruefe(sum(s["miss"]) == 0, "q groß: keine Verpasser, Zelle " + k)
        pruefe(pruefe_protokoll(s, Q_GROSS, d) == 0, "Protokoll q groß, Zelle " + k)
        pruefe(s["loaded"] == sim2[k]["loaded"], "q = 2 ist in dieser Instanz schon wie q groß, Zelle " + k)
    pruefe(sim1["G"]["loaded"] == sim2["G"]["loaded"], "Zelle G unabhängig von q (nie voll)")
    # Negativkontrolle: ein Lauf mit q = 8 (Belegung bis 3), als q = 1 geprüft, fällt auf (der Simulator ohne q-Grenze des Handbeispiels ist hier der Lauf mit großem q)
    kaputt = mini(ARR_SP, DEST_Z, Q_GROSS)
    pruefe(not max_belegung_ok(kaputt, 1) or sum(1 for _ in PR.pruefe(dict(kaputt["E"]), dict(kaputt["par"], q=1), kaputt)) > 0,
           "Negativkontrolle: Lauf ohne wirksame q-Grenze fällt bei q = 1 auf")
    pruefe(len(ARR_GL) == len(ARR_SP) == len(DEST_G) == len(DEST_Z) == N_PK, "gleiche Paketzahl in allen Zellen")
    pruefe(sorted(ARR_SP) == list(ARR_SP) and sorted(ARR_GL) == list(ARR_GL), "Ankünfte aufsteigend")
    return tab1, tab2


# ================================================================================ Teil C
def teil_c():
    xref, xe, xz = Fr(100), Fr(92), Fr(95)
    le, lz = 100 * (xref - xe) / xref, 100 * (xref - xz) / xref
    pruefe((le, lz) == (8, 5), "Verluste 8 und 5 Prozent")

    def lam(xez):
        lez = 100 * (xref - xez) / xref
        w = lez - (le + lz)
        return w, EV.ueberdeckung(w, le, lz)["lam"]

    w_add, l_add = lam(xe + xz - xref)
    w_min, l_min = lam(min(xe, xz))
    w_mess, l_mess = lam(Fr(89))
    pruefe((w_add, l_add) == (0, 0), "additiv: W_X = 0, lambda = 0")
    pruefe((w_min, l_min) == (-5, 1), "Minimum: W_X = -5, lambda = 1")
    pruefe((w_mess, l_mess) == (-2, Fr(2, 5)), "gedachte Messung: W_X = -2, lambda = 2/5")

    def m2(xez):
        return abs(xez - min(xe, xz)) <= Fr(5, 100) * xref
    pruefe(m2(xe + xz - xref) and m2(min(xe, xz)) and m2(Fr(89)), "M2 erfüllt für additiv, Minimum und die gedachte Messung")
    fg, sg, fz, sz, fl, sl = 2, 10, 6, 20, 1, 5
    wg = (sz - fg) - (sg - fg) - (fz - fg)
    wl = (sz - fl) - (sl - fl) - (fz - fl)
    pruefe((wg, wl) == (6, 10), "W gegen G = 6, gegen L = 10")
    pruefe(wl - wg == (sg - fg) - (sl - fl) == 4, "W_L - W_G = V_S(G) - V_S(L) = 4")


# ================================================================================ Tests
@pytest.fixture(scope="module")
def lauf_alle():
    ZAEHLER["n"] = 0
    a = teil_a()
    b = teil_b()
    teil_c()
    return a, b, ZAEHLER["n"]


def test_teil_a_fluid_mit_bruechen(lauf_alle):
    (out, verlauf), _, _ = lauf_alle
    v40, _, w40 = out[40]
    v60, _, w60 = out[60]
    assert w40 == Fr(1, 10) and w60 == Fr(-7, 60)       # +10 Pp und -11,67 Pp (N = 40 Reserve, N = 60 Decke)
    assert (v40["SZ"], v60["SZ"]) == (Fr(1, 10), Fr(4, 15))
    assert verlauf[36] > 0 and verlauf[56] < 0 and verlauf[32] == 0


def test_teil_b_beide_vorzeichen_im_selben_beispiel(lauf_alle):
    _, (tab1, tab2), _ = lauf_alle
    assert tab2[4][1] == +1 and tab2[6][1] == -1        # q = 2: delta 4 positiv, delta 6 negativ
    assert all(tab1[d][1] < 0 for d in range(-3, 9))     # q = 1: stets negativ


def test_55_pruefungen(lauf_alle):
    """Die Zahl der Prüfungen ist die des Handbeispiels der Planung (letzte Zeile dort: GESAMT: 55 Prüfungen, 0 Fehler)."""
    assert lauf_alle[2] == 55


def test_gegenprobe_geaenderter_eingabewert_aendert_eine_geprueft_zahl():
    """Gegenprobe: q 1 -> 2 in Zelle SZ ändert die Zahl der Verpasser (3 -> 0) und damit eine geprüfte Zahl."""
    assert sum(mini(ARR_SP, DEST_Z, 1)["miss"]) != sum(mini(ARR_SP, DEST_Z, 2)["miss"])
    assert sum(mini(ARR_GL, DEST_Z, 1)["miss"]) == 3 and sum(mini(ARR_GL, DEST_Z, 2)["miss"]) == 0


def test_prueferfund_bei_absichtlich_falschem_q(lauf_alle):
    """Negativkontrolle des Protokollprüfers auf der Winzinstanz: ein Lauf mit q = 8, dessen Belegung 1 übersteigt, wird bei q = 1 beanstandet,
    bei q = 8 nicht."""
    res = mini(ARR_SP, DEST_Z, Q_GROSS)
    assert not max_belegung_ok(res, 1)
    assert PR.pruefe(res["E"], dict(res["par"], q=1), res), "der Prüfer muss die Belegung über q = 1 melden"
    assert PR.pruefe(res["E"], res["par"], res) == []


@pytest.mark.skipif(not PLAN_BEISPIEL.is_file(), reason="Handbeispiel der Planung nicht vorhanden")
def test_zahl_fuer_zahl_gegen_das_handbeispiel_der_planung():
    spec = importlib.util.spec_from_file_location("handbeispiele_P4", PLAN_BEISPIEL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main()                                            # 55 assert-Prüfungen des Handbeispiels laufen
    assert mod._geprueft == 55
    ZAEHLER["n"] = 0
    out, verlauf = teil_a()
    for n in (40, 60):
        v, je, w = mod.teil_a()[n]
        assert out[n][0] == v and out[n][1] == je and out[n][2] == w
    tab1, tab2 = teil_b()
    ref1, ref2 = mod.teil_b()
    assert tab1 == ref1 and tab2 == ref2
