"""Orakel 1: Lindley-Rekursion (Plan P4 Abschnitt 6, K2).

ORAKEL: Bei unbegrenzter Rutsche (q = unendlich) ist jede Rutsche eine Warteschlange mit einem Bediener (der Räumer), FIFO in der Reihenfolge der Entnahme; die Verladezeit
des n-ten Pakets ist max(Entnahme, Ende des Vorgängers) + Räumzeit n. Das ist die Lindley-Rekursion und braucht weder Ring-Zeitschritt noch Rutschenplatz.
UNABHÄNGIGKEIT: `dkg_vorgaenger.v0_lauf` bildet die Entnahmezeit eines Pakets aus Freigabezeit je Tray (nicht aus dem Ring-Zeitschritt) und rechnet die Räumung als Rekursion;
beide Seiten teilen nur die Eingaben (Ankünfte, Rutschen, Räumzeitfolgen), nicht den Rechenweg.
GRENZE: gilt nur für q unendlich. Bei endlichem q muss die Rekursion abweichen (Negativkontrolle): hier ist der Verpasser-Mechanismus der Unterschied."""

from dataclasses import replace

import dkg_algorithm as A
import dkg_constants as C
import dkg_scenario as S
import dkg_vorgaenger as V0
from hilfe import konfigurationen


def test_lindley_stimmt_in_mindestens_200_konfigurationen():
    n = 0
    for konfig, seed in konfigurationen(210, 20261223, p=900, q_liste=("inf",)):
        par = S.parameter(konfig)
        E = S.eingaben(konfig, seed)
        res = A.lauf(E, par, konfig.p + 300, bis_leer=True, kappe=konfig.p + C.KAPPE_NACH_P)
        assert res["leer"], (konfig, seed)
        assert res["loaded"] == V0.v0_lauf(E, par), (konfig, seed)
        assert sum(res["miss"]) == 0                              # ohne Rutschenbegrenzung gibt es keine Verpasser
        n += 1
    assert n >= 200


def test_negativkontrolle_endliches_q_weicht_ab():
    """Gleiche Konfigurationen mit q = 1 und q = 2 bei hoher Last: die Rekursion weicht in mindestens 90 % ab (Vormessung 199 von 200)."""
    abweichend = gesamt = 0
    for i, (konfig, seed) in enumerate(konfigurationen(100, 20261224, p=900, q_liste=("inf",))):
        for q in (1, 2):
            k2 = replace(konfig, q=q, rho=0.85 if konfig.n is None else konfig.rho, k=max(konfig.k, 2))
            par = S.parameter(k2)
            E = S.eingaben(k2, seed)
            res = A.lauf(E, par, k2.p + 300, bis_leer=True, kappe=k2.p + C.KAPPE_NACH_P)
            gesamt += 1
            abweichend += res["loaded"] != V0.v0_lauf(E, par)
    assert gesamt >= 200 and abweichend >= 0.9 * gesamt, (abweichend, gesamt)


def test_lindley_handbeispiel_ring_winzinstanz():
    """Ring L = 6, Rutschen bei 2 und 5, Räumzeit 3, N = 8 (Handbeispiel Teil B) mit q unendlich: Ring und Rekursion geben dieselben Verladezeiten."""
    par = {"L": 6, "C": 2, "k": 1, "g": 1, "q": 10 ** 9, "cpos": [2, 5], "spos": [0]}
    E = {"arr": [0] * 8, "chute": [0, 1, 0, 1, 0, 1, 0, 1], "svc": [[3] * 4, [3] * 4]}
    res = A.lauf(E, par, 100, bis_leer=True, kappe=1000)
    assert res["loaded"] == V0.v0_lauf(E, par)
