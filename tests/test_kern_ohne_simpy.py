"""Die Laufzeitumgebung der App hat kein SimPy (Test-venv ja, Laufzeit-venv nein): nur `dkg_ring_takt`, `dkg_takt` und `dkg_abschaltung` (nur Tests) dürfen es oder den Takt einbinden."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERLAUBT = {"dkg_ring_takt.py", "dkg_takt.py", "dkg_abschaltung.py"}
VERBOTEN = {"simpy", "dkg_takt", "dkg_ring_takt"}


def importe(pfad):
    baum = ast.parse(pfad.read_text(encoding="utf-8"))
    out = set()
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Import):
            out |= {a.name.split(".")[0] for a in knoten.names}
        elif isinstance(knoten, ast.ImportFrom) and knoten.module:
            out.add(knoten.module.split(".")[0])
    return out


def test_app_und_kern_ohne_simpy():
    for pfad in [ROOT / "app.py", *ROOT.glob("dkg_*.py")]:
        if pfad.name in ERLAUBT:
            continue
        assert not (importe(pfad) & VERBOTEN), pfad.name
