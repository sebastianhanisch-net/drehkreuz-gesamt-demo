"""Verdikte und Zählungen als reine Funktionen (K8): beide Seiten jeder Schwelle, Vorzeichen, nicht bewertbar, Formatierung."""

import math
from fractions import Fraction as Fr

import dkg_evaluation as EV


def test_signifikanz_schwelle_ein_pp_und_zwei_se():
    assert EV.signifikant(1.0, 0.5) and not EV.signifikant(0.99, 0.1)          # 1,0 Pp ja, 0,99 Pp nein (SE klein)
    assert EV.signifikant(-1.0, 0.5) and not EV.signifikant(-0.99, 0.1)
    assert EV.signifikant(4.0, 2.0) and not EV.signifikant(3.98, 2.0)         # genau 2 SE ja, 1,99 SE nein
    assert not EV.signifikant(5.0, float("nan")) and not EV.signifikant(float("nan"), 1.0)
    assert not EV.signifikant(0.0, 0.0)


def test_klasse_w():
    assert EV.klasse_w(3.0, 1.0) == 1 and EV.klasse_w(-3.0, 1.0) == -1 and EV.klasse_w(1.5, 1.0) == 0 and EV.klasse_w(0.5, 0.1) == 0


def test_verdikt_vier_faelle():
    art, text = EV.verdikt_w(8.0, 1.0, 20, "G", "ρ 0,80")
    assert art == "warning" and "größer" in text and "ρ 0,80" in text and "+8,0" in text and "20 Zufalls-Seeds" in text
    art, text = EV.verdikt_w(-4.0, 1.0, 20)
    assert art == "info" and "kleiner" in text and "−4,0" in text
    art, text = EV.verdikt_w(0.4, 0.3, 20)
    assert art == "info" and "im Rauschen" in text
    art, text = EV.verdikt_w(3.0, float("nan"), 1)
    assert art == "warning" and "mindestens zwei Zufalls-Seeds" in text and "1 Zufalls-Seed," in text


def test_verdikt_boden_hinweis_nur_bei_kleinen_einzelverlusten():
    _, text = EV.verdikt_w(0.0, 0.0, 20, einzelverluste=(0.2, 0.3))
    assert "keine Wechselwirkung" in text
    _, text = EV.verdikt_w(0.0, 0.0, 20, einzelverluste=(5.0, 0.3))
    assert "keine Wechselwirkung" not in text
    _, text = EV.verdikt_w(5.0, 0.5, 20, einzelverluste=(0.2, 0.3))
    assert "keine Wechselwirkung" not in text                                    # signifikantes W bekommt den Hinweis nicht


def test_zaehlung():
    z = EV.zaehlung([(5, 1), (-3, 1), (0.2, 0.1), (3, float("nan")), (1.5, 1.0), (2, 1.0)], "Zellen")
    assert (z["pos"], z["neg"], z["ns"], z["nb"], z["m"]) == (2, 1, 2, 1, 6)
    assert z["text"] == "2 von 6 Zellen signifikant positiv, 1 signifikant negativ, 2 nicht signifikant, 1 nicht bewertbar"
    assert EV.zaehlung([])["m"] == 0 and "nicht bewertbar" not in EV.zaehlung([(1, 1)])["text"]


def test_ueberdeckung_grenzfaelle():
    # lambda = -W / min(L_E, L_Z)
    assert EV.ueberdeckung(0, 10, 12)["lam"] == 0 and EV.ueberdeckung(0, 10, 12)["klasse"] == "Summe-nah"
    assert EV.ueberdeckung(-10, 10, 12)["klasse"] == "Minimum-nah"                      # lambda = 1
    assert EV.ueberdeckung(-5, 10, 12)["klasse"] == "offen"                              # lambda genau 0,5, ohne SE
    assert EV.ueberdeckung(Fr(-5), 10, Fr(12))["klasse"] == "offen"                      # mit Brüchen exakt
    assert EV.ueberdeckung(Fr(-501, 100), 10, 12)["klasse"] == "Minimum-nah"             # 0,501 > 0,5
    assert EV.ueberdeckung(Fr(-499, 100), 10, 12)["klasse"] == "Summe-nah"               # 0,499 < 0,5
    # lambda - 2 SE > 0,5 verlangt Abstand zur Schwelle
    assert EV.ueberdeckung(-8, 10, 12, se=Fr(1, 10))["klasse"] == "Minimum-nah"         # 0,8 - 0,2 = 0,6
    assert EV.ueberdeckung(-8, 10, 12, se=Fr(15, 100))["klasse"] == "offen"             # 0,8 - 0,3 = 0,5 nicht größer
    assert EV.ueberdeckung(-2, 10, 12, se=Fr(1, 10))["klasse"] == "Summe-nah"           # 0,2 + 0,2 = 0,4 < 0,5
    assert EV.ueberdeckung(-3, 10, 12, se=Fr(1, 10))["klasse"] == "offen"               # 0,3 + 0,2 = 0,5 nicht kleiner


def test_ueberdeckung_boden():
    e = EV.ueberdeckung(-1, 1.99, 30)
    assert e["klasse"] == "Boden" and e["lam"] is None and not e["struktur"]
    assert EV.ueberdeckung(-1, 2.0, 30)["struktur"]                                      # genau 2 % ist noch Strukturzelle
    assert EV.ueberdeckung(-1, 30, 1.0)["klasse"] == "Boden"                              # min über beide Einzelverluste


def test_ueberdeckung_zaehlung():
    erg = [EV.ueberdeckung(-10, 10, 12), EV.ueberdeckung(0, 10, 12), EV.ueberdeckung(-5, 10, 12), EV.ueberdeckung(-1, 1, 5)]
    z = EV.ueberdeckung_zaehlung(erg)
    assert z["struktur"] == 3 and z["m"] == 4 and z["klassen"] == {"Minimum-nah": 1, "Summe-nah": 1, "offen": 1} and z["median"] == 0.5
    assert "3 Strukturzellen von 4 Zellen" in z["text"]
    assert math.isnan(EV.ueberdeckung_zaehlung([EV.ueberdeckung(-1, 1, 5)])["median"])


def test_zahl_format():
    assert EV.zahl(1.25, 1) == "1,2" and EV.zahl(1234.5, 0) == "1234"
    assert EV.zahl(-3.04, 1) == "−3,0" and EV.zahl(3.0, 1, True) == "+3,0" and EV.zahl(-0.04, 1, True) == "−0,0"


def test_mittel_se():
    m, se = EV.mittel_se([1, 2, 3, 4])
    assert m == 2.5 and abs(se - math.sqrt(5 / 3 / 4)) < 1e-15
    assert math.isnan(EV.mittel_se([1])[1]) and math.isnan(EV.mittel_se([])[0])
    assert EV.mittel_se([0.1] * 3 + [0.2, 0.3]) == EV.mittel_se([0.3, 0.2, 0.1, 0.1, 0.1])        # reihenfolgeunabhängig (fsum)


def test_spearman_und_gipfel():
    assert EV.spearman([1, 2, 3], [2, 4, 8]) == 1 and EV.spearman([1, 2, 3], [3, 2, 1]) == -1
    assert math.isnan(EV.spearman([1, 1, 1], [1, 2, 3]))
    assert EV.gipfel([1, 2, 3], [5, 7, 7]) == (2, 7)                                             # Gleichstand: kleinste Stelle


def test_kennzahlen_eines_laufs():
    res = {"loaded": [10, 50, -1, 30], "arr": [0, 0, 5, 20], "fenster": 12}
    assert EV.spaet_sammel(res, 30) == 2 and EV.spaet_sammel(res, 50) == 1
    assert EV.spaet_paket(res, 20) == 2 and EV.spaet_paket(res, 10) == 2 and EV.spaet_paket(res, 9) == 4
    assert EV.anteil_pp(1, 8) == 12.5 and EV.anteil_pp(0, 0) == 0.0
    assert EV.durchsatz(res, 100, 220) == 0.1 and abs(EV.verlust_prozent(0.5, 0.4) - 20.0) < 1e-12
