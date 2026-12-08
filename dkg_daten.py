"""Zugriff auf die vorgerechneten Messreihen in `data\\*.json` (reine Funktionen, kein Streamlit; die App rechnet diese Reihen nicht im Lauf).

Gerechnet mit `tools\\dkg_make_raster.py`, `tools\\dkg_make_bestaetigung.py` und `tools\\dkg_make_min.py` (Zufalls-Seeds 11400 bis 11499, `--check` rechnet neu und vergleicht bitgleich).
Nicht jede Kombination ist vorgerechnet: die Zuordnung K nur bei q 2 (Bezug G), der Bezug L nur bei q 2 und unendlich (Regel Z); die Funktionen geben dann `None` zurück,
und die App sagt „nicht vorgerechnet“ statt etwas anderes zu zeigen."""

import json
from functools import lru_cache
from pathlib import Path

import dkg_constants as C

DATA = Path(__file__).resolve().parent / "data"
RASTER_DATEI = {1: "raster_r_q1", 2: "raster_r_q2", 4: "raster_r_q4", C.UNENDLICH: "raster_r_qinf"}
N2_DATEI = {1: "raster_n2_q1", 2: "raster_n2_q2", C.UNENDLICH: "raster_n2_qinf"}
MIN_DATEIEN = ("min_m1", "min_m2", "min_m3")
N2_RHOS = (0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15)
SKALARE_JE_DELTA = ("V_G", "V_S", "V_Z", "V_SZ", "W", "se_V_G", "se_V_S", "se_V_Z", "se_V_SZ", "se_W", "klasse", "W_h1", "W_h2")


@lru_cache(maxsize=None)
def lade(name: str) -> dict:
    return json.loads((DATA / (name + ".json")).read_bytes().decode("utf-8"))


def q_schluessel(q: int) -> str:
    return "inf" if q >= C.UNENDLICH else str(q)


def vorgerechnet(q: int, bezug: str, regel: str) -> bool:
    """Welche Kombinationen die Raster enthalten: Z gegen G bei jedem q; K gegen G nur bei q 2; Z gegen L bei q 2 und unendlich."""
    if q not in RASTER_DATEI or bezug not in ("G", "L") or regel not in ("Z", "K"):
        return False
    if regel == "Z":
        return bezug == "G" or q in (2, C.UNENDLICH)
    return bezug == "G" and q == 2


def r_punkt(q: int, rho: float, bezug: str, regel: str, delta: int):
    """Zelle des Rasters R bei (q, ρ, Bezug, Regel, Sammelfrist δ) als Dict mit den Größen in Pp aller Pakete; `None`, wenn nicht vorgerechnet."""
    if not vorgerechnet(q, bezug, regel) or delta not in C.DELTAS:
        return None
    d = lade(RASTER_DATEI[q])
    zelle = d.get("q=%s|rho=%.2f|%s%s" % (q_schluessel(q), rho, bezug, regel))
    if zelle is None:
        return None
    i = C.DELTAS.index(delta)
    out = {k: zelle[k][i] for k in SKALARE_JE_DELTA}
    out.update(n=zelle["n"], n_seeds=d["_meta"]["n_seeds"], rho=rho, q=q, bezug=bezug, regel=regel, delta=delta)
    return out


def verlauf(q: int, bezug: str, regel: str, delta: int):
    """Liste der Punkte über ρ (C.RHO_RASTER_BREIT); `None`, wenn die Kombination nicht vorgerechnet ist."""
    if not vorgerechnet(q, bezug, regel):
        return None
    return [r_punkt(q, rho, bezug, regel, delta) for rho in C.RHO_RASTER_BREIT]


def n2_punkt(q: int, variante: str, rho: float):
    """Zelle von N2 (Fluid gegen Simulation, 20 Zufalls-Seeds): W, SE, Klasse und W_fluid in Pp; nur q 1, 2 und unendlich."""
    if q not in N2_DATEI:
        return None
    return lade(N2_DATEI[q]).get("%s|rho=%.2f" % (variante, rho))


def n2_negativ(q: int) -> dict:
    """Zählung über die 35 Einstellungen von N2 bei q: signifikant negative Zellen der Simulation, davon die mit negativem Fluid-Wert (höchstens −1 Pp, wie in A11), und die Zahl der Zellen."""
    zellen = [v for k, v in lade(N2_DATEI[q]).items() if not k.startswith("_")]
    neg = [z for z in zellen if z["klasse"] == -1]
    return {"sim_neg": len(neg), "fluid_neg": sum(1 for z in neg if z["W_fluid"] <= -1.0), "m": len(zellen)}


def n2_meta(variante: str) -> dict:
    return lade(N2_DATEI[2])["_meta"]["varianten"][variante]


def einstellung(name: str) -> dict:
    """Feste Einstellung S1 bis S6 aus B und N4 (q 2, 100 Zufalls-Seeds): Sammelfrist (Z, K) und paketbezogene Frist je τ."""
    return lade("bestaetigung_b_n4")[name]


def aussagen() -> dict:
    return {k: v for k, v in lade("bestaetigung_aussagen").items() if not k.startswith("_")}


def min_zusammen() -> dict:
    return lade("min_zusammen")


def min_zellen() -> list[dict]:
    """Alle 51 Einstellungen des Durchsatzmaßes (Überlast) in der Reihenfolge ihrer Nummer."""
    out = []
    for name in MIN_DATEIEN:
        out.extend(v for k, v in lade(name).items() if k.startswith("einstellung="))
    return sorted(out, key=lambda e: e["i"])
