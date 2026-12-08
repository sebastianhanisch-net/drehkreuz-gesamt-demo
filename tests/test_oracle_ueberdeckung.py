"""Orakel 3: Überdeckungsanteil über Mengenrechnung (Plan P4 Abschnitt 6).

ORAKEL: Sind A und B die Mengen der Pakete, die durch Spitze allein bzw. Zuordnung allein verspätet sind, und ist die gemeinsame Verspätung A ∪ B (reine Überdeckung ohne
neue Verluste), dann ist W = |A ∪ B| - |A| - |B| = -|A ∩ B| und der Überdeckungsanteil -W / min(|A|, |B|) = |A ∩ B| / min(|A|, |B|). Das ist eine Zählung von Mengen
und braucht die Funktion `ueberdeckung` nicht; sie wird gegen diese Mengenzählung gemessen (Brüche, also exakt).
UNABHÄNGIGKEIT: Mengenoperationen von Python gegen die Formel in `dkg_evaluation`.
GRENZE: gilt für die Struktur „nur Überdeckung“; Wechselwirkungen mit neuen gemeinsamen Verlusten (W > 0) sind hier nicht abgedeckt, das ist die Fluid-Rechnung (test_oracle_fluid)."""

from fractions import Fraction as Fr

import dkg_evaluation as EV
import dkg_rng


def test_ueberdeckung_gegen_mengenzaehlung():
    rng = dkg_rng.SplitMix64(20261225)
    n = 0
    for _ in range(400):
        gesamt = 1000
        a = {i for i in range(gesamt) if rng.below(100) < 1 + rng.below(30)}
        b = {i for i in range(gesamt) if rng.below(100) < 1 + rng.below(30)}
        if rng.below(3) == 0:
            b = set(list(a)[: len(a) // 2]) | set(list(b)[: len(b) // 3])               # absichtlich stark überlappend
        if rng.below(5) == 0:
            b = set(a)                                                                   # Minimum-Struktur: dieselbe Menge
        if not a or not b:
            continue
        pp = lambda x: Fr(100 * len(x), gesamt)                                          # noqa: E731  (Pp als Bruch)
        w = pp(a | b) - pp(a) - pp(b)
        assert w == -pp(a & b)
        e = EV.ueberdeckung(w, pp(a), pp(b))
        if min(pp(a), pp(b)) < 2:
            assert e["klasse"] == "Boden"
            continue
        lam = Fr(len(a & b), min(len(a), len(b)))
        assert e["lam"] == lam
        assert e["klasse"] == ("Minimum-nah" if lam > Fr(1, 2) else "Summe-nah" if lam < Fr(1, 2) else "offen")
        n += 1
    assert n >= 200


def test_extreme_strukturen():
    assert EV.ueberdeckung(Fr(0), Fr(10), Fr(10))["lam"] == 0                         # disjunkte Mengen: additiv
    assert EV.ueberdeckung(-Fr(10), Fr(10), Fr(10))["lam"] == 1                       # gleiche Mengen: Minimum
