"""Zufallsgenerator und Verteilungen (K5): Mittel innerhalb von 4 Standardfehlern, feste Referenzwerte der Folge (plattformgleich, nur ganzzahlige Rechnung)."""

import math

import dkg_rng
import dkg_scenario as S


def test_random_hat_mittel_ein_halb():
    rng = dkg_rng.strom(4401, 1, 0)
    x = [rng.random() for _ in range(200000)]
    m = math.fsum(x) / len(x)
    se = math.sqrt(1 / 12 / len(x))
    assert abs(m - 0.5) < 4 * se and all(0 <= v < 1 for v in x)


def test_geometrische_raeumzeit_hat_mittel_r():
    for r in (1, 8, 24):
        werte = S.raeumzeiten(4402, 0, r, "geo", 20000)
        m = math.fsum(werte) / len(werte)
        sd = math.sqrt(r * (r - 1)) if r > 1 else 0.0           # Varianz der geometrischen Verteilung mit Mittel r: r (r - 1)
        assert abs(m - r) <= 4 * sd / math.sqrt(len(werte)) + 1e-12 and min(werte) >= 1
    assert set(S.raeumzeiten(4402, 0, 1, "geo", 50)) == {1}


def test_zielhaeufigkeiten_folgen_den_gewichten():
    n = 36000
    zd = S.ziele(4403, n, 0.5)
    w = S.gewichte(0.5)
    summe = sum(w)
    for d in (0, 1, 5, 35):
        p = w[d] / summe
        z = sum(1 for x in zd if x == d)
        assert abs(z - n * p) < 4 * math.sqrt(n * p * (1 - p))


def test_gewichte_ganzzahlig_und_bekannt():
    assert S.gewichte(0.0) == (10 ** 9,) * 36
    w = S.gewichte(1.0)
    assert w[0] == 10 ** 9 and w[1] == 500000000 and w[2] == 333333333 and w[3] == 250000000      # 10^9 / (d + 1), nächste ganze Zahl
    assert S.gewichte(0.5)[:3] == (1000000000, 707106781, 577350269)


def test_splitmix64_bekannte_folge():
    """Referenzfolge von SplitMix64 mit Anfangszustand 0 (bekannte Testwerte: 0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4)."""
    rng = dkg_rng.SplitMix64(0)
    assert rng.next_u64() == 0xE220A8397B1DCDAF and rng.next_u64() == 0x6E789E6AA1B965F4
