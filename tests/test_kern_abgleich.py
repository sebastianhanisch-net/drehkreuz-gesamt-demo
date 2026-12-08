"""Abgleich für die zweite Umsetzung (KERN.md Abschnitt 11): 240 Konfigurationen, Prüfsummen der Eingaben und Ergebnisse, Zähler, die ersten fünf Pakete.

Der Test rechnet den Kern neu und vergleicht mit `kern_abgleich_erwartet.json`; eine zweite Umsetzung aus KERN.md allein muss dieselben Zahlen liefern. Hier wird auch
geprüft, dass die Konfigurationen alles abdecken, was der Plan verlangt, und dass kein Zufalls-Seed der Messreihen (11400 bis 11499) vorkommt."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import kern_abgleich as KA  # noqa: E402

KONFIGS = json.loads(KA.KONFIGS.read_text(encoding="utf-8"))
ERWARTET = json.loads(KA.ERWARTET.read_text(encoding="utf-8"))


def test_mindestens_200_konfigurationen_ohne_messseeds():
    assert len(KONFIGS) >= 200 and len(KONFIGS) == len(ERWARTET)
    assert all(not 11400 <= e["zufalls_seed"] <= 11499 for e in KONFIGS)
    assert [e["id"] for e in KONFIGS] == [x["id"] for x in ERWARTET]


def test_abdeckung():
    ks = [e["konfig"] for e in KONFIGS]
    assert {k["regel"] for k in ks} == {"G", "K", "Z", "P", "L"}
    assert {k["q"] for k in ks} == {1, 2, 3, 4, 10 ** 9}
    assert {k["art"] for k in ks} == {"geo", "det"}
    assert {k["k"] for k in ks} == {1, 2, 3, 4, 5, 6} and {k["g"] for k in ks} == {1, 2, 3, 4, 5, 6}
    assert {k["zaehlgrenze"] for k in ks if k["regel"] == "G"} >= {3, 4, 6}
    assert any(k["phi"] == 0 for k in ks) and any(k["phi"] > 0 for k in ks) and any(k["phi"] == 1.0 for k in ks)
    assert any(k["ende"] is None for k in ks) and any(k["ende"] is not None and k["warm"] == 0 for k in ks) and any(k["warm"] > 0 for k in ks)
    assert any(k["n"] is not None for k in ks) and any(k["rho"] is not None and k["rho"] > 1 for k in ks)
    assert any(e["zaehler"]["leer"] for e in ERWARTET) and any(not e["zaehler"]["leer"] for e in ERWARTET)
    assert any(r[5] > 0 for e in ERWARTET for r in e["erste"])                  # Verpasser kommen vor


@pytest.mark.parametrize("i", range(0, 240, 12))
def test_stichprobe_gleich_erwartung(i):
    assert KA.erwartung(KONFIGS[i]) == ERWARTET[i]


def test_alle_konfigurationen_gleich_erwartung():
    abw = [e["id"] for e, soll in zip(KONFIGS, ERWARTET) if KA.erwartung(e) != soll]
    assert abw == []
