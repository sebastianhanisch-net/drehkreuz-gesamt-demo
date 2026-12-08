"""Texte der Reiter als reine Funktionen (S3): beide Seiten der Grenzen, nichts Verfehltes als „bestätigt“, jede Zahl der Texte aus den Messreihen."""

import pytest

import dkg_constants as C
import dkg_daten as DA
import dkg_evaluation as EV

AG = DA.aussagen()


def test_verlauf_gipfel_im_innern_und_am_rand():
    rhos = [0.5, 0.6, 0.7, 0.8]
    innen = EV.verdikt_verlauf(rhos, [0.0, 3.0, 6.0, 2.0], [0.1] * 4, 2)[1]
    assert "Gipfel im Innern" in innen and "kein Gipfel im Innern" not in innen
    rand = EV.verdikt_verlauf(rhos, [0.0, 1.0, 2.0, 3.0], [0.1] * 4, C.UNENDLICH)[1]
    assert "kein Gipfel im Innern" in rand and "q unendlich" in rand


def test_verlauf_vorzeichenwechsel_und_keiner():
    rhos = [0.5, 0.6, 0.7, 0.8]
    mit = EV.verdikt_verlauf(rhos, [0.0, 4.0, 2.0, -3.0], [0.1] * 4, 2)[1]
    assert "wechselt zwischen ρ 0,70 und ρ 0,80" in mit
    ohne = EV.verdikt_verlauf(rhos, [0.0, 4.0, 2.0, 1.5], [0.1] * 4, 2)[1]
    assert "in keinem Punkt des Rasters signifikant negativ" in ohne
    nur_negativ = EV.verdikt_verlauf(rhos, [-2.0, -3.0, -4.0, -5.0], [0.1] * 4, 1)[1]
    assert "ohne dass davor ein signifikant positiver Punkt liegt" in nur_negativ


def test_spielraum_negativ_positiv_und_keiner():
    taus = [150, 300, 600, 1200]
    text = EV.verdikt_spielraum("S3", taus, [-5.0, -4.0, 0.2, 9.0], [0.3] * 4, [60.0, 40.0, 20.0, 10.0], 7.2, 0.5)[1]
    assert "τ = 150, 300 Ticks ist W signifikant negativ" in text and "bei τ = 1200 Ticks signifikant positiv" in text and "Sammelfrist" in text
    nichts = EV.verdikt_spielraum("S1", taus, [0.1, 0.2, 0.1, 0.0], [0.3] * 4, [0.5] * 4, 0.5, 0.2)[1]
    assert "bei keinem Spielraum des Rasters ist W signifikant" in nichts


def test_hand_saettigung_reserve_und_nichts():
    assert "Reserve" in EV.verdikt_hand(40, 5.0, 5.0, 20.0)[1] and EV.verdikt_hand(40, 5.0, 5.0, 20.0)[0] == "warning"
    assert "Sättigung" in EV.verdikt_hand(60, 10.0, 10.0, 8.0)[1]
    assert "keine Verspätung" in EV.verdikt_hand(20, 0.0, 0.0, 0.0)[1]
    assert "addieren sich hier exakt" in EV.verdikt_hand(30, 3.0, 4.0, 7.0)[1]


def test_urteile_zaehlung_und_text():
    z = EV.urteile_zaehlung({"A1": {"urteil": "bestätigt"}, "A2": {"urteil": "widerlegt"}, "A3": {"urteil": "nicht gemessen"}})
    assert (z["bestätigt"], z["widerlegt"], z["verschoben"], z["nicht gemessen"]) == (1, 1, 0, 1)
    assert z["text"] == "1 bestätigt, 0 verschoben, 1 widerlegt, 1 nicht gemessen"


def test_nicht_bestaetigt_nennt_jede_verfehlte_erwartung_und_nichts_anderes():
    rand = DA.r_punkt(C.UNENDLICH, C.RHO_RASTER_BREIT[-1], "G", "Z", C.DELTA_STANDARD)
    liste = EV.nicht_bestaetigt(AG, rand["W"], rand["rho"])
    erfuellt = AG["A14"]["messung"]["erfuellt"]
    verfehlt = [k for k, ok in erfuellt.items() if not ok]
    assert sorted(k.split(",")[0] for k, _ in liste if k.split(",")[0] != "A2") == sorted(verfehlt)
    assert liste[0][0].startswith("A2") and "keinen Gipfel im Innern" in liste[0][1]
    assert not any("bestätigt:" in satz for _, satz in liste)


def test_jede_messung_hat_einen_text_ausser_den_zitaten():
    for nr, a in AG.items():
        text = EV.messung_text(nr, a["messung"])
        assert text, nr
        assert ("keine Messung im Bau" in text) == (nr in ("A15", "A16")), nr


def test_a2_q_unendlich_steht_als_widerlegt():
    text = EV.messung_text("A2", AG["A2"]["messung"])
    assert "q unendlich: Gipfel ρ 0,95" in text and "widerlegt" in text
    assert AG["A2"]["urteil"] == "widerlegt"


@pytest.mark.parametrize("q, bezug, regel, erwartet_vorgerechnet", [
    (2, "G", "Z", True), (1, "G", "Z", True), (4, "G", "Z", True), (C.UNENDLICH, "G", "Z", True),
    (2, "G", "K", True), (4, "G", "K", False), (1, "G", "K", False),
    (2, "L", "Z", True), (C.UNENDLICH, "L", "Z", True), (4, "L", "Z", False), (2, "L", "K", False),
])
def test_vorgerechnete_kombinationen(q, bezug, regel, erwartet_vorgerechnet):
    assert (DA.r_punkt(q, 0.80, bezug, regel, 400) is not None) == erwartet_vorgerechnet
    if not erwartet_vorgerechnet:
        assert "nicht vorgerechnet" in EV.nicht_vorgerechnet_text(q, bezug, regel)


def test_zahl_der_verfehlten_teilerwartungen_in_app_und_readme():
    verfehlt = [k for k, ok in AG["A14"]["messung"]["erfuellt"].items() if not ok]
    assert len(verfehlt) == 5
    app = (DA.DATA.parent / "app.py").read_text(encoding="utf-8")
    readme = (DA.DATA.parent / "README.md").read_text(encoding="utf-8")
    assert "fünf Teilerwartungen verfehlt" in app and "fünf weitere Teilerwartungen sind verfehlt" in readme
