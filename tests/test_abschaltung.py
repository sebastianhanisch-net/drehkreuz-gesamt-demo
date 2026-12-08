"""Abschaltprüfung je Baustein („Baustein aus = Vorgänger bitgleich“), je Prüfart getrennt gezählt, mit Negativkontrollen und Abdeckung der 40 Schalterstellungen.

Die Zahlen unten sind die der README (Abschnitt Abschaltprüfung): 40 Schalterstellungen (Spitze an/aus x Regel G, K, Z, P x q in 1, 2, 3, 4, unendlich), je 6 zufällige
Konfigurationen (P = 1 200, Zufalls-Seed der Konfigurationen 20261215), also 240 Konfigurationen. Streng gegen einen echten Vorgänger gemessen ist nur q (Lindley-Rekursion);
Spitze aus und Zuordnung sind Selbstvergleiche im selben Code (ein Vergleich gegen die Kerne von P2 und P3 gibt es erst, wenn die Stücke gebaut sind)."""

from dataclasses import replace

import pytest

import dkg_abschaltung as AB
import dkg_algorithm as A
import dkg_constants as C
import dkg_scenario as S
import dkg_vorgaenger as V0


@pytest.fixture(scope="module")
def ergebnis():
    return AB.abschaltpruefung(6)


def test_vierzig_schalterstellungen():
    zellen = AB.zellen()
    assert len(zellen) == len(set(zellen)) == 40
    assert {z[0] for z in zellen} == {False, True} and {z[1] for z in zellen} == {"G", "K", "Z", "P"} and {z[2] for z in zellen} == {1, 2, 3, 4, "inf"}


def test_abdeckung_je_pruefart(ergebnis):
    assert ergebnis["gesamt_konfigurationen"] == 240
    assert ergebnis["konfigurationen"] == {"T": 240, "Pr": 240, "V": 48, "S": 240, "Z": 240}
    assert ergebnis["zellen"] == {"T": 40, "Pr": 40, "V": 8, "S": 40, "Z": 40}          # V nur dort, wo es einen Vorgänger gibt: q unendlich in 8 Zellen


def test_keine_abweichung_in_keiner_pruefart(ergebnis):
    assert ergebnis["abweichungen"] == {"T": 0, "Pr": 0, "V": 0, "S": 0, "Z": 0}, ergebnis["details"][:5]


def test_negativkontrollen_schlagen_aus(ergebnis):
    """Jede Prüfart ist nur etwas wert, wenn der Schalter etwas ändert: q endlich gegen den q-blinden Vorgänger, Spitze an gegen aus, andere Zuordnung (je mindestens 90 %)."""
    q, spitze, zuord = ergebnis["negativ"]["q"], ergebnis["negativ"]["spitze"], ergebnis["negativ"]["zuordnung"]
    assert q[1] == 192 and spitze[1] == 120 and zuord[1] == 240
    assert q[0] / q[1] >= 0.9 and spitze[0] / spitze[1] >= 0.9 and zuord[0] / zuord[1] >= 0.9
    assert (q[0], spitze[0], zuord[0]) == (189, 114, 240)         # Zahlen der README
    assert q[2] == 2                                              # Konfigurationen ohne einen einzigen Verpasser: dort kann q nichts ändern


def _konfig(**kw):
    return S.Konfig(rho=None, n=300, p=1200, q=C.UNENDLICH, k=4, g=4, r=24, art="geo", s=0.5, regel="G", **kw)


def test_q_unendlich_gleich_vorgaenger_und_q_endlich_nicht():
    konfig = _konfig(phi=0.5, w=0.2)
    E = S.eingaben(konfig, 4101)
    par = S.parameter(konfig)
    unendlich = A.lauf(E, par, 10 ** 6, bis_leer=True)
    assert unendlich["loaded"] == V0.v0_lauf(E, par)
    eng = A.lauf(E, dict(par, q=1), 10 ** 6, bis_leer=True)
    assert eng["loaded"] != V0.v0_lauf(E, par) and sum(eng["miss"]) > 0


def test_spitze_aus_gleich_ohne_profil_bei_jeder_breite_und_an_ist_anders():
    ref = S.eingaben(_konfig(phi=0.0, w=0.2), 4102)
    for w in (0.05, 0.1, 0.5, 1.0):
        assert S.eingaben(_konfig(phi=0.0, w=w), 4102)["arr"] == ref["arr"]
    mit = S.eingaben(_konfig(phi=0.5, w=0.2), 4102)
    assert mit["arr"] != ref["arr"] and mit["zd"] == ref["zd"] and mit["svc"] == ref["svc"]


def test_zuordnung_aus_ist_regel_g_und_aendert_nur_die_rutsche():
    G = S.eingaben(_konfig(), 4103)
    assert S.eingaben(replace(_konfig(), regel="G"), 4103)["assign"] == G["assign"]
    Z = S.eingaben(replace(_konfig(), regel="Z"), 4103)
    assert Z["assign"] != G["assign"] and Z["arr"] == G["arr"] and Z["zd"] == G["zd"]


def test_zweite_umsetzung_auf_dem_kern_takt_sieht_eine_verfaelschung():
    """Negativkontrolle der Prüfart T: ein um einen Tick verschobener Zeitstempel wird als Abweichung erkannt."""
    import dkg_ring_takt as RT
    konfig = replace(_konfig(phi=0.5, w=0.2), q=2)
    E, par = S.eingaben(konfig, 4104), S.parameter(konfig)
    res = A.lauf(E, par, konfig.p + 300)
    zweit = RT.lauf_takt(E, par, konfig.p + 300)
    assert AB._felder_gleich(res, zweit)
    i = next(i for i, v in enumerate(zweit["loaded"]) if v >= 0)
    zweit["loaded"][i] += 1
    assert not AB._felder_gleich(res, zweit)
