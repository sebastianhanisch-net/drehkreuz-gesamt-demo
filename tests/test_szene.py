"""Szene der Draufsicht (`dkg_szene.py`): sie bildet nur das Protokoll eines Laufs ab und rechnet nichts Neues. Geprüft wird gegen den Lauf selbst, nicht gegen die Szene: jedes Paket des
Ausschnitts genau einmal, Reihenfolge der Ereignisse, Ort jedes Pakets zu jedem Tick, Füllstand höchstens q und gleich der Zählung aus den Zeitstempeln, Zähler gleich den Zählern des Laufs
und dem Prüfer, die Markierung „verspätet“ gleich der Frist-Definition des Kerns (und der Zählung der Messreihen), das Spitzenfenster gleich dem Profil der Ankünfte, die Zeitleiste gegen eine
direkte Zählung, gleiche Ankünfte, Ziele und Räumzeitströme bei zwei Ringen, Determinismus (Hash), Randfälle und dass die Szene nicht von der Länge des Laufs abhängt."""

import ast
import json
import re
from pathlib import Path

import pytest

import dkg_algorithm as A
import dkg_constants as C
import dkg_evaluation as EV
import dkg_experiment as X
import dkg_presets as PR
import dkg_pruefer as PRF
import dkg_scenario as S
import dkg_szene as Z

DEMO = Path(__file__).resolve().parent.parent
SEED = C.BAU_SEEDS[0]
VON, DAUER = 11900, 300                      # Ende der Spitze (Fenster 8000 bis 12000)
BIS = VON + DAUER
FRIST = ("s", C.DELTA_STANDARD)
D = C.P_FENSTER + C.DELTA_STANDARD
# Hash der kanonischen Textform der beiden Szenen (Ring 1: gute Zuordnung G mit Spitze, Ring 2: schlechte Zuordnung Z mit Spitze) von ρ 0,80, q 2, φ 0,5, w 0,2, Sammelfrist δ 400,
# Zufalls-Seed 11400, Ticks 11900 bis 12199 (SHA-256); nur Ganzzahlen und IEEE-Grundrechenarten im Kern, auf jeder Plattform derselbe Wert
HASH_REFERENZ = ("009689b81fd7d40de17d9d88bc0adf08c63afb31ceab220f6497ea08f4ed842b",
                 "77964d1ef5accff8fdf876cb500a73b23a8f8304c105267d628127b70c7aadf0")


def _res(regel="Z", mit=True, q=2, rho=0.80, seed=SEED, frist=FRIST, phi=0.5, w=0.2):
    return Z.lauf_zelle(rho, q, regel, mit, phi, w, seed, frist)


@pytest.fixture(scope="module")
def basis():
    res = _res()
    return res, Z.szene(res, VON, DAUER, FRIST, {"seed": SEED})


# ---------------------------------------------------------------- Pakete
def test_jedes_paket_des_ausschnitts_genau_einmal(basis):
    res, sz = basis
    soll = [i for i in range(len(res["ind"])) if res["arr"][i] < BIS and not (0 <= res["loaded"][i] < VON)]
    nummern = [p["nr"] for p in sz["pakete"]]
    assert nummern == soll and len(set(nummern)) == len(nummern) and len(nummern) > 1000
    assert sz["von"] == VON and sz["bis"] == BIS


def test_ereignisreihenfolge_je_paket(basis):
    res, sz = basis
    L, par = res["par"]["L"], res["par"]
    gesehen = {"verpasser": 0, "abnahme": 0, "verladen": 0, "rb": 0}
    for p in sz["pakete"]:
        i = p["nr"]
        assert p["an"] == res["arr"][i] and p["ziel"] == res["chute_of"][i] and p["zd"] == res["E"]["zd"][i]
        if p["ein"] is None:
            assert p["ab"] is None and p["ve"] is None and p["vp"] == [] and p["platz"] is None and p["rb"] is None
            continue
        assert p["an"] <= p["ein"] < BIS and p["stelle"] == res["stat"][i]
        kette = [p["ein"]] + p["vp"] + ([p["ab"]] if p["ab"] is not None else [])
        assert all(a < b for a, b in zip(kette, kette[1:])), kette
        assert all(b - a == L for a, b in zip(kette[1:], kette[2:]))                      # jede Vorbeifahrt eine Runde nach der letzten
        dist = (par["cpos"][p["ziel"]] - par["spos"][p["stelle"]]) % L
        assert not p["vp"] or p["vp"][0] == p["ein"] + dist
        if p["ab"] is not None:
            assert p["ab"] == p["ein"] + dist + L * res["miss"][i] and len(p["vp"]) == res["miss"][i]
            gesehen["abnahme"] += 1
            if p["rb"] is not None:
                assert p["ab"] <= p["rb"] and (p["ve"] is None or p["rb"] < p["ve"])
                gesehen["rb"] += 1
        else:
            assert p["ve"] is None and p["rb"] is None
        if p["ve"] is not None:
            assert p["rb"] is not None and p["ve"] > p["rb"]
            gesehen["verladen"] += 1
        gesehen["verpasser"] += len(p["vp"])
    assert all(v > 20 for v in gesehen.values()), gesehen                                  # jede Art von Ereignis kommt im Ausschnitt vor


def test_ort_jedes_pakets_zu_jedem_tick_ist_platz_plus_tick_mod_l(basis):
    res, sz = basis
    par = res["par"]
    L, cpos, spos = par["L"], par["cpos"], par["spos"]
    belegt_je_tick = {}
    for p in sz["pakete"]:
        if p["ein"] is None:
            continue
        ende = p["ab"] if p["ab"] is not None else BIS - 1
        assert (p["platz"] + p["ein"]) % L == spos[p["stelle"]]                            # bei der Eingabe an der Stelle
        for v in p["vp"]:
            assert (p["platz"] + v) % L == cpos[p["ziel"]]                                 # bei jedem Verpasser an der Rutsche des Ziels
        if p["ab"] is not None:
            assert (p["platz"] + p["ab"]) % L == cpos[p["ziel"]]                           # bei der Abnahme an der Rutsche
        for t in range(p["ein"], ende + (0 if p["ab"] is not None else 1)):                # auf dem Ring bis zum Tick vor der Abnahme
            belegt_je_tick.setdefault(t, []).append((p["platz"] + t) % L)
    assert len(belegt_je_tick) > 250
    for t, orte in belegt_je_tick.items():
        assert len(orte) == len(set(orte)), t                                              # nie zwei Pakete auf einem Ort
    assert sz["ende"]["ring"] == sum(1 for i in range(len(res["ind"])) if 0 <= res["ind"][i] < BIS and not 0 <= res["disc"][i] < BIS and res["arr"][i] < BIS)


def test_die_szene_ist_vom_pruefer_gedeckt(basis):
    """Der Prüfer (nur aus Zeitstempeln) findet im Lauf nichts: die Szene bildet also ein richtiges Protokoll ab."""
    res, sz = basis
    assert PRF.pruefe(res["E"], res["par"], res) == []


# ---------------------------------------------------------------- Füllstand
def _belegung(res, c, t):
    """Pakete in der Rutsche c am Ende des Ticks t, nur aus den Zeitstempeln des Laufs."""
    return sum(1 for i in range(len(res["disc"])) if res["chute_of"][i] == c and 0 <= res["disc"][i] <= t and (res["loaded"][i] < 0 or res["loaded"][i] > t))


@pytest.mark.parametrize("q", [1, 2, 4])
def test_fuellstand_hoechstens_q_und_gleich_der_zaehlung_aus_den_zeitstempeln(q):
    res = _res(q=q)
    sz = Z.szene(res, VON, DAUER, FRIST)
    assert len(sz["fuell"]) == res["par"]["C"] and all(len(z) == DAUER + 1 for z in sz["fuell"])
    for c in range(res["par"]["C"]):
        for j, n in enumerate(sz["fuell"][c]):
            assert 0 <= n <= q
            if j % 13 == 0 or j == DAUER:
                assert n == _belegung(res, c, VON - 1 + j), (c, j)
    assert any(n == q for z in sz["fuell"] for n in z)                                     # volle Rutschen kommen vor


def test_verpasser_nur_bei_voller_rutsche(basis):
    res, sz = basis
    q = res["par"]["q"]
    pruefungen = 0
    for p in sz["pakete"]:
        f = sz["fuell"][p["ziel"]]
        for v in p["vp"]:
            if v >= VON - 1:
                assert f[v - (VON - 1)] == q                                               # beim Vorbeifahren ist die Rutsche voll
                pruefungen += 1
    assert pruefungen > 100


def test_raeumer_segmente_ueberlappen_nicht_und_dauer_gleich_der_raeumzeit_aus_dem_strom(basis):
    res, sz = basis
    for liste in sz["raeumer"]:
        for a, b in zip(liste, liste[1:]):
            assert a[1] is not None and a[1] <= b[0]
    rb = Z.raeumbeginne(res, res["par"]["C"])
    geprueft = 0
    for c in range(res["par"]["C"]):
        fifo = sorted((i for i in range(len(res["disc"])) if res["chute_of"][i] == c and res["disc"][i] >= 0), key=lambda i: res["disc"][i])
        for n, i in enumerate(fifo):
            if res["loaded"][i] >= 0:
                assert res["loaded"][i] - rb[i] == res["E"]["svc"][c][n], (c, n)
                geprueft += 1
    assert geprueft > 500


# ---------------------------------------------------------------- Zähler
def test_zaehler_der_szene_gleich_den_zaehlern_des_laufs_und_dem_pruefer():
    """Ausschnitt = ganzer Lauf: Zähler der Szene gleich den Zählern des Laufs (Eingaben, Entnahmen, Verladungen, Verpasser) und dem Prüfer."""
    res = _res()
    T = res["t_ende"]
    sz = Z.szene(res, 0, T, FRIST)
    assert sz["summe"]["angekommen"] == len(res["arr"]) == res["n"]
    assert sz["summe"]["aufgegeben"] == sum(1 for t in res["ind"] if t >= 0)
    assert sz["summe"]["abgenommen"] == sum(1 for t in res["disc"] if t >= 0)
    assert sz["summe"]["verpasser"] == sum(res["miss"])
    assert sz["summe"]["verladen"] == res["fenster"] == sum(1 for t in res["loaded"] if t >= 0)
    assert sz["summe"]["rutschen_ticks_voll"] == sum(1 for c in range(res["par"]["C"]) for j in range(1, T + 1) if sz["fuell"][c][j] == res["par"]["q"]) > 0
    assert sz["summe"]["spaet_angekommen"] == EV.spaet_sammel(res, D) > 0
    assert sz["ende"] == {"schlange": res["queue"], "ring": res["in_ring"], "rutschen": res["n_rutsche"], "spaet_im_system": sum(1 for v in res["loaded"] if v < 0)}
    assert PRF.pruefe(res["E"], res["par"], res) == []
    assert len(sz["pakete"]) == len(res["ind"]) and sz["fuell"][0][0] == 0                  # Ausschnitt ab Tick 0: Anfangsstand leer


def test_zaehler_im_ausschnitt_gleich_den_zaehlern_aus_dem_protokoll(basis):
    res, sz = basis
    L, par = res["par"]["L"], res["par"]
    ind, disc, loaded, miss, stat, ziel, arr = res["ind"], res["disc"], res["loaded"], res["miss"], res["stat"], res["chute_of"], res["arr"]
    vp = 0
    for i in range(len(ind)):
        if ind[i] >= 0:
            dist = (par["cpos"][ziel[i]] - par["spos"][stat[i]]) % L
            vp += sum(1 for k in range(miss[i]) if VON <= ind[i] + dist + L * k < BIS)
    s = sz["summe"]
    assert s["angekommen"] == sum(1 for t in arr if VON <= t < BIS)
    assert s["spaet_angekommen"] == sum(1 for i in range(len(arr)) if VON <= arr[i] < BIS and (loaded[i] < 0 or loaded[i] > D))
    assert s["aufgegeben"] == sum(1 for t in ind if VON <= t < BIS)
    assert s["abgenommen"] == sum(1 for t in disc if VON <= t < BIS)
    assert s["verladen"] == sum(1 for t in loaded if VON <= t < BIS)
    assert s["verpasser"] == vp > 100


# ---------------------------------------------------------------- Frist: „verspätet“ gleich der Definition des Kerns
def test_sammelfrist_markierung_gleich_der_definition_und_der_zaehlung_der_messreihen():
    """verspätet = nicht verladen oder nach Tick P + δ verladen (KERN.md Abschnitt 9); die Zahl ist die der Zelle in den Messreihen (`dkg_experiment`)."""
    for regel, mit in (("G", True), ("Z", True), ("Z", False)):
        res = _res(regel, mit)
        sz = Z.szene(res, 0, res["t_ende"], FRIST)
        for p in sz["pakete"]:
            v = res["loaded"][p["nr"]]
            assert p["spaet"] == (1 if (v < 0 or v > D) else 0) and p["frist"] == D
        zahl = sum(p["spaet"] for p in sz["pakete"])
        assert zahl == sum(sz["zeit"]["spaet"]) == EV.spaet_sammel(res, D)
        konfig = S.Konfig(rho=0.80, q=2, regel=regel, phi=0.5 if mit else 0.0, w=0.2, ende=None)
        assert X.lauf_zelle(konfig, SEED, X.fristen_sammel([C.DELTA_STANDARD]))[0] == [zahl]
        if (regel, mit) == ("Z", True):
            assert 0 < zahl < res["n"]                                                          # es gibt verspätete und pünktliche Pakete


def test_paketbezogene_frist_markierung_gleich_der_definition():
    """verspätet = nicht verladen oder Verladung minus Ankunft größer als τ; die Frist des Pakets ist Ankunft + τ."""
    tau = 600
    res = _res(frist=("t", tau))
    assert res["leer"]
    sz = Z.szene(res, 8000, 2000, ("t", tau))                                                  # reicht in die Spitze hinein
    assert len(sz["pakete"]) > 500
    gesehen = {0: 0, 1: 0}
    for p in sz["pakete"]:
        i = p["nr"]
        v = res["loaded"][i]
        assert p["spaet"] == (1 if (v < 0 or v - res["arr"][i] > tau) else 0) and p["frist"] == res["arr"][i] + tau
        gesehen[p["spaet"]] += 1
    assert gesehen[0] > 100 and gesehen[1] > 10
    voll = Z.szene(res, 0, res["t_ende"], ("t", tau))
    assert sum(p["spaet"] for p in voll["pakete"]) == EV.spaet_paket(res, tau) > 0
    assert voll["zeit"]["frist"] == {"art": "t", "wert": tau, "tick": None}


def test_markierung_haengt_nicht_vom_ausschnitt_und_nicht_von_der_laenge_des_laufs_ab(basis):
    res, sz = basis
    spaet = {p["nr"]: p["spaet"] for p in sz["pakete"]}
    anders = Z.szene(res, 5000, 300, FRIST)
    assert all(spaet[p["nr"]] == p["spaet"] for p in anders["pakete"] if p["nr"] in spaet)
    konfig = S.Konfig(rho=0.80, q=2, regel="Z", phi=0.5, w=0.2, ende=D + 1 + 3000)
    lang = A.simuliere(konfig, SEED)
    assert Z.spaet_je_paket(lang, FRIST) == Z.spaet_je_paket(res, FRIST)


def test_frist_pruefen_und_zu_kurzer_lauf():
    res = _res()
    with pytest.raises(ValueError):
        Z.frist_pruefen(("x", 1))
    with pytest.raises(ValueError):
        Z.frist_pruefen(("s", -1))
    kurz = A.simuliere(S.Konfig(rho=0.80, q=2, regel="Z", phi=0.5, w=0.2, ende=D), SEED)               # endet vor Tick D + 1
    with pytest.raises(ValueError, match="Sammelfrist"):
        Z.szene(kurz, 100, 100, FRIST)
    with pytest.raises(ValueError, match="Leerung"):
        Z.szene(res, 100, 100, ("t", 600))                                                              # paketbezogen braucht den Lauf bis zur Leerung
    with pytest.raises(ValueError, match="endet"):
        Z.szene(res, res["t_ende"] - 10, 100, FRIST)                                                    # Ausschnitt über das Laufende hinaus


# ---------------------------------------------------------------- Spitzenfenster und Zeitleiste
@pytest.mark.parametrize("phi,w", [(0.5, 0.2), (0.3, 0.3), (0.6, 0.1)])
def test_spitzenfenster_stimmt_mit_dem_profil_der_ankuenfte_ueberein(phi, w):
    """Das Fenster der Zeitleiste ist [P (0,5 − w/2), P (0,5 + w/2)); in ihm liegt der Anteil φ + (1 − φ) w der Ankünfte (genau: die Zahl der Gleichverteilten zwischen den Knickwerten
    F1 und F2 des Profils, KERN.md Abschnitt 6), ohne Spitze der Anteil w."""
    p = C.P_FENSTER
    a, b = p * (0.5 - w / 2.0), p * (0.5 + w / 2.0)
    for mit in (True, False):
        res = _res("G", mit, phi=phi, w=w)
        zt = Z.szene(res, 8000, 100, FRIST)["zeit"]
        assert zt["spitze"] == [int(a), int(b)] == list(Z.spitzenfenster(p, w)) and zt["mit_spitze"] is mit
        n = res["n"]
        im_fenster = sum(1 for t in res["arr"] if zt["spitze"][0] <= t < zt["spitze"][1])
        if mit:
            f1, f2 = (1 - phi) * a / p, (1 - phi) * b / p + phi
            assert im_fenster == sum(1 for u in S.gleichverteilte(SEED, n) if f1 <= u < f2)
            assert abs(im_fenster / n - (phi + (1 - phi) * w)) < 0.03
        else:
            assert abs(im_fenster / n - w) < 0.03
    assert all(0 <= t < p for t in res["arr"])                                                          # Ankünfte nur im Anlieferfenster


def test_zeitleiste_gegen_direkte_zaehlung(basis):
    res, sz = basis
    zt = sz["zeit"]
    n, T = res["n"], res["t_ende"]
    assert zt["gesamt"] == T == D + 1 and zt["bin"] == Z.ZEIT_BIN
    assert len(zt["ankuenfte"]) == len(zt["spaet"]) == len(zt["schlange"]) == -(-T // Z.ZEIT_BIN)
    assert sum(zt["ankuenfte"]) == n and sum(zt["spaet"]) == EV.spaet_sammel(res, D)
    for b in range(0, len(zt["ankuenfte"]), 7):
        lo, hi = b * Z.ZEIT_BIN, min((b + 1) * Z.ZEIT_BIN, T)
        assert zt["ankuenfte"][b] == sum(1 for t in res["arr"] if lo <= t < hi)
        assert zt["spaet"][b] == sum(1 for i in range(n) if lo <= res["arr"][i] < hi and (res["loaded"][i] < 0 or res["loaded"][i] > D))
        tz = hi - 1                                                                                     # Warteschlange am Ende des letzten Ticks der Klasse
        assert zt["schlange"][b] == sum(1 for i in range(n) if res["arr"][i] <= tz and (res["ind"][i] < 0 or res["ind"][i] > tz))
    assert max(zt["schlange"]) > 1500 and zt["frist"] == {"art": "s", "wert": C.DELTA_STANDARD, "tick": D}
    assert zt["spitze"] == [8000, 12000] and zt["mit_spitze"] is True


# ---------------------------------------------------------------- zwei Ringe: gleiche Ankünfte, Ziele und Räumzeitströme
def _paar(zellen, **kw):
    args = dict(rho=0.80, q=2, phi=0.5, w=0.2, zufalls_seed=SEED, frist=FRIST, wahl="ende", dauer=DAUER, vorlaeufe=PR.AUSSCHNITT_VORLAUF)
    args.update(kw)
    return Z.szenen_live(zellen=zellen, **args)


def test_zwei_ringe_mit_derselben_ankunftsart_haben_gleiche_ankuenfte_ziele_und_raeumzeiten():
    zellen = [("G", True), ("Z", True)]
    ergebnis = _paar(zellen)
    a, b = ergebnis["szenen"]
    assert a["von"] == b["von"] == ergebnis["von"] and a["bis"] == b["bis"] and a["kopf"]["n"] == b["kopf"]["n"] == 5302
    pa, pb = {p["nr"]: p for p in a["pakete"]}, {p["nr"]: p for p in b["pakete"]}
    gemeinsam = sorted(set(pa) & set(pb))
    assert len(gemeinsam) > 1000
    assert all(pa[i]["an"] == pb[i]["an"] and pa[i]["zd"] == pb[i]["zd"] for i in gemeinsam)           # gleiche Ankunft und gleiches Ziel je Paket
    assert any(pa[i]["ziel"] != pb[i]["ziel"] for i in gemeinsam)                                       # aber andere Rutsche: die Zuordnung ist die einzige Änderung
    ra, rb = (_res(*z) for z in (("G", True), ("Z", True)))
    assert ra["arr"] == rb["arr"] and ra["E"]["zd"] == rb["E"]["zd"] and ra["E"]["n"] == rb["E"]["n"]
    for c in range(12):                                                                                 # Räumzeitfolgen: Anfangsstücke desselben Stroms
        m = min(len(ra["E"]["svc"][c]), len(rb["E"]["svc"][c]))
        assert ra["E"]["svc"][c][:m] == rb["E"]["svc"][c][:m]
    assert a["zeit"]["ankuenfte"] == b["zeit"]["ankuenfte"]


def test_gleichmaessig_gegen_spitze_hat_gleiche_ziele_und_raeumzeiten_aber_andere_ankuenfte():
    ergebnis = _paar([("G", False), ("G", True)])
    a, b = ergebnis["szenen"]
    assert a["zeit"]["mit_spitze"] is False and b["zeit"]["mit_spitze"] is True and a["kopf"]["n"] == b["kopf"]["n"]
    pa, pb = {p["nr"]: p for p in a["pakete"]}, {p["nr"]: p for p in b["pakete"]}
    gemeinsam = sorted(set(pa) & set(pb))
    assert gemeinsam and all(pa[i]["zd"] == pb[i]["zd"] and pa[i]["ziel"] == pb[i]["ziel"] for i in gemeinsam)
    assert a["zeit"]["ankuenfte"] != b["zeit"]["ankuenfte"] and max(a["zeit"]["ankuenfte"]) < max(b["zeit"]["ankuenfte"])
    ra, rb = _res("G", False), _res("G", True)
    assert ra["E"]["zd"] == rb["E"]["zd"] and ra["E"]["svc"] == rb["E"]["svc"] and ra["arr"] != rb["arr"] and sorted(ra["arr"]) == ra["arr"]


def test_die_zellen_der_draufsicht_sind_die_zellen_der_messreihen():
    """Die vier Zellen (gleichmäßig oder Spitze, Bezug G oder Regel Z) zählen in den Messreihen (`dkg_experiment.vier_zellen`) dieselben verspäteten Pakete wie die Läufe der Draufsicht."""
    konfig = S.Konfig(rho=0.80, q=2, regel="Z", phi=0.5, w=0.2)
    zellen = X.vier_zellen(konfig, SEED, X.fristen_sammel([C.DELTA_STANDARD]), bezug="G", regel="Z")
    for name, (regel, mit) in {"F|G": ("G", False), "S|G": ("G", True), "F|Z": ("Z", False), "S|Z": ("Z", True)}.items():
        assert zellen[name] == [EV.spaet_sammel(_res(regel, mit), D)], name
    assert zellen["n"] == 5302


@pytest.mark.parametrize("name,zahl", [(k, len(v[1])) for k, v in PR.VERGLEICHE.items()])
def test_jeder_vergleich_der_app_gibt_ein_oder_zwei_ringe(name, zahl):
    zellen = [("G" if art == "bezug" else "Z", mit) for art, mit in PR.VERGLEICHE[name][1]]
    ergebnis = _paar(zellen, wahl="spaet")
    assert len(ergebnis["szenen"]) == zahl and ergebnis["wahl"] in Z.WAHL and zahl in (1, 2)
    assert len({(s["von"], s["bis"]) for s in ergebnis["szenen"]}) == 1


def test_ausschnitt_von():
    fenster = (8000, 12000)
    v = PR.AUSSCHNITT_VORLAUF
    assert Z.ausschnitt_von("beginn", fenster, v) == (7900, "beginn")
    assert Z.ausschnitt_von("ende", fenster, v) == (11850, "ende")
    assert Z.ausschnitt_von("spaet", fenster, v, erste_spaet=11794) == (11694, "spaet")
    assert Z.ausschnitt_von("spaet", fenster, v, erste_spaet=None) == (11850, "ende")                  # keine Verspätung: Ende der Spitze
    assert Z.ausschnitt_von("frist", fenster, v, frist_tick=D) == (D + 1 - DAUER, "frist")
    assert Z.ausschnitt_von("frist", fenster, v, frist_tick=None) == (11850, "ende")                    # paketbezogene Frist hat keinen Zeitpunkt
    assert Z.ausschnitt_von("beginn", (50, 60), v)[0] == 1                                              # nie vor Tick 1
    with pytest.raises(ValueError):
        Z.ausschnitt_von("mitte", fenster, v)


def test_die_ausschnitte_der_app_enden_vor_dem_laufende_und_zeigen_verspaetete_pakete():
    """Jede der vier Wahlen gibt einen gültigen Ausschnitt; um die erste Verspätung und vor der Sammelfrist gibt es in Ring 2 (Zuordnung Z) verspätete Pakete im System."""
    for wahl in PR.AUSSCHNITT_NAMEN:
        e = _paar([("G", True), ("Z", True)], wahl=wahl)
        assert e["wahl"] == wahl and all(s["bis"] <= s["zeit"]["gesamt"] for s in e["szenen"])
        assert e["szenen"][1]["ende"]["spaet_im_system"] > 0 or wahl in ("beginn", "ende")


def test_ohne_verspaetung_faellt_der_ausschnitt_auf_das_ende_der_spitze_zurueck():
    e = _paar([("G", False)], rho=0.50, wahl="spaet")
    assert e["wahl"] == "ende" and e["von"] == 11850 and e["szenen"][0]["summe"]["spaet_angekommen"] == 0
    p = _paar([("G", False)], rho=0.50, wahl="frist", frist=("t", 600))
    assert p["wahl"] == "ende"


# ---------------------------------------------------------------- Determinismus, Länge des Laufs, Herkunft
def _referenz():
    return _paar([("G", True), ("Z", True)])["szenen"]


def test_szene_ist_deterministisch_und_haengt_vom_zufalls_seed_ab():
    a, b = _referenz(), _referenz()
    c = _paar([("G", True), ("Z", True)], zufalls_seed=SEED + 1)["szenen"]
    assert a == b and [Z.szene_hash(s) for s in a] == [Z.szene_hash(s) for s in b]
    assert Z.szene_hash(a[1]) != Z.szene_hash(c[1])
    assert json.loads(Z.szene_text(a[0])) == a[0]                                                       # nur JSON-Typen, verlustfrei


def test_hash_der_referenzszenen_ist_auf_jeder_plattform_gleich():
    a, b = _referenz()
    assert (Z.szene_hash(a), Z.szene_hash(b)) == HASH_REFERENZ


def test_szene_haengt_nicht_von_der_laenge_des_laufs_ab(basis):
    """Ein längerer Lauf hat bis zum Ende des Ausschnitts dieselben Zeitstempel; die Szene schneidet alles ab `bis` ab und ist dieselbe (bis auf die Länge der Zeitleiste)."""
    res, sz = basis
    lang = A.simuliere(S.Konfig(rho=0.80, q=2, regel="Z", phi=0.5, w=0.2, ende=D + 1 + 2500), SEED)
    sz2 = Z.szene(lang, VON, DAUER, FRIST, {"seed": SEED})
    assert {k: v for k, v in sz2.items() if k != "zeit"} == {k: v for k, v in sz.items() if k != "zeit"}
    assert sz2["zeit"]["gesamt"] > sz["zeit"]["gesamt"] and sz2["zeit"]["spaet"][: len(sz["zeit"]["spaet"])] == sz["zeit"]["spaet"]


def test_ausschnitt_der_app_liegt_im_lauf_der_messreihen():
    assert PR.AUSSCHNITT_DAUER == 300 and all(v <= PR.AUSSCHNITT_DAUER for v in PR.AUSSCHNITT_VORLAUF.values())
    assert PR.SEEDS_DRAUFSICHT == C.BAU_SEEDS[:10] and PR.SEEDS_DRAUFSICHT[0] == 11400 and PR.SEEDS_DRAUFSICHT[-1] == 11409
    assert list(PR.AUSSCHNITT_NAMEN) == ["spaet", "ende", "beginn", "frist"] and set(PR.AUSSCHNITT_VORLAUF) == set(PR.AUSSCHNITT_NAMEN) == set(Z.WAHL)


def test_spitzenprofile_sind_die_formen_von_s1_bis_s6():
    profile = PR.spitzenprofile()
    assert list(profile) == [(0.5, 0.2), (0.3, 0.3), (0.6, 0.1)] and list(profile)[0] == C.SPITZE_STANDARD
    assert profile == {(0.5, 0.2): ["S1", "S2", "S3", "S5"], (0.3, 0.3): ["S4"], (0.6, 0.1): ["S6"]}


def test_die_zahlen_des_readme_abschnitts_draufsicht_sind_die_konstanten():
    readme = (DEMO / "README.md").read_text(encoding="utf-8")
    abschnitt = readme.split("## Draufsicht")[1].split("## Begriffe")[0]
    assert "%d Ticks" % PR.AUSSCHNITT_DAUER in abschnitt and "Zufalls-Seeds %d bis %d" % (PR.SEEDS_DRAUFSICHT[0], PR.SEEDS_DRAUFSICHT[-1]) in abschnitt
    assert "rechnet nichts" in abschnitt and "Der Kern bleibt unverändert" in abschnitt and "keine Mittelwerte" in abschnitt
    assert "W und die Verdikte stammen aus den vorgerechneten %d Zufalls-Seeds" % len(C.BAU_SEEDS) in abschnitt
    for name, (titel, _) in PR.VERGLEICHE.items():
        assert titel in abschnitt, name


# ---------------------------------------------------------------- Randfälle
def test_q_gleich_1_jede_besetzte_rutsche_ist_voll():
    res = _res(q=1)
    sz = Z.szene(res, VON, DAUER, FRIST)
    assert sz["kopf"]["q"] == 1 and not sz["kopf"]["unbegrenzt"]
    assert all(n in (0, 1) for z in sz["fuell"] for n in z)
    assert sz["summe"]["rutschen_ticks_voll"] == sum(n for z in sz["fuell"] for n in z[1:]) > 0      # bei q = 1 ist „belegt“ gleich „voll“
    assert sz["summe"]["verpasser"] > 0


def test_q_unendlich_nie_voll_und_nie_ein_verpasser():
    res = _res(q=C.UNENDLICH)
    sz = Z.szene(res, VON, DAUER, FRIST)
    assert sz["kopf"]["unbegrenzt"] and sz["kopf"]["q"] == C.UNENDLICH
    assert sz["summe"]["verpasser"] == 0 and sz["summe"]["rutschen_ticks_voll"] == 0 and all(p["vp"] == [] for p in sz["pakete"])
    assert max(n for z in sz["fuell"] for n in z) >= 2                                        # mehrere Pakete je Rutsche zugleich möglich
    assert PRF.pruefe(res["E"], res["par"], res) == []
    for p in sz["pakete"]:
        if p["ab"] is not None:
            assert p["ab"] == p["ein"] + (res["par"]["cpos"][p["ziel"]] - res["par"]["spos"][p["stelle"]]) % res["par"]["L"]


def test_leerer_ausschnitt_und_lauf_ohne_pakete():
    konfig = S.Konfig(rho=None, n=0, p=200, q=2, regel="G", phi=0.0, w=0.2, ende=300)
    res = A.simuliere(konfig, SEED)
    sz = Z.szene(res, 0, 250, ("s", 50))
    assert sz["pakete"] == [] and sz["raeumer"] == [[] for _ in range(12)] and all(set(z) == {0} for z in sz["fuell"])
    assert sz["summe"] == {"angekommen": 0, "spaet_angekommen": 0, "aufgegeben": 0, "abgenommen": 0, "verpasser": 0, "verladen": 0, "rutschen_ticks_voll": 0}
    assert sz["ende"] == {"schlange": 0, "ring": 0, "rutschen": [0] * 12, "spaet_im_system": 0}
    assert sz["zeit"]["ankuenfte"] == [0, 0, 0] and sz["zeit"]["schlange"] == [0, 0, 0]
    json.dumps(sz)
    # ein einzelnes Paket: nach seiner Verladung ist der Ausschnitt wieder leer
    eins = A.simuliere(S.Konfig(rho=None, n=1, p=200, q=2, regel="G", phi=0.0, w=0.2, ende=400), SEED)
    assert eins["loaded"][0] > 0 and Z.szene(eins, 300, 50, ("s", 100))["pakete"] == []
    assert [p["nr"] for p in Z.szene(eins, eins["loaded"][0], 10, ("s", 100))["pakete"]] == [0]       # Verladung im ersten Tick des Ausschnitts: noch dabei


def test_fehler_bei_unmoeglichem_ausschnitt_und_bei_widerspruch_im_protokoll(basis):
    res, sz = basis
    with pytest.raises(ValueError):
        Z.szene(res, 0, 0, FRIST)
    with pytest.raises(ValueError):
        Z.szene(res, -1, 10, FRIST)
    falsch = dict(res, disc=[t + 1 if t >= 0 else t for t in res["disc"]])
    with pytest.raises(ValueError, match="Entnahme"):
        Z.szene(falsch, VON, DAUER, FRIST)
    par_g = dict(res["par"], cpos=[res["par"]["spos"][0]] + res["par"]["cpos"][1:])                   # Rutsche 0 am Ort der Stelle 0: nicht erlaubt
    gleich = dict(res, par=par_g, **A.lauf(res["E"], par_g, res["konfig"].ende))
    with pytest.raises(ValueError, match="selben Ort"):
        Z.szene(gleich, VON, DAUER, FRIST)


# ---------------------------------------------------------------- Form der Szene, Plattform
def test_nur_ganzzahlen_in_paketen_fuellstand_raeumern_und_zeitleiste(basis):
    res, sz = basis

    def ganz(x):
        if isinstance(x, list):
            return all(ganz(y) for y in x)
        return x is None or (isinstance(x, int) and not isinstance(x, bool))

    assert all(ganz([p[k] for k in p]) for p in sz["pakete"]) and ganz(sz["fuell"]) and ganz(sz["raeumer"]) and ganz(sz["ring"]["cpos"]) and ganz(sz["ring"]["spos"])
    assert ganz(sz["zeit"]["ankuenfte"]) and ganz(sz["zeit"]["spaet"]) and ganz(sz["zeit"]["schlange"]) and ganz(sz["zeit"]["spitze"])
    assert set(sz) == {"format", "kopf", "von", "bis", "ring", "pakete", "fuell", "raeumer", "summe", "ende", "zeit"} and sz["format"] == Z.FORMAT
    assert set(sz["pakete"][0]) == {"nr", "ziel", "zd", "an", "ein", "stelle", "platz", "ab", "rb", "ve", "vp", "frist", "spaet"}
    assert set(sz["zeit"]) == {"gesamt", "bin", "ankuenfte", "spaet", "schlange", "spitze", "mit_spitze", "frist"}


def test_szenenbau_benutzt_keine_gleitkomma_funktionen_der_c_bibliothek():
    """Kein `**`, kein pow, exp, log und kein math im Szenenbau (DEMO-PLAYBOOK §5, Letztes-Bit-Fallen unter Linux); das Fenster nutzt nur Multiplikation, Division und Subtraktion."""
    text = (DEMO / "dkg_szene.py").read_text(encoding="utf-8")
    for knoten in ast.walk(ast.parse(text)):
        assert not (isinstance(knoten, ast.BinOp) and isinstance(knoten.op, ast.Pow))
        assert not (isinstance(knoten, ast.Name) and knoten.id in ("pow", "exp", "log", "math"))
        assert not (isinstance(knoten, ast.Attribute) and knoten.attr in ("pow", "exp", "log"))
        assert not (isinstance(knoten, ast.Import) and any(a.name == "math" for a in knoten.names))
    assert not re.search(r"(tr[ä]gt|tra[g]en|Saat[w]ert|Schw[a]nz)", text, flags=re.I) and not re.search(r"(?<!Zufalls-)Seeds?\b", text)


def test_der_kern_bleibt_unveraendert():
    """Die Szene hängt am Kern, ändert ihn aber nicht: Prüfsummen der Kerndateien gelten weiter (test_kern_pruefsumme), und kein Kernmodul importiert die Szene."""
    for name in ("dkg_algorithm.py", "dkg_scenario.py", "dkg_pruefer.py", "dkg_takt.py", "dkg_rng.py", "dkg_constants.py", "dkg_experiment.py", "dkg_evaluation.py", "dkg_fluid.py"):
        assert "dkg_szene" not in (DEMO / name).read_text(encoding="utf-8"), name
