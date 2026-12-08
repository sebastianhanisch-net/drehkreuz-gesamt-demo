"""Draufsicht (`dkg_draufsicht.html`, gebaut mit `dkg_szene.seite`): die Seite ist selbstgenügend (keine Bibliothek, keine Adresse), die Szene lässt sich ohne Fehler im Datenblock
einbetten, das Skript wird mit Node gegen eine unabhängige Zählung aus den Rohfeldern der Szene und gegen ein nachgebautes document/window geprüft (überspringt sich ohne Node),
und die App bettet die Draufsicht mit den Läufen zu den Reglern der Seitenleiste und der Auswahl der Draufsicht ein."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import streamlit
from streamlit.testing.v1 import AppTest

import dkg_constants as C
import dkg_presets as PR
import dkg_szene as Z

NODE = shutil.which("node")
DEMO = Path(__file__).resolve().parent.parent
VORLAGE = (DEMO / "dkg_draufsicht.html").read_text(encoding="utf-8")
PRUEFER = Path(__file__).with_name("draufsicht_pruefen.js")
NACHRICHT = "streamlit:iframe:setSize"
APP_PFAD = str(DEMO / "app.py")
TIMEOUT = 300
SEED = C.BAU_SEEDS[0]
FRIST = ("s", C.DELTA_STANDARD)


def _felder(zellen=(("G", True), ("Z", True)), rho=0.80, q=2, phi=0.5, w=0.2, frist=FRIST, wahl="ende", dauer=300, seed=SEED):
    """Szenen der Zellen (je Ring eine) und der Ausschnitt, wie ihn die App baut (gemeinsame Ankünfte, Ziele, Räumzeiten)."""
    return Z.szenen_live(rho, q, list(zellen), phi, w, seed, frist, wahl, dauer, PR.AUSSCHNITT_VORLAUF)["szenen"]


def _block(seite, id_):
    return re.search(r'<script id="%s"[^>]*>(.*?)</script>' % id_, seite, flags=re.S).group(1)


def _node(seite_text, tmp_path):
    datei = tmp_path / "seite.html"
    datei.write_text(seite_text, encoding="utf-8")
    return subprocess.run([NODE, str(PRUEFER), str(datei)], capture_output=True, text=True, encoding="utf-8", timeout=TIMEOUT)


# ---------------------------------------------------------------- Seite
def test_seite_ist_selbstgenuegend_ohne_bibliothek_und_ohne_adresse():
    seite = Z.seite([("Test", _felder(dauer=60)[0])], False)
    for text in (VORLAGE, seite):
        assert not re.search(r"https?:|//[a-z]|src\s*=|href\s*=|<link|<img|<iframe|<object|<embed|@import|url\(|import\(|fetch\(|XMLHttpRequest|WebSocket|sendBeacon|eval\(", text, flags=re.I)
        assert text.count("<script") == 3 and text.count("</script>") == 3 and text.count("<style>") == 1
    assert "__DATEN__" not in seite and VORLAGE.count("__DATEN__") == 1


def test_szene_ist_ohne_fehler_im_datenblock_einbettbar():
    """Ein Titel mit `</script>` oder `<!--` beendet den Block nicht: `<` steht als JSON-Escape; der Block liest sich verlustfrei zurück."""
    sz = _felder(dauer=60)[0]
    boeser = '</script><script>alert(1)</script><!-- & "x"  '
    seite = Z.seite([(boeser, sz)], True)
    assert seite.count("</script>") == 3 and "<!--" not in _block(seite, "daten") and "<" not in _block(seite, "daten")
    daten = json.loads(_block(seite, "daten"))
    assert daten["dunkel"] is True and daten["felder"][0]["titel"] == boeser and daten["felder"][0]["szene"] == sz
    zwei = json.loads(_block(Z.seite([("A", sz), ("B", sz)], False), "daten"))
    assert [f["titel"] for f in zwei["felder"]] == ["A", "B"] and zwei["dunkel"] is False


def test_seite_meldet_ihre_hoehe_mit_der_nachricht_die_streamlit_versteht():
    assert NACHRICHT in VORLAGE
    dateien = list((Path(streamlit.__file__).parent / "static" / "static" / "js").glob("IFrame*.js"))
    assert dateien and any(NACHRICHT in d.read_text(encoding="utf-8") for d in dateien)


def test_hell_und_dunkel_reduzierte_bewegung_und_tastatur_stehen_in_der_seite():
    assert "html.dunkel" in VORLAGE and "classList.add(\"dunkel\")" in VORLAGE and "prefers-reduced-motion: reduce" in VORLAGE
    for taste in ("ArrowLeft", "ArrowRight", "Home", "End", "Space", "keydown"):
        assert taste in VORLAGE, taste
    for knopf in ("b-anfang", "b-zurueck", "b-spiel", "b-vor", "tempo", "regler", "hervor"):
        assert 'id="%s"' % knopf in VORLAGE, knopf
    assert 'aria-live="off"' in VORLAGE and "sr-only" in VORLAGE and "tabindex" in VORLAGE
    assert not re.search(r"(tr[ä]gt|tra[g]en|Saat[w]ert|Schw[a]nz|digitale[rn]? Zwilling)", VORLAGE, flags=re.I)
    assert not re.search(r"(?<!Zufalls-)Seeds?\b", VORLAGE)


def test_hervorhebung_kennt_nichts_und_nur_verspaetete_pakete():
    auswahl = re.search(r'<select id="hervor">(.*?)</select>', VORLAGE, flags=re.S).group(1)
    assert 'value="-1">nichts<' in auswahl and 'value="-2">nur verspätete Pakete<' in auswahl
    assert "HERVOR_SPAET = -2" in VORLAGE and "function gedimmt(hervor, ziel, spaet)" in VORLAGE


def test_palette_hat_je_rutsche_eine_eigene_farbe_und_die_nummer_steht_im_paket():
    farben = re.search(r"var FARBEN = \[(.*?)\];", VORLAGE, flags=re.S).group(1)
    liste = re.findall(r'"(#[0-9A-Fa-f]{6})"', farben)
    assert len(liste) == len(set(liste)) >= C.N_RUTSCHEN
    assert "String(ziel + 1)" in VORLAGE                                                        # Farbe plus Nummer (Farbblinde)
    assert '"R" + (c + 1)' in VORLAGE                                                           # Beschriftung der Rutsche
    # nicht nur Farbe: volle Rutsche mit Schraffur und dickem Rand, Verpasser mit Rand und Kreuz, verspätetes Paket mit gestricheltem Rand und „!“
    assert "schraffur(ctx, 0, -g.breite / 2, g.laenge, g.breite, pal.voll" in VORLAGE and "pal.verpasser" in VORLAGE
    assert "setLineDash([3, 2])" in VORLAGE and '"!"' in VORLAGE


def test_legende_und_hinweis_nennen_einzellauf_frist_und_zeitleiste():
    for stueck in ("Zeitleiste", "Spitzenfenster", "verspätet", "Frist"):
        assert stueck in VORLAGE, stueck
    assert "einzelnen Lauf" in VORLAGE or "einzelner Lauf" in VORLAGE


# ---------------------------------------------------------------- Skript mit Node
SZENEN = [
    ("zwei_ringe_ende_der_spitze", dict(), False),
    ("beginn_der_spitze", dict(wahl="beginn", zellen=(("G", False), ("G", True))), False),
    ("sammelfrist_ausschnitt_am_laufende", dict(wahl="frist"), True),
    ("paketbezogene_frist", dict(frist=("t", 600), wahl="spaet"), False),
    ("ohne_spitze_ein_ring", dict(zellen=(("Z", False),)), False),
    ("q1_hohe_last", dict(q=1, rho=1.05, zellen=(("K", True), ("Z", True))), True),
    ("q_unendlich", dict(q=C.UNENDLICH, rho=0.90), False),
    ("profil_s4", dict(phi=0.3, w=0.3, rho=0.70, wahl="beginn"), False),
    ("profil_s6", dict(phi=0.6, w=0.1, rho=0.70, wahl="ende", seed=C.BAU_SEEDS[3]), False),
]


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("name,kw,dunkel", SZENEN, ids=[n for n, _, _ in SZENEN])
def test_skript_der_draufsicht(tmp_path, name, kw, dunkel):
    felder = _felder(**kw)
    seite = Z.seite([("%s %d" % (name, i), sz) for i, sz in enumerate(felder)], dunkel)
    lauf = _node(seite, tmp_path)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Fehler: 0" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_skript_nimmt_die_vorgegebene_hervorhebung_aus_dem_kopf(tmp_path):
    felder = _felder(dauer=100)
    felder[0]["kopf"]["hervor"] = 3
    lauf = _node(Z.seite([("Hervor", felder[0])], False), tmp_path)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Vorgabe kopf.hervor" not in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_des_skripts_findet_einen_verfaelschten_fuellstand(tmp_path):
    """Negativkontrolle: stimmt der Füllstand der Szene nicht mit ihren Paketen überein, schlägt die JS-Prüfung an (sie prüft also wirklich)."""
    sz = _felder(dauer=100)[0]
    sz["fuell"][0][50] += 1
    lauf = _node(Z.seite([("kaputt", sz)], False), tmp_path)
    assert lauf.returncode != 0 and "Füllstand" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_des_skripts_findet_eine_umgekehrte_verspaetungsmarke(tmp_path):
    """Negativkontrolle: kippt die Marke „verspätet“ eines Pakets, stimmen die Zähler der Seite nicht mehr mit den Angaben der Szene (`summe`, `ende`) überein."""
    sz = _felder(wahl="frist")[0]
    ziel = next(p for p in sz["pakete"] if p["spaet"])
    ziel["spaet"] = 0
    lauf = _node(Z.seite([("kaputt", sz)], False), tmp_path)
    assert lauf.returncode != 0 and "Stand am Ende" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_des_skripts_findet_ein_falsches_spitzenfenster(tmp_path):
    sz = _felder(dauer=100)[0]
    sz["zeit"]["spitze"] = [sz["zeit"]["spitze"][0] + 1, sz["zeit"]["spitze"][1]]
    lauf = _node(Z.seite([("kaputt", sz)], False), tmp_path)
    assert lauf.returncode != 0


# ---------------------------------------------------------------- Einbindung in die App
def _iframe_daten(at):
    rahmen = [e for e in at.main if e.type == "iframe"]
    assert len(rahmen) == 1
    return json.loads(_block(rahmen[0].proto.srcdoc, "daten"))


def _app_lauf(aenderungen=None):
    at = AppTest.from_file(APP_PFAD, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    for typ, key, wert in aenderungen or []:                    # jede Änderung mit eigenem Lauf: Auswahlen können erst dadurch erscheinen (τ nach „paketbezogen“)
        getattr(at, typ)(key=key).set_value(wert)
        at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_bettet_die_draufsicht_mit_dem_lauf_der_reglerstellung_ein():
    at = _app_lauf()
    daten = _iframe_daten(at)
    s = at.session_state
    profil = list(PR.spitzenprofile())[0]
    soll = Z.szenen_live(s["rho"], s["q"], [(s["bezug"], True), (s["regel"], True)], profil[0], profil[1], s["dv_seed"], ("s", s["delta"]), s["dv_ausschnitt"],
                         PR.AUSSCHNITT_DAUER, PR.AUSSCHNITT_VORLAUF)
    assert [f["szene"] for f in daten["felder"]] == soll["szenen"] and len(daten["felder"]) == 2
    assert daten["dunkel"] is False
    texte = " ".join(c.value for c in at.caption)
    assert "Die Draufsicht zeigt einen einzelnen Lauf (ein Zufalls-Seed), keine Mittelwerte; sie rechnet nichts, sie spielt das Protokoll ab; Zähler gelten nur für diesen Ausschnitt." in texte
    assert "W und die Verdikte stammen aus den vorgerechneten %d Zufalls-Seeds." % len(C.BAU_SEEDS) in texte
    assert any("Draufsicht" in m.value for m in at.markdown)


def test_app_zeigt_nach_einem_reglerwechsel_den_neuen_lauf():
    at = _app_lauf([("select_slider", "q", 1), ("select_slider", "rho", 0.90)])
    felder = _iframe_daten(at)["felder"]
    assert [f["szene"]["kopf"]["q"] for f in felder] == [1, 1] and [f["szene"]["kopf"]["rho"] for f in felder] == [0.90, 0.90]


def test_app_ein_ring_bei_der_einzelauswahl_und_paketbezogene_frist():
    at = _app_lauf([("selectbox", "dv_vergleich", "einzeln"), ("radio", "dv_frist", PR.FRISTEN[1]), ("select_slider", "dv_tau", 1200)])
    felder = _iframe_daten(at)["felder"]
    assert len(felder) == 1
    assert felder[0]["szene"]["zeit"]["frist"] == {"art": "t", "wert": 1200, "tick": None}


def test_app_zeigt_bei_ausweichendem_ausschnitt_einen_hinweis():
    """Bei paketbezogener Frist hat die Sammelfrist keinen Zeitpunkt: der Ausschnitt weicht aus und die App sagt es."""
    at = _app_lauf([("selectbox", "dv_ausschnitt", "frist"), ("radio", "dv_frist", PR.FRISTEN[1])])
    assert any("der Ausschnitt liegt deshalb am Ende der Spitze" in i.value for i in at.info)
