"""Bezug der Wechselwirkung (G gegen L): Identität W_L - W_G = V_S(G) - V_S(L), gleiche Paketzahl (die Tabellen der Zuordnung gegen die Vormessung stehen in test_vormessung_gleich.py).

W_X = V_SZ - V_S(X) - V_Z + V_X (alle relativ zur Zelle F|X). Die Zelle S|Regel und F|Regel sind für beide Bezüge dieselben Läufe; es bleiben V_S und V_X. Daraus
folgt die Identität aus ganzen Zahlen (verspätete Pakete), also bis auf Rundung der Umrechnung in Pp exakt."""

import pytest

import dkg_constants as C
import dkg_experiment as X
import dkg_scenario as S


def konfig(rho=0.9, q=2, regel="Z"):
    return S.Konfig(rho=rho, p=6000, q=q, k=4, g=4, regel=regel, phi=0.5, w=0.2, s=0.5)


def zeilen(seed, q, fristen):
    z_g = X.vier_zellen(konfig(q=q), seed, fristen, bezug="G", regel="Z")
    z_l = X.vier_zellen(konfig(q=q), seed, fristen, bezug="L", regel="Z")
    return z_g, z_l, X.w_je_frist(z_g, "G", "Z"), X.w_je_frist(z_l, "L", "Z")


@pytest.mark.parametrize("q", [2, C.UNENDLICH])
def test_identitaet_wl_minus_wg(q):
    fristen = X.fristen_sammel([0, 200, 400]) + X.fristen_paket([300, 1200])
    for seed in (4601, 4602, 4603, 4604):
        z_g, z_l, wg, wl = zeilen(seed, q, fristen)
        assert z_g["n"] == z_l["n"]
        # die Zellen mit Regel Z sind in beiden Bezügen derselbe Lauf
        assert z_g["F|Z"] == z_l["F|Z"] and z_g["S|Z"] == z_l["S|Z"]
        for i in range(len(fristen)):
            links = wl[i]["W"] - wg[i]["W"]
            rechts = wg[i]["V_S"] - wl[i]["V_S"]
            assert abs(links - rechts) <= 1e-9, (seed, i, links, rechts)


def test_bezug_g_und_l_unterscheiden_sich_in_den_zellen():
    z_g, z_l, _, _ = zeilen(4601, 2, X.fristen_sammel([400]))
    assert z_g["F|G"] != z_l["F|L"] or z_g["S|G"] != z_l["S|L"]


def test_gleiche_paketzahl_in_allen_vier_zellen_und_beiden_bezuegen():
    z_g, z_l, _, _ = zeilen(4605, 2, X.fristen_sammel([400]))
    assert z_g["n"] == z_l["n"] == S.paketzahl_von(konfig())


