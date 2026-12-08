"""Laufzeit (K11): ein Lauf mit P = 20 000, ρ 0,75 (rund 5 000 Pakete) in reinem Python.

Erwartung der Hypothesen: unter 0,35 s auf der Entwicklungsmaschine. Der Test selbst prüft nur eine grobe Obergrenze (2 s), damit eine langsame Maschine ihn nicht kippt;
die gemessene Zeit steht in BAUSTAND.md. Die Paketzahl wird mitgeprüft (die Erwartung des Plans von etwa 1 500 Paketen stimmte nicht)."""

import time

import dkg_algorithm as A
import dkg_scenario as S


def test_lauf_dauert_nicht_lange():
    konfig = S.Konfig(rho=0.75, p=20000, q=2, k=4, g=4, regel="Z", phi=0.5, w=0.2, ende=20300)
    A.simuliere(konfig, 9001)                                  # Zwischenspeicher der Gewichte und der Zuordnung füllen
    beste = float("inf")
    for seed in (9002, 9003, 9004):
        t = time.perf_counter()
        res = A.simuliere(konfig, seed)
        beste = min(beste, time.perf_counter() - t)
    assert 4000 <= res["n"] <= 6000
    assert beste < 2.0, beste
