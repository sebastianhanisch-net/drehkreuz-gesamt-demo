"""Der Kern gegen den Simulator und die Zuordnungen der Vormessung (`lagersimulation-planung\vormessung\v2`, nur lokal vorhanden; die Tests überspringen sich sonst).

K1: derselbe Eingabesatz (Ankünfte, Rutschen, Räumzeitfolgen) in `hub_sim.lauf` und in `dkg_algorithm.lauf`: alle fünf Zeitstempelfelder und die Zähler bitgleich.
K7: Zuordnungstabellen G, K, P, L bitgleich zu `hub_sim.zuordnung` und `h6_lauf.lpt_ohne_zaehlgrenze` (mit den Gewichten der Vormessung); Z nur strukturell, weil der Zufallsgenerator
ein anderer ist. Das ist der einzige Test der Kante P2 -> P4 („Zuordnungstabellen gleich P2-Kern“), solange P2 nicht gebaut ist."""

import pytest
from hilfe import V2, konfigurationen, vormessung

import dkg_algorithm as A
import dkg_constants as C
import dkg_scenario as S

pytestmark = pytest.mark.skipif(not V2.is_dir(), reason="Vormessung nicht vorhanden")
FELDER = ("ind", "disc", "loaded", "miss", "stat")


def test_k1_kern_gleich_hub_sim_auf_300_konfigurationen():
    H = vormessung("hub_sim")
    zaehler = 0
    for konfig, seed in konfigurationen(300, 20261216):
        E = S.eingaben(konfig, seed)
        par = S.parameter(konfig)
        for modus in ("bis", "leer"):
            if modus == "bis":
                neu = A.lauf(E, par, konfig.p + 300)
                alt = H.lauf(E, par, konfig.p + 300)
            else:
                neu = A.lauf(E, par, 10 ** 6, bis_leer=True)
                alt = H.lauf(E, par, 10 ** 6, bis_leer=True, kappe=10 ** 6)
            for f in FELDER:
                assert neu[f] == alt[f], (f, konfig, seed, modus)
            assert (neu["summe_n"], neu["fenster"], neu["t_ende"], neu["leer"]) == (alt["summe_n"], alt["fenster"], alt["t_ende"], alt["leer"])
        zaehler += 1
    assert zaehler == 300


def test_k1_messfenster_zaehlt_wie_hub_sim():
    H = vormessung("hub_sim")
    for konfig, seed in konfigurationen(20, 20261217, p=3000):
        E = S.eingaben(konfig, seed)
        par = S.parameter(konfig)
        assert A.lauf(E, par, 2500, warm=600)["fenster"] == H.lauf(E, par, 2500, warm=600)["fenster"]


@pytest.mark.parametrize("s", C.SCHIEFEN)
def test_k7_zuordnungstabellen_gleich_vormessung(s):
    H = vormessung("hub_sim")
    w_alt = H.gewichte(s)
    for regel in ("G", "K", "P"):
        assert list(S.zuordnung(regel, list(w_alt))) == [int(x) for x in H.zuordnung(regel, w_alt)]    # dieselben Gleitkomma-Gewichte
        assert S.zuordnung(regel, S.gewichte(s)) == tuple(int(x) for x in H.zuordnung(regel, w_alt))   # ganzzahlige Gewichte des Baus: keine Fast-Gleichstände
    # L: LPT ohne Zählgrenze (h6_lauf.py ist ein Skript; die Funktion steht dort unverändert und wird hier nachgebaut)
    last = [0.0] * 12
    ref = [0] * 36
    for d in sorted(range(36), key=lambda d: (-w_alt[d], d)):
        c = min(range(12), key=lambda c: (last[c], c))
        ref[d] = c
        last[c] += w_alt[d]
    assert list(S.zuordnung("L", list(w_alt))) == ref
    assert S.zuordnung("L", S.gewichte(s)) == tuple(ref)


def test_k7_z_ist_strukturell_gleich_aber_nicht_derselbe_zufall():
    for seed in range(4201, 4231):
        z = S.zuordnung("Z", S.gewichte(0.5), seed)
        assert sorted(z) == sorted(d // 3 for d in range(36))          # je Rutsche genau drei Ziele
