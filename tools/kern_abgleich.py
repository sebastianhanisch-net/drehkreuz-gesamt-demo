"""Werkzeug des Kerns: Prüfsummen der Kerndateien und der Abgleich für eine zweite Umsetzung.

    python tools/kern_abgleich.py summen     schreibt tests/kern_pruefsummen.json (Kerndateien, Kopie des Takts, Vorlagenteil des Zufallsgenerators)
    python tools/kern_abgleich.py erzeugen   schreibt kern_abgleich_konfigs.json und kern_abgleich_erwartet.json (nur aus dem Kern dieser Demo)
    python tools/kern_abgleich.py pruefen    vergleicht den Kern mit den beiden Dateien (Ausgabe: Zahl der Abweichungen)

Die Konfigurationen decken alle Bausteine ab (Regeln G, K, Z, P, L; Zählgrenzen; Spitze an und aus; q = 1, 2, 3, 4, unendlich; Räumzeit geometrisch und konstant; k und g;
Lauf bis zur Leerung und bis zu einem Tick; Messfenster; ρ- und N-Modus). Zufalls-Seeds liegen bei 7000 bis 7239, nicht im Bereich 11400 bis 11499 der Messreihen.
Prüfsummen eines Feldes: SHA-256 der Dezimaldarstellung, Zahlen mit "," getrennt, Rutschen mit ";" getrennt (Einzelheiten in KERN.md, Abschnitt 11)."""

import hashlib
import json
import sys
from pathlib import Path

DEMO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DEMO))

import dkg_algorithm as A  # noqa: E402
import dkg_constants as C  # noqa: E402
import dkg_rng  # noqa: E402
import dkg_scenario as S  # noqa: E402

SUMMEN = DEMO / "tests" / "kern_pruefsummen.json"
KONFIGS = DEMO / "kern_abgleich_konfigs.json"
ERWARTET = DEMO / "kern_abgleich_erwartet.json"
KERN_DATEIEN = ("dkg_constants.py", "dkg_rng.py", "dkg_takt.py", "dkg_scenario.py", "dkg_algorithm.py")
QUELLE_TAKT = DEMO.parent / "terminalsimulation-planung" / "kern_simpy" / "ts_takt.py"
VORLAGE_RNG = DEMO.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
MARKE_RNG = "# ---- Ab hier: Zusatz der Demo"
N_KONFIGS = 240
SEED_ANFANG = 7000


def lf(pfad: Path) -> str:
    return pfad.read_bytes().decode("utf-8").replace("\r\n", "\n")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def vorlagenteil_rng() -> str:
    """Der Teil von dkg_rng.py vor der Zusatzmarke: unveränderte Vorlage."""
    text = lf(DEMO / "dkg_rng.py")
    return text[: text.index(MARKE_RNG)]


def summen() -> dict:
    out = {name: sha(lf(DEMO / name)) for name in KERN_DATEIEN}
    out["dkg_rng.py#vorlage"] = sha(vorlagenteil_rng())
    return out


# ---- Konfigurationen --------------------------------------------------------------------------------------------------------------------------

REGELN = ("G", "K", "Z", "P", "L")
QS = (1, 2, 3, 4, C.UNENDLICH)
SCHIEFEN_ABGLEICH = (0.0, 0.3, 0.5, 0.6, 0.9, 1.2)
SPITZEN = ((0.0, 0.2), (0.0, 0.2), (0.5, 0.2), (0.3, 0.05), (1.0, 0.5), (0.5, 1.0), (0.7, 0.1))        # (phi, w); phi 0: Spitze aus


def konfigurationen() -> list[dict]:
    rng = dkg_rng.SplitMix64(20261230)
    out = []
    for i in range(N_KONFIGS):
        regel, q = REGELN[i % 5], QS[(i // 5) % 5]
        phi, w = SPITZEN[rng.below(len(SPITZEN))]
        art = "det" if rng.below(4) == 0 else "geo"
        k = 1 + rng.below(6)
        g = 1 + rng.below(6)
        s = SCHIEFEN_ABGLEICH[rng.below(len(SCHIEFEN_ABGLEICH))]
        r = (24, 24, 8, 12, 40)[rng.below(5)]
        p = (600, 900, 1200, 1500, 2400)[rng.below(5)]
        d = {"rho": None, "n": None, "p": p, "q": q, "k": k, "g": g, "r": r, "art": art, "s": s, "regel": regel,
             "zaehlgrenze": C.ZAEHLGRENZE_G, "phi": phi, "w": w, "ende": None, "warm": 0}
        if regel == "G" and rng.below(3) == 0:
            d["zaehlgrenze"] = (4, 6)[rng.below(2)]
        modus = rng.below(6)
        if modus == 0:                                                      # feste Paketzahl
            d["n"] = (0, 1, 2, 7, 40, 150, 300)[rng.below(7)]
        else:
            d["rho"] = (0.3, 0.5, 0.65, 0.8, 0.9, 1.05, 1.3)[rng.below(7)]
        ende_modus = rng.below(4)
        if ende_modus == 1:                                                 # Lauf bis zu einem Tick (Frist)
            d["ende"] = p + (0, 100, 400, 1000)[rng.below(4)]
        elif ende_modus == 2:                                               # Messfenster (Durchsatz)
            d["ende"] = p
            d["warm"] = p // 4
        out.append({"id": i, "konfig": d, "zufalls_seed": SEED_ANFANG + i})
    return out


def hashfeld(werte) -> str:
    if werte and isinstance(werte[0], (list, tuple)):
        return sha(";".join(",".join(str(int(x)) for x in je) for je in werte))
    return sha(",".join(str(int(x)) for x in werte))


def erwartung(eintrag: dict) -> dict:
    konfig = S.Konfig.aus_dict(eintrag["konfig"])
    res = A.simuliere(konfig, eintrag["zufalls_seed"])
    E = res["E"]
    n = E["n"]
    return {
        "id": eintrag["id"], "n": n, "assign": E["assign"],
        "hash": {"arr": hashfeld(E["arr"]), "zd": hashfeld(E["zd"]), "chute": hashfeld(E["chute"]), "svc": hashfeld(E["svc"]),
                 "ind": hashfeld(res["ind"]), "disc": hashfeld(res["disc"]), "loaded": hashfeld(res["loaded"]), "miss": hashfeld(res["miss"]),
                 "stat": hashfeld(res["stat"])},
        "zaehler": {"fenster": res["fenster"], "summe_n": res["summe_n"], "t_ende": res["t_ende"], "leer": res["leer"], "in_ring": res["in_ring"],
                    "queue": res["queue"], "n_rutsche": res["n_rutsche"], "insys": res["insys"]},
        "erste": [[E["arr"][i], E["chute"][i], res["ind"][i], res["disc"][i], res["loaded"][i], res["miss"][i], res["stat"][i]] for i in range(min(n, 5))],
    }


def schreibe(pfad: Path, daten) -> None:
    pfad.write_bytes((json.dumps(daten, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))


def main(argv: list[str]) -> int:
    befehl = argv[1] if len(argv) > 1 else "pruefen"
    if befehl == "summen":
        schreibe(SUMMEN, summen())
        print("Prüfsummen geschrieben:", SUMMEN)
    elif befehl == "erzeugen":
        konfigs = konfigurationen()
        schreibe(KONFIGS, konfigs)
        schreibe(ERWARTET, [erwartung(e) for e in konfigs])
        print("%d Konfigurationen und Erwartungen geschrieben" % len(konfigs))
    elif befehl == "pruefen":
        konfigs = json.loads(KONFIGS.read_text(encoding="utf-8"))
        erwartet = json.loads(ERWARTET.read_text(encoding="utf-8"))
        abw = [e["id"] for e, soll in zip(konfigs, erwartet) if erwartung(e) != soll]
        print("%d von %d Konfigurationen weichen ab" % (len(abw), len(konfigs)), abw[:10])
        return 1 if abw else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
