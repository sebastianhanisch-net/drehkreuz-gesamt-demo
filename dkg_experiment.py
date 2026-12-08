"""Experimente über dem Ring-Simulator: die Vier-Zellen-Rechnung für W (Spitze mal Zuordnung), Fristen, Bezug der Zuordnung, Durchsatz in Überlast.

Eine Zelle ist ein Lauf mit denselben Zufallsströmen: gleichmäßig (F) oder mit Spitze (S), Zuordnung Bezug (G oder L) oder Regel (Z, K, ...). Die Ströme hängen nur vom
Zufalls-Seed ab, nicht von Zuordnung, Spitze oder q (Stromtrennung); die Paketzahl N wird aus dem Bezug G mit Zählgrenze 3 bestimmt und bleibt für alle Zellen gleich."""

import math
from dataclasses import replace

import dkg_algorithm as A
import dkg_constants as C
import dkg_evaluation as EV
import dkg_scenario as S

ZELLEN = ("F|Bezug", "S|Bezug", "F|Regel", "S|Regel")


def fristen_sammel(deltas) -> tuple:
    return tuple(("s", int(d)) for d in deltas)


def fristen_paket(taus) -> tuple:
    return tuple(("t", int(t)) for t in taus)


def zaehle_spaet(res: dict, fristen) -> list[int]:
    """Verspätete Pakete je Frist; ("s", delta) ist die Sammelfrist D = p + delta, ("t", tau) die paketbezogene Frist."""
    p = res["konfig"].p
    return [EV.spaet_sammel(res, p + wert) if art == "s" else EV.spaet_paket(res, wert) for art, wert in fristen]


def lauf_zelle(konfig: S.Konfig, zufalls_seed: int, fristen) -> tuple[list[int], int]:
    """Ein Lauf der Zelle; Horizont: bis p + größtes delta + 1 (nur Sammelfristen) oder bis zur Leerung (sobald eine paketbezogene Frist dabei ist)."""
    if any(art == "t" for art, _ in fristen):
        k = replace(konfig, ende=None)
    else:
        k = replace(konfig, ende=konfig.p + max(wert for _, wert in fristen) + 1)
    res = A.simuliere(k, zufalls_seed)
    return zaehle_spaet(res, fristen), res["n"]


def vier_zellen(konfig: S.Konfig, zufalls_seed: int, fristen, bezug: str = "G", regel: str = "Z") -> dict:
    """Die vier Zellen für einen Zufalls-Seed: Zahl der verspäteten Pakete je Frist und Zelle (Schlüssel F|bezug, S|bezug, F|regel, S|regel) und n.

    `konfig` enthält die Spitze (phi, w); die Zellen F setzen phi auf 0. Die Zuordnung der Zellen kommt aus `bezug` bzw. `regel` mit der Zählgrenze aus `konfig`."""
    n = S.paketzahl_von(konfig)
    basis = replace(konfig, n=n, rho=None)
    zellen = {}
    for name, (zelle_regel, spitze) in (("F|%s" % bezug, (bezug, False)), ("S|%s" % bezug, (bezug, True)),
                                        ("F|%s" % regel, (regel, False)), ("S|%s" % regel, (regel, True))):
        k = replace(basis, regel=zelle_regel, phi=basis.phi if spitze else 0.0)
        zellen[name], n_zelle = lauf_zelle(k, zufalls_seed, fristen)
        assert n_zelle == n
    zellen["n"] = n
    return zellen


def w_je_frist(zellen: dict, bezug: str = "G", regel: str = "Z") -> list[dict]:
    """Aus den Zählungen einer Zufalls-Seed-Zeile: je Frist V_S, V_Z, V_SZ, W in Pp (V_X relativ zur Zelle F|bezug) und V der Zelle F|bezug.
    W wird aus ganzzahligen Zählungen gebildet (c_SZ - c_S - c_Z + c_G) und erst dann in Pp umgerechnet."""
    n = zellen["n"]
    out = []
    for i in range(len(zellen["F|%s" % bezug])):
        g, s_, z, sz = (zellen[k][i] for k in ("F|%s" % bezug, "S|%s" % bezug, "F|%s" % regel, "S|%s" % regel))
        out.append({"V_G": EV.anteil_pp(g, n), "V_S": EV.anteil_pp(s_ - g, n), "V_Z": EV.anteil_pp(z - g, n), "V_SZ": EV.anteil_pp(sz - g, n),
                    "W": EV.anteil_pp(sz - s_ - z + g, n)})
    return out


def w_ueber_seeds(konfig: S.Konfig, seeds, fristen, bezug: str = "G", regel: str = "Z") -> list[dict]:
    """Je Frist: Mittel und Standardfehler von W und der Verluste über die Zufalls-Seeds, mit Signifikanz und Zahl der Zufalls-Seeds."""
    zeilen = [w_je_frist(vier_zellen(konfig, sd, fristen, bezug, regel), bezug, regel) for sd in seeds]
    out = []
    for i in range(len(fristen)):
        eintrag = {"n_seeds": len(zeilen), "frist": fristen[i]}
        for feld in ("V_G", "V_S", "V_Z", "V_SZ", "W"):
            m, se = EV.mittel_se([z[i][feld] for z in zeilen])
            eintrag[feld] = m
            eintrag["se_" + feld] = se
        eintrag["sig"] = EV.signifikant(eintrag["W"], eintrag["se_W"])
        out.append(eintrag)
    return out


# ---- Durchsatz in Überlast (Faktoren E: Eingabe verengt, Z: Zuordnung) ---------------------------------------------------------------------------


def offene_konfig(rho_nom: float, t: int, r: int, q: int, s: float, k: int, g: int, regel: str, art: str = "geo", warm: int = 4000) -> S.Konfig:
    """Offener Lauf über t Ticks mit fester Paketzahl N = floor(rho_nom * 12 / r * t + 0,5) (N-Modus statt Poisson-Zahl), Messfenster ab `warm`."""
    n = int(math.floor(rho_nom * C.N_RUTSCHEN / r * t + 0.5))
    return S.Konfig(rho=None, n=n, p=t, q=q, k=k, g=g, r=r, art=art, s=s, regel=regel, phi=0.0, ende=t, warm=warm)


def durchsatz_zelle(konfig: S.Konfig, zufalls_seed: int) -> float:
    res = A.simuliere(konfig, zufalls_seed)
    return EV.durchsatz(res, konfig.warm, konfig.ende)
