"""Kern-Prüfsummen: der kopierte Takt und der Vorlagenteil des Zufallsgenerators sind unverändert, die Kerndateien ändern sich nur mit neuem Abgleich.

`dkg_takt.py` ist eine Kopie von `terminalsimulation-planung/kern_simpy/ts_takt.py` (Bytevergleich, wenn die Quelle da ist, sonst nur die Prüfsumme). Der Teil von `dkg_rng.py` vor der
Zusatzmarke ist die Vorlage `rng_splitmix64_exact.py`. Die fünf Kerndateien (Konstanten, Zufall, Takt, Szenario, Algorithmus) haben festgehaltene Prüfsummen (LF-Zeilenenden): wer sie
ändert, schreibt sie mit `python tools/kern_abgleich.py summen` neu und erzeugt den Abgleich für die zweite Umsetzung neu (`erzeugen`)."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import kern_abgleich as KA  # noqa: E402

SUMMEN = json.loads((ROOT / "tests" / "kern_pruefsummen.json").read_text(encoding="utf-8"))


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.mark.parametrize("name", KA.KERN_DATEIEN)
def test_kerndatei_unveraendert(name):
    assert sha(KA.lf(ROOT / name)) == SUMMEN[name], "%s wurde verändert: Abgleich neu erzeugen (tools/kern_abgleich.py summen, erzeugen)" % name


def test_takt_ist_kopie_der_quelle():
    if not KA.QUELLE_TAKT.is_file():
        pytest.skip("Quelle ts_takt.py nicht vorhanden (nur lokal)")
    assert (ROOT / "dkg_takt.py").read_bytes().replace(b"\r\n", b"\n") == KA.QUELLE_TAKT.read_bytes().replace(b"\r\n", b"\n")


def test_takt_prueffsumme_gleich_der_quelle_in_der_reihe():
    """Dieselbe Prüfsumme wie `ts_takt.py` in kai-gesamt-demo (tests/kern_pruefsummen.json dort)."""
    assert SUMMEN["dkg_takt.py"] == "5499315e6cf9ad8cf43adaefc1d99d885b200b42f577c30d4c5935f0108b6d44"


def test_rng_vorlagenteil_ist_die_vorlage():
    assert sha(KA.vorlagenteil_rng()) == SUMMEN["dkg_rng.py#vorlage"]
    if not KA.VORLAGE_RNG.is_file():
        pytest.skip("Vorlage nicht vorhanden (nur lokal)")
    vorlage = KA.lf(KA.VORLAGE_RNG)
    assert KA.vorlagenteil_rng().rstrip("\n") == vorlage.rstrip("\n")


def test_nur_die_erwarteten_kerndateien_sind_erfasst():
    assert set(SUMMEN) == set(KA.KERN_DATEIEN) | {"dkg_rng.py#vorlage"}
