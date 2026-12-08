"""Abschaltprüfung: „Baustein aus = Vorgänger bitgleich“ über alle Schalterstellungen, je Prüfart getrennt gezählt, mit Negativkontrollen je Baustein.

Bausteine: Rutschenbegrenzung (q unendlich = aus), Spitze (phi = 0 = aus), Zuordnung (Regel G = „aus“, andere Regeln ändern nur die Rutsche je Ziel).
40 Schalterstellungen: Spitze an/aus x Regel G, K, Z, P x q in 1, 2, 3, 4, unendlich. Prüfarten:
  T   zweite Umsetzung auf dem kopierten Kern-Takt (dkg_ring_takt): Eingabe, Entnahme, Verladung, Verpasser, Stelle bitgleich (alle 40 Zellen)
  Pr  Protokollprüfer aus den Zeitstempeln (dkg_pruefer): kein Fund; jeder dritte Lauf bis zur Leerung, mit Little-Identität (alle 40 Zellen)
  V   Vorgänger Lindley-Rekursion (dkg_vorgaenger), nur q unendlich: Verladezeit je Paket bitgleich, bis zur Leerung (8 Zellen)
  S   Spitze aus: phi = 0 gibt bei jeder Breite w dieselben Ankünfte und denselben Lauf (alle fünf Felder); Spitze an ändert nur die Ankünfte (alle 40 Zellen)
  Z   Stromtrennung der Zuordnung: Ankünfte, Ziele und Räumzeitfolgen sind über die Regeln G, K, Z, P, L gleich; Rutsche = Zuordnung[Ziel] (alle 40 Zellen)
Negativkontrollen: (i) q endlich gegen den q-blinden Vorgänger, (ii) Spitze an gegen Spitze aus, (iii) andere Regel gegen die gewählte: der Lauf muss sich unterscheiden.
Nur Spitze aus (S) und Zuordnung (Z) sind Selbstvergleiche im selben Code; gegen einen echten Vorgänger gemessen ist nur q."""

import hashlib
import json
from dataclasses import replace

import dkg_algorithm as A
import dkg_constants as C
import dkg_pruefer as PR
import dkg_rng
import dkg_scenario as S
import dkg_vorgaenger as V0

FELDER = ("ind", "disc", "loaded", "miss", "stat")
REGELN = ("G", "K", "Z", "P")
QLISTE = (1, 2, 3, 4, "inf")
P_KLEIN = 1200
ARTEN = ("T", "Pr", "V", "S", "Z")


def zellen() -> list[tuple[bool, str, object]]:
    return [(sp, rg, q) for sp in (False, True) for rg in REGELN for q in QLISTE]


def hash_(x) -> str:
    return hashlib.sha256(json.dumps(x).encode()).hexdigest()


def zufalls_konfig(rng: dkg_rng.SplitMix64, spitze: bool, regel: str, q) -> tuple[S.Konfig, int]:
    """Eine zufällige Konfiguration der Zelle (alle Würfe aus dem Strom `rng`, deterministisch)."""
    def wahl(liste):
        return liste[rng.below(len(liste))]
    r = wahl((8, 16, 24, 32))
    rho = 0.4 + 0.9 * rng.random()                              # 0,4 bis 1,3: absichtlich auch Überlast
    konfig = S.Konfig(rho=None, n=max(10, int(rho * P_KLEIN * 12 / r + 0.5)), p=P_KLEIN, q=C.UNENDLICH if q == "inf" else q,
                      k=1 + rng.below(6), g=1 + rng.below(6), r=r, art=wahl(("geo", "det")), s=wahl(C.SCHIEFEN), regel=regel,
                      phi=wahl((0.3, 0.5, 0.6)) if spitze else 0.0, w=wahl((0.1, 0.2, 0.3)))
    return konfig, 1 + rng.below(10 ** 6)


def _felder_gleich(a: dict, b: dict) -> bool:
    return all(list(a[f]) == list(b[f]) for f in FELDER)


def abschaltpruefung(n_je_zelle: int = 6, zufalls_seed: int = 20261215, mit_takt: bool = True) -> dict:
    """Alle Prüfarten über alle 40 Zellen; Ergebnis: Konfigurationen, abgedeckte Zellen und Abweichungen je Prüfart, Negativkontrollen, Details."""
    import dkg_ring_takt as RT                                    # SimPy nur hier, nicht beim Import der Kernmodule
    rng = dkg_rng.SplitMix64(zufalls_seed)
    n = dict.fromkeys(ARTEN, 0)
    abw = dict.fromkeys(ARTEN, 0)
    abgedeckt = {a: set() for a in ARTEN}
    neg = {"q": [0, 0, 0], "spitze": [0, 0], "zuordnung": [0, 0]}      # Abweichungen, Konfigurationen, (q: ohne Verpasser)
    details = []
    for zi, (spitze, regel, q) in enumerate(zellen()):
        for j in range(n_je_zelle):
            konfig, seed = zufalls_konfig(rng, spitze, regel, q)
            par = S.parameter(konfig)
            ende = konfig.p + 300
            E = S.eingaben(konfig, seed)
            res = A.lauf(E, par, ende)
            ort = (spitze, regel, q, j)
            # T: zweite Umsetzung auf dem Kern-Takt
            if mit_takt:
                n["T"] += 1
                abgedeckt["T"].add((spitze, regel, q))
                if not _felder_gleich(res, RT.lauf_takt(E, par, ende)):
                    abw["T"] += 1
                    details.append(("T", ort))
            # Pr: Protokollprüfer (jeder dritte Lauf bis zur Leerung, sonst der Lauf bis zum Ende)
            res_leer = A.lauf(E, par, ende, bis_leer=True, kappe=konfig.p + C.KAPPE_NACH_P)
            n["Pr"] += 1
            abgedeckt["Pr"].add((spitze, regel, q))
            if PR.pruefe(E, par, res_leer if j % 3 == 0 else res):
                abw["Pr"] += 1
                details.append(("Pr", ort))
            # V: Vorgänger (nur q unendlich); Negativkontrolle (i) bei endlichem q
            v0 = V0.v0_lauf(E, par)
            if q == "inf":
                n["V"] += 1
                abgedeckt["V"].add((spitze, regel, q))
                if res_leer["loaded"] != v0 or not res_leer["leer"]:
                    abw["V"] += 1
                    details.append(("V", ort))
            else:
                neg["q"][1] += 1
                neg["q"][0] += res_leer["loaded"] != v0
                neg["q"][2] += sum(res_leer["miss"]) == 0
            # S: Spitze aus / an
            n["S"] += 1
            abgedeckt["S"].add((spitze, regel, q))
            if not spitze:
                anders = S.eingaben(replace(konfig, w=0.3 if konfig.w != 0.3 else 0.1), seed)
                if anders["arr"] != E["arr"] or not _felder_gleich(A.lauf(anders, par, ende), res):
                    abw["S"] += 1
                    details.append(("S", ort))
            else:
                aus = S.eingaben(replace(konfig, phi=0.0), seed)
                if aus["zd"] != E["zd"] or aus["chute"] != E["chute"] or aus["svc"] != E["svc"] or any(b < a for a, b in zip(E["arr"], E["arr"][1:])):
                    abw["S"] += 1
                    details.append(("S", ort))
                neg["spitze"][1] += 1
                neg["spitze"][0] += A.lauf(aus, par, ende)["loaded"] != res["loaded"]
            # Z: Stromtrennung der Zuordnung
            n["Z"] += 1
            abgedeckt["Z"].add((spitze, regel, q))
            kopf = None
            schlecht = False
            for rg2 in REGELN + ("L",):
                E2 = S.eingaben(replace(konfig, regel=rg2), seed)
                n_max = E2["n"]
                vollst = hash_([S.raeumzeiten(seed, c, konfig.r, konfig.art, n_max) for c in range(C.N_RUTSCHEN)])
                vorne = all(E2["svc"][c] == S.raeumzeiten(seed, c, konfig.r, konfig.art, n_max)[:len(E2["svc"][c])] for c in range(C.N_RUTSCHEN))
                sig = (hash_(E2["arr"]), hash_(E2["zd"]), vollst)
                if kopf is None:
                    kopf = sig
                schlecht |= sig != kopf or not vorne or E2["chute"] != [E2["assign"][d] for d in E2["zd"]]
            if schlecht:
                abw["Z"] += 1
                details.append(("Z", ort))
            alt = "Z" if regel != "Z" else "G"
            r3 = A.lauf(S.eingaben(replace(konfig, regel=alt), seed), par, ende)
            neg["zuordnung"][1] += 1
            neg["zuordnung"][0] += r3["loaded"] != res["loaded"]
    return {"konfigurationen": dict(n), "zellen": {a: len(abgedeckt[a]) for a in ARTEN}, "abweichungen": dict(abw), "negativ": neg, "details": details,
            "gesamt_konfigurationen": 40 * n_je_zelle}
