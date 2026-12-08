"""Vorprobe der Wechselwirkung (K9, Zufalls-Seeds 4001 bis 4020): nur zum Prüfen des Kerns, keine README-Zahl.

Bezug G, Zuordnung Z, δ 400, Spitze φ 0,5 / w 0,2, s 0,5, k 4, g 4. Erwartung aus der Vormessung (Quelle in BAU_HYPOTHESEN.md): bei ρ 0,80 und q 2 ist W positiv (Band +3 bis +15 Pp);
bei ρ 0,50 nicht signifikant; bei q unendlich kleiner als bei q 2 (Band +0,2 bis +5 Pp); bei ρ 1,05 nicht größer als bei ρ 0,80."""

import dkg_constants as C
import dkg_experiment as X
import dkg_scenario as S

SEEDS = range(4001, 4021)


def w(rho, q):
    konfig = S.Konfig(rho=rho, p=C.P_FENSTER, q=q, k=4, g=4, regel="Z", phi=0.5, w=0.2, s=0.5)
    return X.w_ueber_seeds(konfig, SEEDS, X.fristen_sammel([400]))[0]


def test_vorprobe_k9():
    a = w(0.80, 2)
    assert a["sig"] and 3 <= a["W"] <= 15, a["W"]
    b = w(0.50, 2)
    assert not b["sig"]
    c = w(0.80, C.UNENDLICH)
    assert 0.2 <= c["W"] <= 5 and c["W"] < a["W"], c["W"]
    d = w(1.05, 2)
    assert d["W"] <= a["W"]
