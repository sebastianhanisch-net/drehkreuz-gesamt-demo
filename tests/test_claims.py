"""Aussagenprüfung der Texte (Playbook §7 und §11a): verbotene Wörter und Behauptungen in Demo-Texten, README, Kern-Beschreibung und Quelltext-Kommentaren."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATEIEN = sorted([*ROOT.glob("*.py"), *ROOT.glob("*.md"), *ROOT.glob("tools/*.py")])
DATEIEN = [p for p in DATEIEN if p.name != "dkg_takt.py" and p.name != "BAU_HYPOTHESEN.md"]       # Kopie der Reihe bzw. festgeschriebene Hypothesen

VERBOTEN = {
    r"\bträgt\b|\btragen\b|\btragend\w*|\btrage[ns]?\b": "trägt/tragen (Nutzer 2026-11-09): reicht, gilt, zeigt",
    r"Saatwert": "„Zufalls-Seed“, nie „Saatwert“",
    r"\bSchwanz\b|\bSchwänze\b": "„Tail“ statt „Schwanz“",
    r"(?<!kein )(?<!keinen )(?<!kein „)digitale[rnm]? Zwilling": "„digitaler Zwilling“ nur verneint („kein digitaler Zwilling“)",
    r"läuft lokal|lokal läuft": "keine Aussage über die Umgebung („läuft lokal“)",
    r"\berstmals\b|\bneuartig\w*|\bals Erste[rn]?\b|\bwelt\w*weit erste": "keine Neuheitsaussage",
}


@pytest.mark.parametrize("pfad", DATEIEN, ids=lambda p: p.name)
def test_keine_verbotenen_woerter(pfad):
    text = pfad.read_text(encoding="utf-8")
    funde = [(muster, m.group(0)) for muster in VERBOTEN for m in re.finditer(muster, text)]
    assert not funde, "%s: %s" % (pfad.name, [(VERBOTEN[m], w) for m, w in funde])


def test_tests_enthalten_die_verbotenen_woerter_nicht_ausser_der_liste():
    for pfad in sorted((ROOT / "tests").glob("*.py")):
        if pfad.name == "test_claims.py":
            continue
        text = pfad.read_text(encoding="utf-8")
        for muster in VERBOTEN:
            assert not re.search(muster, text), (pfad.name, muster)


def test_zufalls_seed_schreibweise():
    """In Texten steht „Zufalls-Seed“ (mit Bindestrich, groß); „Zufallsseed“, „Zufalls Seed“ und „Seed“ allein als deutsches Wort sind falsch."""
    for pfad in DATEIEN:
        if pfad.suffix != ".md":
            continue
        text = pfad.read_text(encoding="utf-8")
        assert not re.search(r"Zufallsseed|Zufalls Seed|Zufalls-seed", text), pfad.name


def test_echte_umlaute_in_texten():
    for pfad in DATEIEN:
        text = re.sub(r"https?://\S+", "", pfad.read_text(encoding="utf-8"))           # Adressen dürfen ae, oe, ue enthalten
        assert not re.search(r"\b(fuer|ueber|Rueckgang|waehrend|Moeglich\w*|Aenderung\w*)\b", text), pfad.name


# ---- README und Seite: jede Zahl in den Messreihen, jede Aussage in einem Test ---------------------------------------------------------------------------------------------------------

import dkg_constants as C  # noqa: E402
import dkg_daten as DA  # noqa: E402
import dkg_evaluation as EV  # noqa: E402
import dkg_experiment as X  # noqa: E402
import dkg_scenario as S  # noqa: E402

README = (ROOT / "README.md").read_text(encoding="utf-8")
AG = DA.aussagen()
ZAHL = re.compile(r"(?<![A-Za-z_\d.,])\d+(?:[.,]\d+)?")


def _norm(token: str) -> str:
    t = token.replace(",", ".").lstrip("+−-")
    return t.rstrip("0").rstrip(".") if "." in t else t


def _zahlen(text: str) -> set[str]:
    return {_norm(m.group(0)) for m in ZAHL.finditer(text)}


def _alle_zahlen_in(obj, out: set) -> None:
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        for st in (0, 1, 2, 3):
            out.add(_norm(("%%.%df" % st) % abs(obj)))
        out.add(_norm(str(abs(obj))))
    elif isinstance(obj, str):
        out.update(_zahlen(obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _alle_zahlen_in(k, out)
            _alle_zahlen_in(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _alle_zahlen_in(v, out)


def _readme_ohne_code() -> str:
    t = re.sub(r"```.*?```", "", README, flags=re.S)
    t = re.sub(r"`[^`]*`", "", t)
    t = re.sub(r"\]\(https?://[^)]*\)", "]", t)
    t = re.sub(r"https?://\S+", "", t)
    return re.sub(r"\b20\d\d-\d\d-\d\d\b", "", t)


def _quellen_zahlen() -> set[str]:
    erlaubt: set[str] = set()
    for pfad in sorted((ROOT / "data").glob("*.json")):
        _alle_zahlen_in(json.loads(pfad.read_text(encoding="utf-8")), erlaubt)
    a = AG
    for k, v in a.items():
        erlaubt |= _zahlen(EV.messung_text(k, v["messung"]))
        erlaubt |= _zahlen(v["erwartung"])
    rand = DA.r_punkt(C.UNENDLICH, C.RHO_RASTER_BREIT[-1], "G", "Z", C.DELTA_STANDARD)
    for _, satz in EV.nicht_bestaetigt(a, rand["W"], rand["rho"]):
        erlaubt |= _zahlen(satz)
    for name in dir(C):
        if name.isupper():
            _alle_zahlen_in(getattr(C, name), erlaubt)
    erlaubt |= {_norm(z) for z in EXTRA}
    return erlaubt


# Zahlen der README, die weder in data\*.json noch in den Texten der Seite noch in den Konstanten stehen, mit Grund.
EXTRA = {
    "13": "Teile von dkg_vorrechnen.py --check (BAUSTAND 7.1)",
    "120": "Konfigurationen der Umsetzung nur aus KERN.md (test_kern_beschreibung)",
    "240": "Konfigurationen des Abgleichs (kern_abgleich_konfigs.json)",
    "1.2": "ρ_nom des Durchsatzmaßes (dkg_make_min.py, Abschnitt 7.2 des BAUSTAND)",
    "35": "Nenner der Fluid-Gegenprobe (35 Einstellungen)",
    "300": "Ticks des Ausschnitts der Draufsicht (dkg_presets.AUSSCHNITT_DAUER, geprüft in test_szene.py)",
    "11409": "letzter der zehn Zufalls-Seeds der Draufsicht (dkg_presets.SEEDS_DRAUFSICHT, geprüft in test_szene.py)",
}


def test_readme_zahlen_stehen_in_den_messreihen():
    """Jede Dezimalzahl und jede ganze Zahl ab 100 der README steht in data\\*.json, in den Texten der Seite (Aussagen, Nicht bestätigt) oder in den Konstanten des Kerns; kleine ganze Zahlen sind frei."""
    erlaubt = _quellen_zahlen()
    fehlt = sorted({z for z in _zahlen(_readme_ohne_code()) if ("." in z or int(z) >= 100) and z not in erlaubt})
    assert not fehlt, "Zahlen der README ohne Beleg in den Messreihen: %s" % fehlt


def test_urteile_gezaehlt():
    z = EV.urteile_zaehlung(AG)
    assert (z["bestätigt"], z["verschoben"], z["widerlegt"], z["nicht gemessen"]) == (14, 0, 1, 2)
    assert "**14 bestätigt, 0 verschoben, 1 widerlegt, 2 nicht gemessen**" in README
    assert len(AG) == 17 and AG["A2"]["urteil"] == "widerlegt" and AG["A15"]["urteil"] == AG["A16"]["urteil"] == "nicht gemessen"


def _z(x, st=2, vz=False):
    return EV.zahl(x, st, vz)


def test_readme_befunde_gleich_den_messreihen():
    p = DA.r_punkt(2, 0.80, "G", "Z", 400)
    a2, a17, a5, a6 = AG["A2"]["messung"], AG["A17"]["messung"], AG["A5"]["messung"], AG["A6"]["messung"]
    brauchen = [
        "%d Pakete je Lauf: V_S %s, V_Z %s, V_SZ %s, W = %s Pp (SE %s)" % (p["n"], _z(p["V_S"], 2, True), _z(p["V_Z"], 2, True), _z(p["V_SZ"], 2, True), _z(p["W"], 2, True), _z(p["se_W"])),
        "q 1: bei ρ 0,70, %s (SE %s)" % (_z(a2["q=1"]["W_max"], 2, True), _z(a2["q=1"]["se"])),
        "q 2: bei ρ 0,80, %s" % _z(a2["q=2"]["W_max"], 2, True),
        "q 4: bei ρ 0,85, %s (SE %s)" % (_z(a2["q=4"]["W_max"], 2, True), _z(a2["q=4"]["se"])),
        "(ρ 0,95, %s, SE %s)" % (_z(a2["q=inf"]["W_max"], 2, True), _z(a2["q=inf"]["se"])),
        "W_max(q 2) ÷ W_max(q unendlich) = %s ÷ %s = %s" % (_z(a6["W_max_q2"]), _z(a6["W_max_qinf"]), _z(a6["verhaeltnis"])),
        "gegen G %s, gegen L %s (Differenz %s)" % (_z(a17["W_rho090_G"], 2, True), _z(a17["W_rho090_L"], 2, True), _z(a17["differenz"], 2, True)),
        "Gipfel bei δ 400 bei ρ 0,80 (%s), bei δ 1500 bei ρ 0,90 (%s)" % (_z(a5["gipfel_delta400"][1], 2, True), _z(a5["gipfel_delta1500"][1], 2, True)),
        "bei ρ 0,75 %s gegen %s (SE %s)" % (_z(a5["W_rho075_delta400"], 2, True), _z(a5["W_rho075_delta1500"], 2, True), _z(a5["se_rho075_delta1500"])),
    ]
    assert (a2["q=1"]["gipfel_rho"], a2["q=2"]["gipfel_rho"], a2["q=4"]["gipfel_rho"], a2["q=inf"]["gipfel_rho"]) == (0.70, 0.80, 0.85, 0.95)
    assert (a17["gipfel_G"][0], a17["gipfel_L"][0]) == (0.80, 0.90)
    fehlend = [b for b in brauchen if b not in README]
    assert not fehlend, fehlend


def test_readme_befunde_einzelwerte_aus_dem_raster():
    """Einzelne W-Werte der Tabelle gegen die Datei."""
    erwartet = {
        (2, 0.95, "G", "Z", 400): "q 2 %s bei ρ 0,95" % "+1,91",
        (2, 1.05, "G", "Z", 400): "−3,50 bei ρ 1,05",
        (2, 1.15, "G", "Z", 400): "−4,07 bei ρ 1,15",
        (1, 0.90, "G", "Z", 400): "q 1 −2,22 bei ρ 0,90",
        (1, 0.95, "G", "Z", 400): "−3,66 bei ρ 0,95",
        (C.UNENDLICH, 1.15, "G", "Z", 400): "(+1,66)",
        (2, 0.65, "G", "K", 400): "ρ 0,65 +14,88",
        (2, 0.65, "G", "Z", 400): "(Z: +1,35)",
        (2, 0.90, "G", "K", 400): "ρ 0,90 −2,74",
        (2, 0.95, "G", "K", 400): "ρ 0,95 −7,59",
        (2, 0.75, "G", "Z", 1500): "+2,61 (SE 0,43)",
        (2, 0.75, "G", "Z", 400): "bei ρ 0,75 +5,19",
        (2, 0.50, "G", "Z", 400): "ρ 0,50: W = +0,01",
    }
    for schluessel, text in erwartet.items():
        punkt = DA.r_punkt(*schluessel)
        zahl = re.search(r"[+−]\d+,\d\d", text).group(0)
        assert _z(punkt["W"], 2, True) == zahl, (schluessel, zahl, punkt["W"])
        assert text in README, text
    assert DA.r_punkt(2, 0.75, "G", "Z", 400)["n"] == 4971


def test_readme_spielraum_gleich_den_messreihen():
    w = {s: DA.einstellung(s)["sammel_Z"]["W"] for s in C.FEST}
    for s, text in (("S2", "S2 %s"), ("S3", "S3 %s"), ("S5", "S5 %s"), ("S6", "S6 %s"), ("S1", "S1 %s"), ("S4", "S4 %s")):
        assert text % _z(w[s], 2, True) in README, s
    tau = DA.einstellung("S3")["tau_Z"]
    assert "S3 %s bei τ 150, %s bei τ 4800" % (_z(tau["150"]["W"], 2, True), _z(tau["4800"]["W"], 2, True)) in README
    assert all(DA.einstellung(s)["tau_Z"]["19200"]["klasse"] == 0 and abs(DA.einstellung(s)["tau_Z"]["19200"]["W"]) < 0.05 for s in C.FEST)
    sp = AG["A8"]["messung"]["spearman"]
    assert "S2 %s, S3 %s, S6 %s" % tuple(_z(sp[s], 2, True) for s in ("S2", "S3", "S6")) in README


def test_readme_fluid_und_ueberdeckung_gleich_den_messreihen():
    a11, a10 = AG["A11"]["messung"], AG["A10"]["messung"]
    text10 = EV.messung_text("A10", a10)
    text11 = EV.messung_text("A11", a11)
    for teil in ("34 von 35", "0,15 Pp", "+0,97", "15 von 15"):
        assert teil in text11 and teil in README, teil
    for teil in ("27 Strukturzellen von 51", "λ im Median 0,64", "Minimum-nah 17, Summe-nah 10", "25 signifikant", "Minimum-nah 63 %"):
        assert teil in text10, teil
    for teil in ("27 von 51 Einstellungen sind Strukturzellen (24 im Boden)", "in 27 von 27 negativ, in 25 signifikant", "im Median bei 0,64; 17 Zellen sind Minimum-nah, 10 Summe-nah"):
        assert teil in README, teil


def test_readme_nicht_bestaetigt_gleich_der_seite():
    """Die Sätze der Seite („Nicht bestätigt“) stehen in der README, soweit sie dort steht: Erwartung und Messung je Kürzel."""
    rand = DA.r_punkt(C.UNENDLICH, C.RHO_RASTER_BREIT[-1], "G", "Z", C.DELTA_STANDARD)
    liste = EV.nicht_bestaetigt(AG, rand["W"], rand["rho"])
    assert [k.split(",")[0] for k, _ in liste] == ["A2", "R3", "R5", "B2", "N1-a", "N5-b"]
    for kuerzel, satz in liste:
        kurz = kuerzel.split(",")[0]
        zeile = next((z for z in README.splitlines() if z.startswith("* **%s" % kurz)), None)
        assert zeile, kuerzel
        assert satz.split(" Gemessen")[0] in zeile, kuerzel                          # die Erwartung wörtlich wie auf der Seite
        assert _zahlen(satz) <= _zahlen(zeile), (kuerzel, _zahlen(satz) - _zahlen(zeile))      # alle Zahlen der Seite stehen auch in der README
    assert "A14: R2 erfüllt; R3, R5, B2, N1-a, N5-b verfehlt" in README
    assert AG["A14"]["messung"]["erfuellt"] == {"B2": False, "N1-a": False, "N5-b": False, "R2": True, "R3": False, "R5": False}


def test_readme_abschaltpruefung_gleich_den_messreihen():
    m = AG["A13"]["messung"]
    for art, zeile in (("T", "| T: zweite Umsetzung auf dem Takt (SimPy) | %d | %d | %d |"), ("Pr", "| Pr: Protokollprüfer aus Zeitstempeln | %d | %d | %d |"),
                       ("V", "| V: Lindley-Vorgänger (nur q unendlich) | %d | %d | %d |"), ("S", "| S: Spitze aus oder an (Selbstvergleich) | %d | %d | %d |"),
                       ("Z", "| Z: Stromtrennung der Zuordnung (Selbstvergleich) | %d | %d | %d |")):
        assert zeile % (m["konfigurationen"][art], m["zellen"][art], m["abweichungen"][art]) in README, art
    q, sp, zu = m["negativ"]["q"], m["negativ"]["spitze"], m["negativ"]["zuordnung"]
    assert "weicht in %d von %d Konfigurationen ab; %d der %d Konfigurationen haben keinen Verpasser, dort kann q nichts ändern" % (q[0], q[1], q[2], q[1]) in README
    assert "Spitze an gegen aus in %d von %d, andere Zuordnung in %d von %d" % (*sp, *zu) in README


def test_gegenprobe_ohne_spitze_ist_w_null():
    """Ohne Spitze (φ = 0) sind S und F dieselben Läufe: W ist in jeder Frist und jedem Zufalls-Seed exakt 0."""
    konfig = S.Konfig(rho=0.9, p=4000, q=2, k=4, g=4, regel="Z", phi=0.0, w=0.2, s=0.5)
    fristen = X.fristen_sammel([0, 400]) + X.fristen_paket([300, 1200])
    for seed in (11400, 11401, 11402):
        for bezug in ("G", "L"):
            zellen = X.vier_zellen(konfig, seed, fristen, bezug=bezug, regel="Z")
            for zeile in X.w_je_frist(zellen, bezug, "Z"):
                assert zeile["W"] == 0.0 and zeile["V_S"] == 0.0, (seed, bezug, zeile)


def test_s5_gleich_s2_bei_paketbezogener_frist():
    """Bei paketbezogener Frist wirkt die Sammelfrist δ nicht: S5 (δ 1000) und S2 (δ 400) haben dieselben Einstellungen sonst, also dieselben τ-Werte."""
    assert C.FEST["S5"][:3] == C.FEST["S2"][:3] and C.FEST["S5"][3] != C.FEST["S2"][3]
    a, b = DA.einstellung("S2")["tau_Z"], DA.einstellung("S5")["tau_Z"]
    assert a == b
    assert "S5 gibt dieselben Werte wie S2" in open(ROOT / "app.py", encoding="utf-8").read()


def test_zitate_haben_fundstelle_und_modelle_verschieden():
    assert "Fedtke und Boysen (2017, Transportation Science 51(1))" in README and "Stufe K" in README
    assert "Modelle verschieden" in README
    assert "keine Quelle der Stufe V" in README
    app = open(ROOT / "app.py", encoding="utf-8").read()
    assert "Fedtke und Boysen (2017, Transportation Science 51(1))" in app and "Stufe K" in app and "die Modelle sind verschieden" in app
    assert AG["A15"]["urteil"] == "nicht gemessen" and AG["A16"]["urteil"] == "nicht gemessen"


def test_readme_nennt_die_kante_zum_nachbarstueck():
    app = open(ROOT / "app.py", encoding="utf-8").read()
    assert "unterscheidet sich Seed für Seed" in README and "unterscheidet sich Seed für Seed" in app
    assert "nicht mit dem Nachbarstück verglichen" in README
    assert "github.com/sebastian-hanisch" not in README           # kein Link auf das unveröffentlichte Nachbarstück
    assert not re.search(r"\b640\b", README)                       # die Zahl der Vergleiche steht nicht in einem Test dieses Repos


def test_readme_nennt_die_live_adresse_und_das_repository():
    assert "(https://sebastianhanisch-drehkreuz-gesamt-demo.streamlit.app/)" in README
    assert "github.com/sebastianhanisch-net/drehkreuz-gesamt-demo" in README


def test_readme_behauptet_nichts_ueber_nicht_gelaufene_pruefungen():
    assert "Noch nicht gelaufen: `/demo-check`" in README and "Linux (Docker, Python 3.12, 2026-12-08)" in README
    assert "validiert" not in README.replace("nicht validiert", "")


def test_readme_sagt_was_die_zaehlung_bestaetigt_bedeutet():
    """A10, A14, A17 zählen als bestätigt, weil eine vorab erwartete Verfehlung eintrat; README und Seite sagen es."""
    app = open(ROOT / "app.py", encoding="utf-8").read()
    assert "Drei der 14 (A10, A14, A17) zählen nur deshalb als bestätigt, weil eine vorab erwartete Verfehlung eingetreten ist" in README
    assert "Drei der bestätigten (A10, A14, A17) zählen nur deshalb als bestätigt" in app
    assert "Drei der bestätigten Aussagen (A10, A14, A17) zählen nur deshalb als bestätigt" in app
    erwartung = {k: AG[k]["erwartung"] for k in ("A10", "A14", "A17")}
    assert "N1-a verfehlt" in erwartung["A10"] and "N5-b verfehlt" in erwartung["A17"] and "R3, R5, B2, N1-a, N5-b verfehlt" in erwartung["A14"]


def test_readme_a2_gipfel_nicht_von_der_nachbarschaft_unterscheidbar():
    """Zusatz zu A2 steht gleichlautend in README und Seite; die Zahlen kommen aus dem Raster (q unendlich: ρ 0,80 bis 0,95; Bezug L: größter Wert im Raster bis ρ 1,15)."""
    plateau = [DA.r_punkt(C.UNENDLICH, r, "G", "Z", C.DELTA_STANDARD) for r in C.RHO_RASTER if r >= 0.80]
    ws = [p["W"] for p in plateau]
    se = max(p["se_W"] for p in plateau)
    assert max(ws) - min(ws) <= 1.1 * se                                   # „höchstens etwa 1 SE“
    gl = EV.gipfel(C.RHO_RASTER_BREIT, [p["W"] for p in DA.verlauf(C.UNENDLICH, "L", "Z", C.DELTA_STANDARD)])
    assert gl[0] == 1.05
    assert EV.a2_zusatz((min(ws), max(ws)), gl) in README
    # q 1 (ρ 0,70 gegen 0,75) und q 2 (ρ 0,80 gegen 0,85): Nachbarwert innerhalb 1 SE
    for q, r1, r2 in ((1, 0.70, 0.75), (2, 0.80, 0.85)):
        a, b = DA.r_punkt(q, r1, "G", "Z", 400), DA.r_punkt(q, r2, "G", "Z", 400)
        assert 0 <= a["W"] - b["W"] <= max(a["se_W"], b["se_W"]), q
    assert "q 1 (ρ 0,75: %s), q 2 (ρ 0,85: %s)" % (_z(DA.r_punkt(1, 0.75, "G", "Z", 400)["W"], 2, True), _z(DA.r_punkt(2, 0.85, "G", "Z", 400)["W"], 2, True)) in README


def test_readme_a11_nennt_seeds_und_einstellungen():
    zeile = next(z for z in README.splitlines() if z.startswith("| Reicht eine Fluid-Rechnung ohne Ring?"))
    assert "Je 20 Zufalls-Seeds (11400 bis 11419) und 35 Einstellungen" in zeile
    assert len(DA.N2_RHOS) * len(DA.lade("raster_n2_q2")["_meta"]["varianten"]) == 35 and DA.lade("raster_n2_q2")["_meta"]["n_seeds"] == 20


def test_readme_begriffe_gleich_den_konstanten():
    """Die Begriffsliste nennt S1 bis S6 und V1 bis V5 mit den Werten der Konstanten und Messreihen."""
    teil = README.split("## Begriffe")[1].split("## Methodik")[0]
    for s, (rho, phi, w, delta) in C.FEST.items():
        zahlen = "%s (%s; %s; %s; %d)" % (s, _z(rho, 2), _z(phi, 1), _z(w, 1), delta)
        assert zahlen in teil, zahlen
    for v, m in DA.lade("raster_n2_q2")["_meta"]["varianten"].items():
        zahlen = "%s (%s; %s; %d; %s)" % (v, _z(m["phi"], 1), _z(m["w"], 1), m["delta"], _z(m["s"], 1))
        assert zahlen in teil, zahlen
    for wort in ("ρ (Auslastung)", "Strukturlesart", "Reserve", "Decke", "Prüfmarke", "Strukturzelle", "λ", "Zuordnung P", "m_Z/m_G", "Anteil von P"):
        assert wort in teil, wort


def test_tabelle_nennt_nur_vorhandene_tests():
    tabelle = README.split("## Zahl und Test")[1].split("## Verifikation")[0]
    vorhanden = {}
    for pfad in (ROOT / "tests").glob("test_*.py"):
        vorhanden[pfad.name] = pfad.read_text(encoding="utf-8")
    alle = "\n".join(vorhanden.values())
    for name in re.findall(r"`(test_[a-z0-9_]+)`", tabelle):
        assert re.search(r"def %s\b" % re.escape(name), alle), name
    for name in re.findall(r"`(test_[a-z0-9_]+\.py)`", tabelle):
        assert name in vorhanden, name


def test_verluste_ueberdecken_sich_steht_nirgends():
    for pfad in DATEIEN:
        assert "Verluste überdecken sich" not in pfad.read_text(encoding="utf-8"), pfad.name


def test_haelften_text_nennt_beide_haelften():
    p = DA.r_punkt(2, 0.80, "G", "Z", 400)
    assert "%s und %s" % (_z(p["W_h1"], 2, True), _z(p["W_h2"], 2, True)) in README
