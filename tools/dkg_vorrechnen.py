"""Gemeinsames der Vorrechen-Werkzeuge (dkg_make_raster.py, dkg_make_bestaetigung.py, dkg_make_min.py).

Jedes Werkzeug zerlegt seine Arbeit in benannte Teile (je höchstens etwa 8 Minuten mit zwei Prozessen). Ein Teil rechnet ein Ergebnis `dict`, das als
`data\\<name>.json` gespeichert wird: deterministisch (feste Schlüsselordnung, Zufalls-Seeds 11400 bis 11499, keine Zeitstempel, keine Laufzeiten), eine Zeile je Schlüssel
der obersten Ebene. `--check` rechnet neu und vergleicht den Text Byte für Byte mit der gespeicherten Datei (Zeilenenden LF).

Aufruf der Werkzeuge (Beispiel): `<test-venv>\\python.exe -X utf8 -B tools\\dkg_make_raster.py --teil r_q2 --procs 2`; ohne `--teil` laufen alle Teile nacheinander."""

import argparse
import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dkg_constants as C  # noqa: E402
import dkg_evaluation as EV  # noqa: E402

SEEDS = C.BAU_SEEDS            # 11400 bis 11499
QNAME = {1: "1", 2: "2", 4: "4", C.UNENDLICH: "inf"}


# ---- Dateien ---------------------------------------------------------------------------------------------------------------------------------


def bereinige(x):
    """Rekursiv: Tupel zu Listen, Schlüssel zu Text; nan oder unendlich sind nicht erlaubt (die Dateien enthalten nur endliche Zahlen)."""
    if isinstance(x, dict):
        return {str(k): bereinige(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [bereinige(v) for v in x]
    if isinstance(x, float) and not math.isfinite(x):
        raise ValueError("nicht endliche Zahl in einem Ergebnis: %r" % (x,))
    return x


def json_text(daten: dict) -> str:
    """Deterministischer Text: eine Zeile je Schlüssel der obersten Ebene (sortiert), darunter kompaktes JSON mit sortierten Schlüsseln."""
    daten = bereinige(daten)
    zeilen = ["%s:%s" % (json.dumps(k, ensure_ascii=False), json.dumps(daten[k], sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
              for k in sorted(daten)]
    return "{\n" + ",\n".join(zeilen) + "\n}\n"


def pfad(name: str) -> Path:
    return DATA / ("%s.json" % name)


def schreibe(name: str, daten: dict) -> Path:
    DATA.mkdir(exist_ok=True)
    p = pfad(name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(json_text(daten))
    return p


def lade(name: str) -> dict:
    return json.loads(pfad(name).read_bytes().decode("utf-8"))


def unterschiede(name: str, daten: dict, grenze: int = 8) -> list[str]:
    """Leere Liste, wenn `daten` bitgleich zur gespeicherten Datei ist, sonst eine kurze Beschreibung der ersten Unterschiede."""
    p = pfad(name)
    if not p.is_file():
        return ["Datei fehlt: %s" % p]
    alt_text = p.read_bytes().decode("utf-8").replace("\r\n", "\n")
    neu_text = json_text(daten)
    if alt_text == neu_text:
        return []
    alt = json.loads(alt_text)
    neu = json.loads(neu_text)
    out = []
    for k in sorted(set(alt) | set(neu)):
        if k not in alt:
            out.append("Schlüssel neu: %s" % k)
        elif k not in neu:
            out.append("Schlüssel fehlt in der Neurechnung: %s" % k)
        elif alt[k] != neu[k]:
            out.append("Schlüssel verschieden: %s" % k)
        if len(out) >= grenze:
            break
    return out or ["Text verschieden (Schlüssel gleich)"]


# ---- Rechnen ---------------------------------------------------------------------------------------------------------------------------------


def parallel(fn, aufgaben, procs: int = 2, chunk: int = 4) -> list:
    """Ergebnisse in der Reihenfolge der Aufgaben; mit procs <= 1 ohne Prozesspool."""
    aufgaben = list(aufgaben)
    if procs <= 1:
        return [fn(a) for a in aufgaben]
    with mp.Pool(procs) as pool:
        return pool.map(fn, aufgaben, chunksize=chunk)


def zelle_statistik(je_seed: list[dict], mit_haelften: bool = False) -> dict:
    """Mittel und Standardfehler von V_G, V_S, V_Z, V_SZ, W über die Zufalls-Seeds (je Seed ein Dict aus `dkg_experiment.w_je_frist`), Klasse von W."""
    out = {"n_seeds": len(je_seed)}
    for feld in ("V_G", "V_S", "V_Z", "V_SZ", "W"):
        m, se = EV.mittel_se([z[feld] for z in je_seed])
        out[feld] = m
        out["se_" + feld] = se
    out["klasse"] = EV.klasse_w(out["W"], out["se_W"])
    if mit_haelften:
        h = len(je_seed) // 2
        out["W_h1"] = EV.mittel_se([z["W"] for z in je_seed[:h]])[0]
        out["W_h2"] = EV.mittel_se([z["W"] for z in je_seed[h:]])[0]
    return out


# ---- Kommandozeile ---------------------------------------------------------------------------------------------------------------------------


def cli(beschreibung: str, teile: dict, praefix: str = "") -> int:
    """`teile`: Name -> Funktion(procs) -> dict. Name der Datei = `data\\<Name>.json`. Rückgabe: 0 gut, 1 bei Abweichung im Modus --check."""
    ap = argparse.ArgumentParser(description=beschreibung)
    ap.add_argument("--teil", action="append", help="Teil(e) rechnen; ohne Angabe alle. Mit --list werden sie angezeigt")
    ap.add_argument("--check", action="store_true", help="neu rechnen und bitgleich mit der gespeicherten JSON vergleichen (schreibt nichts)")
    ap.add_argument("--procs", type=int, default=2, help="Zahl der Rechenprozesse (Standard 2, höchstens 2 erlaubt)")
    ap.add_argument("--list", action="store_true", help="Teile auflisten")
    args = ap.parse_args()
    if args.list:
        for name in teile:
            print(name)
        return 0
    procs = max(1, min(2, args.procs))
    namen = args.teil or list(teile)
    unbekannt = [n for n in namen if n not in teile]
    if unbekannt:
        print("unbekannter Teil: %s (gültig: %s)" % (unbekannt, list(teile)))
        return 2
    status = 0
    for name in namen:
        t0 = time.time()
        daten = teile[name](procs)
        dauer = time.time() - t0
        if args.check:
            diff = unterschiede(praefix + name, daten)
            if diff:
                status = 1
                print("PRÜFUNG %s: ABWEICHUNG (%.0f s): %s" % (name, dauer, "; ".join(diff)))
            else:
                print("PRÜFUNG %s: bitgleich (%d Schlüssel, %.0f s)" % (name, len(daten), dauer))
        else:
            p = schreibe(praefix + name, daten)
            print("%s: %d Schlüssel, %.0f s, geschrieben: %s" % (name, len(daten), dauer, p.name))
        sys.stdout.flush()
    return status
