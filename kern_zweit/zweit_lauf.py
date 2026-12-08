"""Rechnet alle Konfigurationen aus kern_abgleich_konfigs.json und schreibt zweit_ergebnis.json."""

import json
import os
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)

from zweit_kern import simuliere, zusammenfassung  # noqa: E402


def main():
    with open(os.path.join(HIER, "..", "kern_abgleich_konfigs.json"), encoding="utf-8") as f:
        eintraege = json.load(f)
    out = []
    t0 = time.time()
    for e in eintraege:
        erg = simuliere(e["konfig"], e["zufalls_seed"])
        z = zusammenfassung(erg)
        z["id"] = e["id"]
        out.append(z)
    with open(os.path.join(HIER, "zweit_ergebnis.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(len(out), "Konfigurationen,", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
