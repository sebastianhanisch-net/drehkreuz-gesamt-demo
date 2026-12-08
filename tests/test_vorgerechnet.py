"""Vorgerechnete Messreihen (data\\*.json): Struktur, Zufalls-Seeds im Block 11400 bis 11499, keine Nullspalten, Neu-Rechnen einer Stichprobe als Band,
Aussagen A1 bis A17 aus den Dateien neu gezählt. Das volle Neu-Rechnen (alle Zellen, bitgleich) macht `--check` der drei Werkzeuge in tools\\ (Anleitung in BAUSTAND.md)."""

import hashlib
import json
import math
import sys
from pathlib import Path

import pytest

import dkg_constants as C

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "tools"))

import dkg_make_bestaetigung as MB  # noqa: E402
import dkg_make_min as MM  # noqa: E402
import dkg_make_raster as MR  # noqa: E402
import dkg_vorrechnen as V  # noqa: E402

RASTER = ("r_q1", "r_q2", "r_q4", "r_qinf")
N2 = ("n2_qinf", "n2_q2", "n2_q1")
DATEIEN = ["raster_" + t for t in RASTER + N2] + ["min_m1", "min_m2", "min_m3", "min_zusammen", "bestaetigung_b_n4", "bestaetigung_aussagen"]
BLOCK = range(11400, 11500)


def lade(name):
    return json.loads((DATA / (name + ".json")).read_bytes().decode("utf-8"))


def ohne_meta(d):
    return {k: v for k, v in d.items() if not k.startswith("_")}


def gleich(a, b, tol=1e-9):
    """Zahlen als Band (Plattform: letzte Stelle), Ganzzahlen, Texte und Strukturen exakt."""
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(gleich(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)):
        return isinstance(b, (list, tuple)) and len(a) == len(b) and all(gleich(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(a))
    return a == b


@pytest.fixture(scope="module")
def d():
    return {n: lade(n) for n in DATEIEN}


def test_alle_dateien_da_und_ohne_zeitstempel(d):
    for n in DATEIEN:
        text = (DATA / (n + ".json")).read_bytes().decode("utf-8")
        assert "\r" not in text, n
        assert not any(w in text.lower() for w in ("zeitstempel", "\"datum\"", "laufzeit", "dauer", "timestamp")), n


def test_zufalls_seeds_im_block(d):
    for n in DATEIEN:
        meta = d[n]["_meta"]
        if "zufalls_seeds" in meta:
            a, b = meta["zufalls_seeds"]
            assert a in BLOCK and b in BLOCK and a <= b, n
            assert meta.get("n_seeds", b - a + 1) == b - a + 1, n
    assert set(V.SEEDS) == set(BLOCK)
    assert all(s in BLOCK for s in MR.N2_SEEDS) and len(MR.N2_SEEDS) == 20
    # frisch: nicht die Seeds der Vorproben (4001 bis 4040) und des Kernabgleichs (7000 bis 7239)
    assert not (set(V.SEEDS) & (set(C.VORPROBE_SEEDS) | set(range(7000, 7240))))


def test_raster_struktur(d):
    for t in RASTER:
        z = ohne_meta(d["raster_" + t])
        q = d["raster_" + t]["_meta"]["q"]
        kombis = {"GZ"} | ({"GK"} if q == "2" else set()) | ({"LZ"} if q in ("2", "inf") else set())
        erwartet = {"q=%s|rho=%.2f|%s" % (q, r, k) for r in C.RHO_RASTER_BREIT for k in kombis}
        assert set(z) == erwartet, t
        for e in z.values():
            assert len(e["W"]) == len(C.DELTAS) == len(e["se_W"]) == len(e["klasse"])
            assert all(k in (-1, 0, 1) for k in e["klasse"])
            assert all(s >= 0 for s in e["se_W"])
    for t in N2:
        z = ohne_meta(d["raster_" + t])
        assert len(z) == 35 and set(z) == {"%s|rho=%.2f" % (v, r) for v in MR.N2_VARIANTEN for r in MR.N2_RHOS}, t
        assert all(e["n_seeds"] == 20 for e in z.values())


def test_keine_nullspalte(d):
    """Eine Spalte, die überall null ist, hieße: die Variante läuft nie (Bug-Signal). Je Datei und Feld mindestens ein Wert ungleich null."""
    for t in RASTER:
        z = ohne_meta(d["raster_" + t])
        for feld in ("V_G", "V_S", "V_Z", "V_SZ", "W", "se_W"):
            assert any(abs(x) > 1e-9 for e in z.values() for x in e[feld]), (t, feld)
        for k, e in z.items():                                  # jede Zelle: bei ρ ≥ 0,70 gibt es Spitzenverlust und Verlust der Zuordnung
            if k.endswith("|GZ") and ("rho=0.70" in k or "rho=0.95" in k):
                assert any(x > 0 for x in e["V_S"]) and any(x > 0 for x in e["V_Z"]), k
    for t in N2:
        z = ohne_meta(d["raster_" + t])
        for feld in ("V_S", "V_Z", "V_SZ", "W", "W_fluid"):
            assert any(abs(e[feld]) > 1e-9 for e in z.values()), (t, feld)
    for t in ("min_m1", "min_m2", "min_m3"):
        z = ohne_meta(d[t])
        for feld in ("L_E", "L_Z", "L_EZ"):
            assert any(e[feld] > 0.5 for e in z.values()), (t, feld)
    b = ohne_meta(d["bestaetigung_b_n4"])
    for n, e in b.items():
        assert e["nicht_leer"] == 0, n
        assert any(abs(x) > 1e-9 for x in e["W_je_seed_sammel_Z"]) or n in ("S1", "S4"), n
        assert any(s["V_S"] > 0 for s in e["tau_Z"].values()), n


def test_kappe_kein_lauf_offen(d):
    assert all(e["nicht_leer"] == 0 for e in ohne_meta(d["bestaetigung_b_n4"]).values())


def test_min_zusammen_aus_den_teilen(d):
    """`zusammen` ist aus den drei Dateien ableitbar (schnell, ohne Läufe) und gleich der gespeicherten Datei."""
    assert V.json_text(MM.zusammen()) == (DATA / "min_zusammen.json").read_bytes().decode("utf-8").replace("\r\n", "\n")
    assert len(d["min_zusammen"]["_meta"]) and d["min_zusammen"]["_meta"]["n_einstellungen"] == 51
    assert len(set(MM.EINSTELLUNGEN)) == 51


def test_identitaet_bezug(d):
    for t in ("r_q2", "r_qinf"):
        for k, e in ohne_meta(d["raster_" + t]).items():
            if k.endswith("|LZ"):
                assert e["identitaet_max"] <= 1e-9, k


def test_aussagen_vollstaendig(d):
    a = ohne_meta(d["bestaetigung_aussagen"])
    assert set(a) == {"A%d" % i for i in range(1, 18)}
    for nr, e in a.items():
        assert e["nr"] == nr
        assert e["urteil"] in ("bestätigt", "verschoben", "widerlegt", "nicht gemessen"), nr
        assert (e["urteil"] == "nicht gemessen") == (nr in ("A15", "A16")), nr


def test_aussagen_aus_den_dateien_neu_gezaehlt(d, monkeypatch):
    """Alle Aussagen außer A13 (Abschaltprüfung, eigener Test) aus den gespeicherten Dateien neu gezählt: gleich der gespeicherten Datei."""
    monkeypatch.setattr(MB, "a13", lambda D: d["bestaetigung_aussagen"]["A13"])
    neu = MB.aussagen_teil()
    assert V.json_text(neu) == V.json_text(d["bestaetigung_aussagen"])


def test_hypothesen_unveraendert():
    text = (ROOT / "BAU_HYPOTHESEN.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
    assert hashlib.sha256(text.encode("utf-8")).hexdigest() == "75370badd567c412c306542fdead836e9d7f00c87ddbeb73363c9f940e61268c"


# ---- Neu-Rechnen einer Stichprobe (Band) ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("q,rho", [(1, 0.50), (C.UNENDLICH, 0.55)])
def test_raster_zelle_neu_gerechnet(d, q, rho):
    zs = [MR.r_aufgabe((q, rho, sd)) for sd in V.SEEDS]
    neu = MR.r_auswertung(q, rho, zs)
    alt = ohne_meta(d["raster_" + {1: "r_q1", C.UNENDLICH: "r_qinf"}[q]])
    assert neu and all(gleich(alt[k], e) for k, e in neu.items())


def test_n2_zelle_neu_gerechnet(d):
    q, v, rho = C.UNENDLICH, "V3", 0.55
    zs = [MR.n2_aufgabe((v, rho, q, sd)) for sd in MR.N2_SEEDS]
    k, e = MR.n2_auswertung(v, rho, zs)
    assert gleich(ohne_meta(d["raster_n2_qinf"])[k], e)


def test_min_einstellung_neu_gerechnet(d):
    i = 44                                                      # (0,7; q 4; r 32; eng 1, 2): wenige Pakete, schnell
    neu = MM.m_einstellung(i, 1)
    assert gleich(d["min_m3"]["einstellung=%02d" % i], neu)


def test_b_einstellung_erste_zufalls_seeds_neu_gerechnet(d):
    """Je Zufalls-Seed gespeichert: W bei Sammelfrist (Z) und m_Z/m_G; die ersten zehn Zufalls-Seeds von S2 neu gerechnet."""
    sd = V.SEEDS[:10]
    zs = [MB.b_aufgabe(("S2", s)) for s in sd]
    e = ohne_meta(d["bestaetigung_b_n4"])["S2"]
    w = [MB.X.w_je_frist({"n": z["n"], **{k: z[k] for k in ("F|G", "S|G", "F|Z", "S|Z")}}, "G", "Z")[0]["W"] for z in zs]
    assert gleich(w, e["W_je_seed_sammel_Z"][:10]) and gleich([z["mz_mg"] for z in zs], e["mz_mg"][:10])
    assert all(z["leer"] for z in zs)


def test_neu_rechnen_ist_deterministisch():
    a = MR.r_aufgabe((C.UNENDLICH, 0.50, V.SEEDS[0]))
    assert a == MR.r_aufgabe((C.UNENDLICH, 0.50, V.SEEDS[0]))


def test_json_text_deterministisch_und_ohne_nan():
    x = {"b": {"z": 1.5, "a": [1, 2]}, "a": 0.1 + 0.2}
    assert V.json_text(x) == V.json_text(json.loads(V.json_text(x)))
    assert V.json_text(x).startswith('{\n"a":')
    with pytest.raises(ValueError):
        V.json_text({"a": math.nan})
