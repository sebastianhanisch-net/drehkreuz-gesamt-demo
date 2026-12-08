"""Stromtrennung (Plan P4 Abschnitt 8): jeder Baustein hat seinen eigenen Zufallsstrom je (Zufalls-Seed, Zweck, Nummer).

Die Spitze ändert nur die Ankunftszeiten, die Zuordnung nur die Rutsche je Ziel, q, k und g keine Eingabe. Die Räumzeitfolge je (Zufalls-Seed, Rutsche) ist ein Anfangsstück:
sie hängt nicht davon ab, wie viele Werte gebraucht werden und welche Regel gilt. Die Ströme selbst: verschiedene Tripel geben verschiedene Folgen (K5, K6)."""

import hashlib
import json
from dataclasses import replace

import dkg_constants as C
import dkg_rng
import dkg_scenario as S
from hilfe import konfigurationen


def h(x):
    return hashlib.sha256(json.dumps(x).encode()).hexdigest()


def test_spitze_aendert_nur_die_ankuenfte():
    for konfig, seed in konfigurationen(60, 20261218):
        aus = S.eingaben(replace(konfig, phi=0.0), seed)
        an = S.eingaben(replace(konfig, phi=0.5), seed)
        assert aus["zd"] == an["zd"] and aus["chute"] == an["chute"] and aus["svc"] == an["svc"] and aus["assign"] == an["assign"]
        assert an["arr"] == sorted(an["arr"])
        assert aus["arr"] != an["arr"] or konfig.n is not None and konfig.n < 5


def test_zuordnung_aendert_nur_die_rutsche_je_ziel():
    for konfig, seed in konfigurationen(40, 20261219):
        sigs = set()
        for regel in ("G", "K", "Z", "P", "L"):
            E = S.eingaben(replace(konfig, regel=regel), seed)
            voll = [S.raeumzeiten(seed, c, konfig.r, konfig.art, E["n"]) for c in range(C.N_RUTSCHEN)]
            assert E["chute"] == [E["assign"][d] for d in E["zd"]]                                   # Rutsche = Zuordnung[Ziel]
            assert all(E["svc"][c] == voll[c][:len(E["svc"][c])] for c in range(C.N_RUTSCHEN))         # Anfangsstück der Räumzeitfolge
            sigs.add((h(E["arr"]), h(E["zd"]), h(voll)))
        assert len(sigs) == 1                                                                         # Ankünfte, Ziele, Räumzeiten gleich über alle Regeln


def test_q_k_g_aendern_keine_eingabe():
    for konfig, seed in konfigurationen(30, 20261220):
        ref = S.eingaben(konfig, seed)
        for q, k, g in ((1, 1, 1), (4, 6, 6), (C.UNENDLICH, 2, 3)):
            assert S.eingaben(replace(konfig, q=q, k=k, g=g), seed) == ref


def test_raeumzeitfolge_ist_ein_anfangsstueck():
    lang = S.raeumzeiten(4301, 5, 24, "geo", 500)
    for n in (0, 1, 7, 100, 499):
        assert S.raeumzeiten(4301, 5, 24, "geo", n) == lang[:n]
    assert S.raeumzeiten(4301, 5, 24, "geo", 500) == lang                  # auch nach dem Zwischenspeicher dieselbe Folge
    S._RAEUM.clear()
    assert S.raeumzeiten(4301, 5, 24, "geo", 500) == lang                  # und ohne ihn


def test_raeumzeit_je_rutsche_und_zufalls_seed_verschieden():
    folgen = {(s, c): tuple(S.raeumzeiten(s, c, 24, "geo", 40)) for s in (1, 2, 3) for c in range(12)}
    assert len(set(folgen.values())) == len(folgen)


def test_strom_tripel_geben_verschiedene_erste_werte():
    """K5: mindestens 10 000 Paare verschiedener Tripel, keine Gleichheit des ersten 64-Bit-Werts."""
    erste = {}
    for seed in range(11400, 11420):
        for zweck in range(1, 6):
            for nr in range(0, 100):
                erste.setdefault(dkg_rng.strom(seed, zweck, nr).next_u64(), []).append((seed, zweck, nr))
    anzahl = sum(len(v) for v in erste.values())
    assert anzahl == 20 * 5 * 100 and len(erste) == anzahl                  # 10 000 Tripel, jedes mit eigenem ersten Wert (49 995 000 Paare ohne Gleichheit)


def test_strom_ist_reproduzierbar_und_vertauschung_wirkt():
    a = [dkg_rng.strom(7, 3, 2).next_u64() for _ in range(3)]
    assert a == [dkg_rng.strom(7, 3, 2).next_u64() for _ in range(3)]
    assert dkg_rng.strom(7, 3, 2).next_u64() != dkg_rng.strom(7, 2, 3).next_u64()
    assert dkg_rng.strom(7, 3, 2).next_u64() != dkg_rng.strom(3, 7, 2).next_u64()


def test_ziele_unabhaengig_von_der_rutschenzahl_und_zuordnung():
    zd = S.ziele(4302, 400, 0.5)
    assert zd == S.ziele(4302, 400, 0.5)
    assert S.ziele(4302, 400, 0.5)[:100] == S.ziele(4302, 100, 0.5)               # Anfangsstück bei kleinerem n
