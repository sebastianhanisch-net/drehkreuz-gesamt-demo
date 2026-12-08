"""Presets und Permalink: jeder Preset-Wert liegt im Reglerbereich, jedes Preset hat einen Hilfetext, Unsinn aus der Adresszeile wird begrenzt,
und jede Zelle, die ein Preset wählt, ist vorgerechnet (sonst zeigte das Beispiel „nicht vorgerechnet“)."""

import dkg_constants as C
import dkg_daten as DA
import dkg_presets as P


def test_jedes_preset_ist_zulaessig_und_erklaert():
    assert list(P.PRESETS) == list(P.PRESET_HELP)
    for name in P.PRESETS:
        for key, wert in P.preset_werte(name).items():
            assert P.begrenzt(key, wert) == wert, (name, key)
        assert set(P.PRESETS[name]) <= set(P.SETTING_SPECS), name
        assert P.PRESET_HELP[name], name


def test_acht_presets_in_der_reihenfolge_des_bauplans():
    assert len(P.PRESETS) == 8
    assert list(P.PRESETS)[0].startswith("Mittlere Auslastung") and list(P.PRESETS)[-1].startswith("Handbeispiel")


def test_presets_sind_verschieden():
    werte = [tuple(sorted(P.preset_werte(n).items())) for n in P.PRESETS]
    assert len(set(werte)) == len(werte)


def test_standard_ist_das_erste_preset_und_die_bezugszelle():
    s = {k: spec.default for k, spec in P.SETTING_SPECS.items()}
    assert P.preset_werte(next(iter(P.PRESETS))) == s
    assert (s["rho"], s["q"], s["regel"], s["bezug"], s["delta"], s["einst"], s["hand_n"]) == (0.80, 2, "Z", "G", C.DELTA_STANDARD, "S3", 40)


def test_regler_sind_die_der_seite():
    assert set(P.SETTING_SPECS) == {"rho", "q", "regel", "bezug", "delta", "einst", "variante", "hand_n"}
    assert P.Q_AUSWAHL == (1, 2, 4, C.UNENDLICH) and P.REGELN == ("Z", "K") and P.BEZUEGE == ("G", "L")
    assert P.HAND_N == (20, 96, 4)


def test_begrenzen():
    assert P.begrenzt("rho", 0.8) == 0.8 and P.begrenzt("rho", 0.83) is None
    assert P.begrenzt("q", 3) is None and P.begrenzt("q", C.UNENDLICH) == C.UNENDLICH
    assert P.begrenzt("regel", "B") is None and P.begrenzt("bezug", "L") == "L" and P.begrenzt("bezug", "X") is None
    assert P.begrenzt("delta", 123) is None and P.begrenzt("delta", 700) == 700
    assert P.begrenzt("einst", "S7") is None and P.begrenzt("einst", "S1") == "S1"
    assert P.begrenzt("variante", "V6") is None
    assert P.begrenzt("hand_n", 5) == 20 and P.begrenzt("hand_n", 10**9) == 96 and P.begrenzt("hand_n", 43) == 40


def test_jedes_preset_liegt_in_den_vorgerechneten_messreihen():
    """Die Zelle, die ein Preset auf der Hauptseite zeigt (E1 und E2), ist vorgerechnet; K nur bei q 2 und Bezug G."""
    for name in P.PRESETS:
        w = P.preset_werte(name)
        assert DA.r_punkt(w["q"], w["rho"], w["bezug"], w["regel"], w["delta"]) is not None, name


def test_auswahl_der_regler_ist_vollstaendig_vorgerechnet_fuer_den_standard():
    """Für Zuordnung Z und Bezug G (die Standardzellen) sind alle ρ, alle q und alle δ des Reglers vorgerechnet."""
    for q in P.Q_AUSWAHL:
        for rho in C.RHO_RASTER_BREIT:
            for delta in C.DELTAS:
                assert DA.r_punkt(q, rho, "G", "Z", delta) is not None, (q, rho, delta)


def test_hilfetext_der_presets_nennt_die_gemessene_richtung():
    """Die Zahlen hinter den Hilfetexten: Vorzeichen und Signifikanz der gewählten Zelle."""
    z = lambda name: DA.r_punkt(*[P.preset_werte(name)[k] for k in ("q", "rho", "bezug", "regel", "delta")])      # noqa: E731
    namen = list(P.PRESETS)
    assert z(namen[0])["klasse"] == 1                       # gemeinsam größer als die Summe
    assert z(namen[1])["klasse"] == -1                      # Vorzeichen gekehrt
    assert z(namen[2])["klasse"] == 1 and z(namen[2])["W"] < 2.0          # q unendlich: klein und positiv
    w_g = DA.r_punkt(2, 0.90, "G", "Z", 400)["W"]
    assert z(namen[3])["W"] > w_g + 5                       # Bezug L: deutlich größer als Bezug G
    assert z(namen[4])["W"] > 5 * DA.r_punkt(2, 0.65, "G", "Z", 400)["W"]        # K: viel größer als Z
    assert z(namen[5])["klasse"] == 0                       # Boden: nicht signifikant
