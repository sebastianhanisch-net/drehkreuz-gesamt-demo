"""Orakel 2: Fluid-Rechnung ohne Ring und ohne Rutschenplatz (Plan P4 Abschnitt 6, K10).

ORAKEL: Je Rutsche gilt: bis zur Frist abgefertigt = min über t von (N_c F(t) + Rate (Frist - t)), höchstens N_c; der Rest ist verspätet. Das ist eine Rechnung auf Papier mit
den Anteilen der Rutschen (Summe der Zielgewichte) und der Ankunftsverteilung F; sie benutzt weder den Ring noch eine einzige Zufallszahl der Ankünfte.
UNABHÄNGIGKEIT: `dkg_fluid` greift nur auf die Zuordnung, die Gewichte und die Paketzahl zu; der Ring-Simulator, die Eingabestellen und die Räumzeit-Ströme kommen nicht vor.
GRENZE: q unendlich (der Fluid-Rechnung fehlt der Rutschenplatz) und mittlere Last: die Abweichung gilt nur für die geprüften ρ (0,55; 0,75; 0,95), Variante V1,
Frist δ = 400, Zufalls-Seeds 4021 bis 4040. Zwei Fassungen (Brüche, Gleitkomma) müssen auf den Daten des Handbeispiels dieselben Zahlen geben."""

from fractions import Fraction as Fr

import pytest

import dkg_constants as C
import dkg_experiment as X
import dkg_fluid as F
import dkg_scenario as S

SEEDS = range(4021, 4041)


def klasse(w):
    return 1 if w >= 1.0 else -1 if w <= -1.0 else 0


def test_fluid_gegen_simulation_drei_punkte():
    stimmt = 0
    for rho in (0.55, 0.75, 0.95):
        konfig = S.Konfig(rho=rho, p=C.P_FENSTER, q=C.UNENDLICH, k=4, g=4, regel="Z", phi=0.5, w=0.2, s=0.5)
        sim = X.w_ueber_seeds(konfig, SEEDS, X.fristen_sammel([400]))[0]
        fluid = sum(F.w_fluid(rho, sd, 400)[0] for sd in SEEDS) / len(SEEDS)
        assert abs(fluid - sim["W"]) <= 1.0, (rho, fluid, sim["W"])
        stimmt += klasse(fluid) == klasse(sim["W"])
    assert stimmt >= 2


def test_bruch_und_gleitkomma_auf_den_handdaten_gleich():
    """Handbeispiel Teil A (P = 100, Fenster [40, 60), Rate 1/4, Frist 120): Brüche exakt, Gleitkomma bis 1e-12 in Pp."""
    mu, frist, p = Fr(1, 4), 120, 100
    anteile = {"G": (Fr(1, 2), Fr(1, 2)), "Z": (Fr(3, 4), Fr(1, 4))}
    for n in (40, 60):
        for art, sp in (("G", False), ("G", True), ("Z", False), ("Z", True)):
            _, v_bruch = F.fluid_spaet_bruch(n, anteile[art], sp, p, 40, 60, Fr(1, 2), mu, frist)
            v_float = F.fluid_v(n, [float(x) for x in anteile[art]], sp, delta=20, phi=0.5, w=0.2, p=p, r=4, verzoegerung=0)
            assert abs(v_float - 100 * float(v_bruch)) < 1e-12, (n, art, sp)


def test_fluid_bruch_stimmt_in_zahlen():
    mu, frist, p = Fr(1, 4), 120, 100
    w, v, _ = F.w_bruch(40, (Fr(1, 2),) * 2, (Fr(3, 4), Fr(1, 4)), p, 40, 60, Fr(1, 2), mu, frist)
    assert w == Fr(1, 10) and v["SZ"] == Fr(1, 10) and v["G"] == v["S"] == v["Z"] == 0


def test_negativkontrolle_ohne_zusammenspiel_kein_w():
    """Gleichmäßige Anteile in der Regel wie im Bezug: Zuordnungsunterschied null, also W = 0 (Fluid)."""
    w, vs, vz, vsz = F.w_fluid(0.95, 4021, 400, regel="G", bezug="G")
    assert w == 0 and vz == 0 and vsz == vs


@pytest.mark.parametrize("rho", [0.3, 0.55])
def test_fluid_ohne_last_keine_verspaetung(rho):
    w, vs, vz, vsz = F.w_fluid(rho, 4021, 400)
    assert abs(w) < 1e-9 and vs == vz == vsz == 0


def test_fluid_schaltet_spitze_ab_mit_phi_null():
    n = S.paketzahl(0.95, C.P_FENSTER, C.R_MITTEL, 0.5)
    anteile = F.anteile_je_rutsche(S.zuordnung("G", S.gewichte(0.5)), S.gewichte(0.5))
    assert F.fluid_v(n, anteile, True, 400, phi=0.0) == F.fluid_v(n, anteile, False, 400, phi=0.0)
