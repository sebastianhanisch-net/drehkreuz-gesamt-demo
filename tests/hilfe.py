"""Hilfen der Tests: zufällige Konfigurationen (deterministisch aus SplitMix64) und das Laden der Vormessung (nur lokal vorhanden)."""

import importlib
import sys
from pathlib import Path

import dkg_abschaltung as AB
import dkg_rng
import dkg_scenario as S

ROOT = Path(__file__).resolve().parent.parent
V2 = ROOT.parent / "lagersimulation-planung" / "vormessung" / "v2"
QUELLE_TAKT = ROOT.parent / "terminalsimulation-planung" / "kern_simpy" / "ts_takt.py"
VORLAGE_RNG = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


def vormessung(name: str):
    """Modul der Vormessung (hub_sim, pruefer, h6_lauf ...) oder None, wenn der Ordner fehlt (CI)."""
    if not V2.is_dir():
        return None
    if str(V2) not in sys.path:
        sys.path.append(str(V2))
    sys.dont_write_bytecode = True
    return importlib.import_module(name)


def konfigurationen(n: int, zufalls_seed: int, p: int = 1200, q_liste=(1, 2, 3, 4, "inf")):
    """n zufällige (Konfig, Zufalls-Seed) über alle Regeln G, K, Z, P, L, Spitze an/aus, die q aus q_liste."""
    rng = dkg_rng.SplitMix64(zufalls_seed)
    out = []
    for i in range(n):
        regel = ("G", "K", "Z", "P", "L")[i % 5]
        q = q_liste[(i // 5) % len(q_liste)]
        spitze = (i // 25) % 2 == 1
        konfig, seed = AB.zufalls_konfig(rng, spitze, regel, q)
        out.append((S.Konfig.aus_dict({**konfig.als_dict(), "p": p}) if p != konfig.p else konfig, seed))
    return out
