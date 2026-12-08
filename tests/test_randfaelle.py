"""Randfälle des Kerns: leere und winzige Läufe, ein Tray, eine Stelle, großer Abstand, q = 1, Spitze am Rand, Zählgrenze, ungültige Eingaben."""


import pytest

import dkg_algorithm as A
import dkg_constants as C
import dkg_pruefer as PR
import dkg_scenario as S


def laufe(konfig, seed=1):
    par = S.parameter(konfig)
    E = S.eingaben(konfig, seed)
    res = A.lauf(E, par, (konfig.ende or konfig.p + 300), bis_leer=True, kappe=konfig.p + C.KAPPE_NACH_P)
    return E, par, res


def test_null_pakete():
    E, par, res = laufe(S.Konfig(rho=None, n=0, p=100))
    assert res["loaded"] == [] and res["leer"] and PR.pruefe(E, par, res) == []


def test_ein_paket_dauer_ist_entfernung_plus_raeumzeit():
    konfig = S.Konfig(rho=None, n=1, p=50, k=1, art="det", r=5, regel="K")
    E, par, res = laufe(konfig)
    a = E["arr"][0]
    c = E["chute"][0]
    dist = (par["cpos"][c] - par["spos"][0]) % par["L"]
    assert res["ind"][0] == a and res["disc"][0] == a + dist and res["loaded"][0] == a + dist + 5 and res["miss"][0] == 0


def test_eine_stelle_grosser_abstand():
    konfig = S.Konfig(rho=0.5, p=400, k=1, g=60, q=C.UNENDLICH)
    E, par, res = laufe(konfig, 3)
    ind = sorted(res["ind"])
    assert all(b - a >= 60 for a, b in zip(ind, ind[1:])) and PR.pruefe(E, par, res) == []


def test_q_eins_alle_pakete_kommen_an():
    konfig = S.Konfig(rho=0.9, p=500, q=1, regel="K")
    E, par, res = laufe(konfig, 4)
    assert res["leer"] and all(v > 0 for v in res["loaded"]) and sum(res["miss"]) > 0
    assert PR.pruefe(E, par, res) == []


def test_alle_pakete_an_eine_rutsche_und_q_eins():
    """Eine einzige Rutsche bekommt alles (Gewichte mit s sehr groß machen Ziel 0 dominant); q = 1 verlangt eine Räumung nach der anderen."""
    konfig = S.Konfig(rho=None, n=30, p=300, q=1, s=6.0, regel="K", art="det", r=10)
    E, par, res = laufe(konfig, 5)
    assert res["leer"] and PR.pruefe(E, par, res) == []
    c = max(set(E["chute"]), key=E["chute"].count)
    zeiten = sorted(res["loaded"][i] for i in range(30) if E["chute"][i] == c)
    assert all(b - a >= 10 for a, b in zip(zeiten, zeiten[1:]))


@pytest.mark.parametrize("phi,w", [(0.5, 1.0), (1.0, 0.2), (0.5, 0.02), (1.0, 1.0)])
def test_spitze_am_rand_ankuenfte_im_fenster(phi, w):
    konfig = S.Konfig(rho=0.5, p=1000, phi=phi, w=w)
    E = S.eingaben(konfig, 6)
    assert E["arr"] == sorted(E["arr"]) and 0 <= E["arr"][0] and E["arr"][-1] <= 999
    if phi == 1.0:
        a, b = 1000 * (0.5 - w / 2), 1000 * (0.5 + w / 2)
        assert all(a - 1 <= x <= b for x in E["arr"])


def test_zaehlgrenze_wirkt():
    w = S.gewichte(0.5)
    for grenze in (3, 4, 6):
        z = S.zuordnung("G", w, zaehlgrenze=grenze)
        assert max(z.count(c) for c in range(12)) <= grenze
    assert max(S.zuordnung("L", w).count(c) for c in range(12)) >= 1
    with pytest.raises(ValueError):
        S.zuordnung("G", w, zaehlgrenze=2)


def test_zuordnung_ist_zulaessig_und_jede_rutsche_hat_drei_ziele_bei_k_p_z():
    w = S.gewichte(0.9)
    for regel in ("K", "P", "Z"):
        z = S.zuordnung(regel, w, 17)
        assert sorted(z) == sorted(c for c in range(12) for _ in range(3))


def test_g_ist_besser_oder_gleich_k_bei_hoechster_rutschenlast():
    w = S.gewichte(0.9)
    hoechst = {r: max(S.last_je_rutsche(S.zuordnung(r, w, 3), w)) for r in ("G", "K", "L")}
    assert hoechst["G"] <= hoechst["K"] and hoechst["L"] <= hoechst["G"]


def test_ungueltige_eingaben():
    with pytest.raises(ValueError):
        S.zuordnung("X", S.gewichte(0.5))
    with pytest.raises(ValueError):
        S.orte(0)
    with pytest.raises(ValueError):
        S.orte(C.K_MAX + 1)
    with pytest.raises(ValueError):
        S.Konfig.aus_dict({"rho": 0.5, "unbekannt": 1})


def test_konfig_rundreise():
    k = S.Konfig(rho=0.6, q=3, regel="Z", phi=0.4, w=0.3)
    assert S.Konfig.aus_dict(k.als_dict()) == k


def test_kappe_ohne_leerung_meldet_nicht_leer():
    """Überlast: mit sehr kurzer Kappe endet der Lauf nicht leer und meldet das (kein stilles Abschneiden)."""
    konfig = S.Konfig(rho=1.2, p=2000, q=1, regel="K")
    par = S.parameter(konfig)
    E = S.eingaben(konfig, 7)
    res = A.lauf(E, par, 2100, bis_leer=True, kappe=2100)
    assert not res["leer"] and any(v < 0 for v in res["loaded"])


def test_paketzahl_formel_und_gleiches_n_fuer_alle_regeln():
    for rho in (0.5, 0.75, 1.05):
        ns = {S.paketzahl_von(S.Konfig(rho=rho, p=20000, regel=r)) for r in ("G", "K", "Z", "L")}
        assert len(ns) == 1
    assert S.paketzahl(0.75, 20000, 24, 0.5) > 4000
