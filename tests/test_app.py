"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# ---- Ergänzungen dieser Demo (Bauabschnitt S3): Zahlen der Seite gegen die Messreihen, jedes Preset, jede Auswahl ---------------------------------------------------------------


def _texte(at) -> str:
    teile = [e.value for art in ("markdown", "info", "warning", "success", "caption", "error") for e in getattr(at, art)]
    return "\n".join(str(t) for t in teile)


def test_w_der_hauptseite_ist_der_wert_der_messreihe():
    import dkg_daten as DA

    at = _fresh_app()
    p = DA.r_punkt(2, 0.80, "G", "Z", 400)
    metrik = {m.label: m.value for m in at.metric}
    assert metrik["W (Pp aller Pakete, Bezug G)"] == ("+%.2f" % p["W"]).replace(".", ",")


def test_handbeispiel_bei_n_40_gibt_plus_10_pp():
    at = _fresh_app()
    assert "W = +10,00 Pp" in _texte(at)


def test_handbeispiel_bei_n_60_ist_in_saettigung():
    at = _fresh_app()
    at.slider[0].set_value(60).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    text = _texte(at)
    assert "Bei 60 Paketen" in text and "Sättigung" in text


def test_jede_auswahl_in_jeder_stellung_gibt_keine_ausnahme():
    """Auswahlregler (select_slider, selectbox, radio): jede Stellung einzeln, alles andere auf Standard."""
    import dkg_presets as P

    for key, spec in P.SETTING_SPECS.items():
        if spec.optionen is None:
            continue
        for option in spec.optionen:
            at = _fresh_app()
            regler = next(w for art in ("select_slider", "selectbox", "radio") for w in getattr(at, art) if w.key == key)
            regler.set_value(option).run(timeout=TIMEOUT)
            assert not at.exception, (key, option, [str(e) for e in at.exception])


def test_nicht_vorgerechnete_zelle_sagt_es_und_zeigt_keinen_fehler():
    """K ist nur bei q 2 vorgerechnet: bei q 4 mit K steht „nicht vorgerechnet“ statt einer Zahl."""
    at = _fresh_app()
    at.select_slider(key="q").set_value(4).run(timeout=TIMEOUT)
    at.radio(key="regel").set_value("K").run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert "nicht vorgerechnet" in _texte(at)


def test_permalink_wird_begrenzt_und_uebernommen():
    at = AppTest.from_file(APP_PATH)
    at.query_params["rho"] = "1.05"
    at.query_params["q"] = "inf"
    at.query_params["n"] = "9999"
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["rho"] == 1.05 and at.session_state["q"] >= 10**6 and at.session_state["hand_n"] == 96


def test_unsinn_in_der_adresszeile_wird_ignoriert():
    at = AppTest.from_file(APP_PATH)
    at.query_params["rho"] = "abc"
    at.query_params["q"] = "7"
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["rho"] == 0.80 and at.session_state["q"] == 2
