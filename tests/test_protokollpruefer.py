"""Protokollprüfer (K4): auf unverfälschten Läufen keine Funde, jede von sechs absichtlich verfälschten Ergebnissen wird gefunden.

Der Prüfer (`dkg_pruefer`) benutzt nur die Zeitstempel und die Eingaben, nicht den Code des Simulators. Die Manipulationen sind je ein Fehler, den ein Simulator machen könnte:
falsche Verladezeit, falsche Verpasserzahl, falsche Entnahme-Zeit, doppelt belegtes Tray, Rutsche über q belegt, falsche Eingabestelle."""

import copy

import pytest

import dkg_algorithm as A
import dkg_constants as C
import dkg_pruefer as PR
import dkg_scenario as S
from hilfe import konfigurationen


def lauf(konfig, seed, bis_leer=True):
    par = S.parameter(konfig)
    E = S.eingaben(konfig, seed)
    ende = konfig.p + 300
    res = A.lauf(E, par, ende, bis_leer=True, kappe=konfig.p + C.KAPPE_NACH_P) if bis_leer else A.lauf(E, par, ende)
    return E, par, res


def beispiel(q=2, rho=0.80, seed=4501, regel="Z", p=1500):
    konfig = S.Konfig(rho=rho, p=p, q=q, k=3, g=2, regel=regel, phi=0.5, w=0.2)
    return konfig, seed


def test_keine_funde_auf_unverfaelschten_laeufen():
    for konfig, seed in konfigurationen(60, 20261221):
        E, par, res = lauf(konfig, seed, bis_leer=False)
        assert PR.pruefe(E, par, res) == [], (konfig, seed)
    for konfig, seed in konfigurationen(30, 20261222):
        E, par, res = lauf(konfig, seed, bis_leer=True)
        assert res["leer"] and PR.pruefe(E, par, res) == [], (konfig, seed)


def finde(E, par, res, aendere):
    kaputt = copy.deepcopy(res)
    aendere(kaputt, E, par)
    return PR.pruefe(E, par, kaputt)


def erstes(res, bedingung):
    return next(i for i in range(len(res["ind"])) if bedingung(i))


def test_sechs_manipulationen_werden_alle_gefunden():
    konfig, seed = beispiel()
    E, par, res = lauf(konfig, seed)
    assert PR.pruefe(E, par, res) == [] and sum(res["miss"]) > 0
    n = len(res["ind"])
    mitte = n // 2

    def m1(r, E, par):                                              # falsche Verladezeit
        r["loaded"][mitte] += 1

    def m2(r, E, par):                                              # falsche Verpasserzahl
        i = erstes(r, lambda i: r["miss"][i] > 0)
        r["miss"][i] -= 1

    def m3(r, E, par):                                              # falsche Entnahme-Zeit
        r["disc"][mitte] += par["L"]

    def m4(r, E, par):                                              # doppelte Tray-Belegung: zweites Paket auf demselben Tray zur selben Zeit eingegeben
        i = erstes(r, lambda i: r["disc"][i] > 0 and i + 1 < n and r["ind"][i + 1] > 0)
        r["ind"][i + 1] = r["ind"][i]
        r["stat"][i + 1] = r["stat"][i]

    def m5(r, E, par):                                              # Rutsche über q belegt: Entnahmen zweier Pakete der Rutsche so, dass q + 1 gleichzeitig darin sind
        c = E["chute"][mitte]
        pk = [i for i in range(n) if E["chute"][i] == c and r["loaded"][i] > 0]
        r["loaded"][pk[0]] = r["loaded"][pk[min(par["q"] + 2, len(pk) - 1)]]      # Verladung des ersten erst, wenn schon mehr als q hinzugekommen sind

    def m6(r, E, par):                                              # falsche Eingabestelle
        i = erstes(r, lambda i: r["ind"][i] >= 0)
        r["stat"][i] = (r["stat"][i] + 1) % par["k"]

    for name, m in (("Verladezeit", m1), ("Verpasserzahl", m2), ("Entnahme", m3), ("Tray", m4), ("Rutschenbelegung", m5), ("Stelle", m6)):
        assert finde(E, par, res, m), "Manipulation %s nicht gefunden" % name


@pytest.mark.parametrize("q", [1, 2, 4])
def test_manipulationen_in_mehreren_laeufen(q):
    """Verladezeit und Verpasserzahl in je zehn Läufen verfälscht: jede Verfälschung wird gefunden."""
    for j in range(10):
        konfig, seed = beispiel(q=q, rho=0.85, seed=4510 + j, regel=("G", "K", "Z", "P", "L")[j % 5], p=900)
        E, par, res = lauf(konfig, seed)
        assert PR.pruefe(E, par, res) == []
        idx = [i for i in range(len(res["loaded"])) if res["loaded"][i] > 0]
        for i in (idx[3], idx[len(idx) // 2], idx[-2]):
            kaputt = copy.deepcopy(res)
            kaputt["loaded"][i] += 1
            assert PR.pruefe(E, par, kaputt), (q, j, i)


def test_little_identitaet_wird_geprueft():
    konfig, seed = beispiel(p=600)
    E, par, res = lauf(konfig, seed)
    assert res["leer"]
    kaputt = copy.deepcopy(res)
    kaputt["summe_n"] += 1
    assert any("Little" in f for f in PR.pruefe(E, par, kaputt))


def test_bilanz_wird_geprueft():
    konfig, seed = beispiel(p=600)
    E, par, res = lauf(konfig, seed, bis_leer=False)
    kaputt = copy.deepcopy(res)
    kaputt["queue"] += 1
    assert PR.pruefe(E, par, kaputt)
