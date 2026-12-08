"""Szene der Draufsicht: bildet das Protokoll eines Laufs (Zeitstempel je Paket) als JSON-Struktur ab, die `dkg_draufsicht.html` abspielt.

Die Szene rechnet nichts Neues. Sie liest nur die Zeitstempel (Ankunft, Eingabe, Entnahme, Verladung, Verpasser, Stelle) und leitet daraus ab, was sich aus ihnen folgern lässt: den Platz
eines Pakets auf dem Ring (der Ort ist im Tick t gleich (Platz + t) mod L), die Ticks seiner Vorbeifahrten an der vollen Rutsche (Verpasser: Eingabe + Abstand zur Rutsche + k · L), den
Beginn jeder Räumung (Maximum aus Entnahme und Verladung des Vorgängers, FIFO je Rutsche) und den Füllstand jeder Rutsche am Ende jedes Ticks. Dazu kommt, was dieses Stück zeigt: ob ein Paket
seine Frist verfehlt (Definition aus `dkg_evaluation`: nicht verladen oder nach der Frist verladen) und eine Zeitleiste über den ganzen Lauf (Ankünfte, Warteschlange, Spitzenfenster, Frist).
Der Kern (`dkg_algorithm.py`, `dkg_scenario.py`) bleibt unverändert; alles Ganzzahlige, kein pow, exp oder log, daher auf jeder Plattform dieselbe Szene.

Alle Ticks der Szene sind Ticks des Laufs (nicht auf den Beginn des Ausschnitts bezogen). Der Ausschnitt ist [von, bis) mit bis = von + dauer; gezeigt werden die Stände am Ende der Ticks
von − 1 (Anfangsstand, alle Zähler 0) bis bis − 1. Ereignisse ab `bis` stehen nicht in der Szene (None), damit sie nicht von der Länge des Laufs abhängt. Ausnahme: `spaet` und die Zeitleiste
sagen etwas über den ganzen Lauf; der Lauf muss dafür bis zur Frist (bzw. zur Leerung) reichen, sonst wirft `szene` einen Fehler. Das Format steht in ANIMATION.md. Modellannahmen, keine Branchendaten."""

import hashlib
import json
from pathlib import Path

import dkg_algorithm as A
import dkg_constants as C
import dkg_evaluation as EV
import dkg_scenario as S

VORLAGE = Path(__file__).resolve().parent / "dkg_draufsicht.html"
FORMAT = 2
UNBEGRENZT_AB = 1000000      # eine Rutschenkapazität ab diesem Wert gilt als unbegrenzt (der Kern setzt 1 000 000 000)
ZEIT_BIN = 100               # Breite einer Klasse der Zeitleiste in Ticks
WAHL = ("beginn", "ende", "spaet", "frist")


def _tick(x, bis):
    """Ereignistick des Protokolls (−1 = nie) als Szenentick: None, wenn nie oder erst ab `bis`."""
    return int(x) if 0 <= x < bis else None


def _im(von, bis, t):
    """Liegt das Ereignis im Ausschnitt [von, bis)?"""
    return t is not None and von <= t < bis


def raeumbeginne(res: dict, rutschen: int) -> list:
    """Beginn der Räumung je Paket (None = nicht bekannt): Maximum aus Entnahme und Verladung des Vorgängers in der FIFO-Liste der Rutsche (Reihenfolge der Entnahmen).
    Ist die Verladung des Vorgängers unbekannt (der Lauf endete vorher), beginnt auch diese Räumung nicht mehr im Protokoll."""
    n = len(res["disc"])
    rb = [None] * n
    je = [[] for _ in range(rutschen)]
    for i in range(n):
        if res["disc"][i] >= 0:
            je[res["chute_of"][i]].append(i)
    for liste in je:
        liste.sort(key=lambda i: res["disc"][i])
        vor = -1
        for i in liste:
            if vor is None:
                break
            rb[i] = max(res["disc"][i], vor)
            vor = res["loaded"][i] if res["loaded"][i] >= 0 else None
    return rb


# ---------------------------------------------------------------- Spitzenfenster und Fristen
def spitzenfenster(p: int, w: float) -> tuple:
    """Erster Tick und Tick hinter dem Spitzenfenster, [p (0,5 − w/2), p (0,5 + w/2)) auf ganze Ticks abgerundet (wie die Ankunftszeit im Kern, KERN.md Abschnitt 6)."""
    return int(p * (0.5 - w / 2.0)), int(p * (0.5 + w / 2.0))


def frist_pruefen(frist) -> tuple:
    art, wert = frist
    if art not in ("s", "t") or wert < 0:
        raise ValueError("Frist: ('s', delta) oder ('t', tau) mit Wert ≥ 0")
    return art, int(wert)


def spaet_je_paket(res: dict, frist) -> list:
    """1, wenn das Paket seine Frist verfehlt (nicht verladen oder nach der Frist verladen), sonst 0. Die Definition ist die des Kerns: `dkg_evaluation.spaet_sammel`
    (Verladung nach Tick p + δ) und `spaet_paket` (Verladung minus Ankunft größer als τ), je auf ein einzelnes Paket angewendet. Der Lauf muss dazu bis Tick p + δ + 1 (Sammelfrist)
    bzw. bis zur Leerung (paketbezogen) reichen."""
    art, wert = frist_pruefen(frist)
    p = res["konfig"].p
    if art == "s":
        if not res["leer"] and res["t_ende"] < p + wert + 1:
            raise ValueError("Der Lauf endet vor der Sammelfrist (Tick %d)" % (p + wert + 1))
        return [EV.spaet_sammel({"loaded": [v]}, p + wert) for v in res["loaded"]]
    if not res["leer"] and res["konfig"].ende is not None:
        raise ValueError("Paketbezogene Frist braucht einen Lauf bis zur Leerung")
    return [EV.spaet_paket({"arr": [a], "loaded": [v]}, wert) for a, v in zip(res["arr"], res["loaded"])]


def erste_ankunft_spaet(res: dict, frist):
    """Kleinster Ankunftstick eines Pakets, das seine Frist verfehlt; None, wenn keines."""
    spaet = spaet_je_paket(res, frist)
    ticks = [a for a, s in zip(res["arr"], spaet) if s]
    return min(ticks) if ticks else None


def ausschnitt_von(wahl: str, fenster: tuple, vorlaeufe: dict, erste_spaet=None, frist_tick=None) -> tuple:
    """Beginn des Ausschnitts (Tick) und die wirksame Wahl. `beginn`: Vorlauf Ticks vor dem Spitzenfenster; `ende`: Vorlauf Ticks vor seinem Ende; `spaet`: Vorlauf Ticks vor der
    ersten Ankunft eines Pakets, das seine Frist verfehlt (gibt es keines, gilt `ende`); `frist`: Vorlauf Ticks vor dem Tick hinter der Sammelfrist (ohne Sammelfrist gilt `ende`).
    Der Vorlauf steht je Wahl in `vorlaeufe`."""
    if wahl not in WAHL:
        raise ValueError("Ausschnitt muss eine der Wahlen %s sein" % (WAHL,))
    if (wahl == "spaet" and erste_spaet is None) or (wahl == "frist" and frist_tick is None):
        wahl = "ende"
    anker = {"beginn": fenster[0], "ende": fenster[1], "spaet": erste_spaet, "frist": None if frist_tick is None else frist_tick + 1}[wahl]
    return max(1, anker - vorlaeufe[wahl]), wahl


# ---------------------------------------------------------------- Zeitleiste
def zeitleiste(res: dict, spaet: list, frist: tuple) -> dict:
    """Über den ganzen Lauf: Ankünfte je Klasse von `ZEIT_BIN` Ticks (und wie viele davon ihre Frist verfehlen), Länge der Warteschlange am Ende des letzten Ticks jeder Klasse,
    Spitzenfenster und Frist."""
    konfig = res["konfig"]
    gesamt = int(res["t_ende"])
    klassen = (gesamt + ZEIT_BIN - 1) // ZEIT_BIN
    ank, sp = [0] * klassen, [0] * klassen
    diff = [0] * (gesamt + 1)
    for i, a in enumerate(res["arr"]):
        if a < gesamt:
            ank[a // ZEIT_BIN] += 1
            sp[a // ZEIT_BIN] += spaet[i]
            diff[a] += 1
        e = res["ind"][i]
        if 0 <= e < gesamt:
            diff[e] -= 1
    stand, je_tick = 0, []
    for t in range(gesamt):
        stand += diff[t]
        je_tick.append(stand)
    schlange = [je_tick[min((b + 1) * ZEIT_BIN, gesamt) - 1] for b in range(klassen)]
    art, wert = frist
    return {"gesamt": gesamt, "bin": ZEIT_BIN, "ankuenfte": ank, "spaet": sp, "schlange": schlange, "spitze": list(spitzenfenster(konfig.p, konfig.w)),
            "mit_spitze": bool(konfig.phi > 0), "frist": {"art": art, "wert": wert, "tick": konfig.p + wert if art == "s" else None}}


# ---------------------------------------------------------------- Szene
def szene(res: dict, von: int, dauer: int, frist, kopf: dict = None) -> dict:
    """Szene für den Ausschnitt [von, von + dauer) aus dem Ergebnis `res` von `dkg_algorithm.simuliere` (Eingaben, Parameter und Konfiguration stehen darin). `frist` ist
    ('s', δ) oder ('t', τ). `kopf`: freie Angaben zur Einstellung, nur zur Anzeige."""
    if dauer < 1 or von < 0:
        raise ValueError("Ausschnitt: von ≥ 0 und dauer ≥ 1")
    bis = von + dauer
    if bis > res["t_ende"]:
        raise ValueError("Der Lauf endet (Tick %d) vor dem Ende des Ausschnitts (Tick %d)" % (res["t_ende"], bis))
    par, konfig = res["par"], res["konfig"]
    L, rutschen, k, q = par["L"], par["C"], par["k"], par["q"]
    cpos, spos = list(par["cpos"]), list(par["spos"])
    n = len(res["ind"])
    arr, ind, disc, loaded, miss, stat, ziel = res["arr"], res["ind"], res["disc"], res["loaded"], res["miss"], res["stat"], res["chute_of"]
    zd = res["E"]["zd"]
    frist = frist_pruefen(frist)
    spaet = spaet_je_paket(res, frist)
    rb = raeumbeginne(res, rutschen)
    pakete = []
    for i in range(n):
        an = arr[i]
        if an >= bis or (0 <= loaded[i] < von):
            continue
        ein = _tick(ind[i], bis)
        platz = stelle = None
        vp = []
        if ein is not None:
            stelle = int(stat[i])
            abstand = (cpos[ziel[i]] - spos[stelle]) % L
            if abstand == 0:
                raise ValueError("Paket %d: Stelle und Rutsche am selben Ort" % i)
            platz = (spos[stelle] - ein) % L
            if disc[i] >= 0 and disc[i] != ein + abstand + L * miss[i]:
                raise ValueError("Paket %d: Entnahme passt nicht zu Eingabe, Abstand und Verpassern" % i)
            vp = [t for t in (ein + abstand + L * j for j in range(miss[i])) if t < bis]
        pakete.append({"nr": i, "ziel": int(ziel[i]), "zd": int(zd[i]), "an": int(an), "ein": ein, "stelle": stelle, "platz": platz, "ab": _tick(disc[i], bis),
                       "rb": None if rb[i] is None or rb[i] >= bis else int(rb[i]), "ve": _tick(loaded[i], bis), "vp": vp,
                       "frist": konfig.p + frist[1] if frist[0] == "s" else int(an) + frist[1], "spaet": int(spaet[i])})
    # Füllstand je Rutsche am Ende der Ticks von − 1 … bis − 1 (Index t − (von − 1)); Entnahmen vor dem Ausschnitt zählen zum Anfangsstand
    lang = dauer + 1
    diff = [[0] * (lang + 1) for _ in range(rutschen)]
    for p in pakete:
        for feld, vz in (("ab", 1), ("ve", -1)):
            t = p[feld]
            if t is not None:
                diff[p["ziel"]][max(0, t - (von - 1))] += vz
    fuell = []
    for c in range(rutschen):
        stand, zeile = 0, []
        for j in range(lang):
            stand += diff[c][j]
            zeile.append(stand)
        fuell.append(zeile)
    raeumer = [[] for _ in range(rutschen)]
    for p in pakete:
        if p["rb"] is not None:
            raeumer[p["ziel"]].append([p["rb"], p["ve"], p["nr"]])
    for liste in raeumer:
        liste.sort()
    unbegrenzt = q >= UNBEGRENZT_AB
    summe = {"angekommen": sum(1 for p in pakete if von <= p["an"] < bis), "spaet_angekommen": sum(1 for p in pakete if von <= p["an"] < bis and p["spaet"]),
             "aufgegeben": sum(_im(von, bis, p["ein"]) for p in pakete), "abgenommen": sum(_im(von, bis, p["ab"]) for p in pakete),
             "verpasser": sum(1 for p in pakete for t in p["vp"] if von <= t < bis), "verladen": sum(_im(von, bis, p["ve"]) for p in pakete),
             "rutschen_ticks_voll": 0 if unbegrenzt else sum(1 for c in range(rutschen) for j in range(1, lang) if fuell[c][j] >= q)}
    ende = {"schlange": sum(1 for p in pakete if p["ein"] is None), "ring": sum(1 for p in pakete if p["ein"] is not None and p["ab"] is None),
            "rutschen": [fuell[c][-1] for c in range(rutschen)], "spaet_im_system": sum(1 for p in pakete if p["ve"] is None and p["spaet"])}
    kopf_aus = {"L": L, "C": rutschen, "k": k, "g": par["g"], "q": q, "unbegrenzt": unbegrenzt, "regel": konfig.regel, "phi": konfig.phi, "w": konfig.w, "p": konfig.p,
                "frist_art": frist[0], "frist_wert": frist[1]}
    kopf_aus.update(kopf or {})
    return {"format": FORMAT, "kopf": kopf_aus, "von": von, "bis": bis, "ring": {"L": L, "cpos": cpos, "spos": spos}, "pakete": pakete, "fuell": fuell, "raeumer": raeumer,
            "summe": summe, "ende": ende, "zeit": zeitleiste(res, spaet, frist)}


# ---------------------------------------------------------------- Läufe zu den Reglern
def lauf_zelle(rho: float, q: int, regel: str, mit_spitze: bool, phi: float, w: float, zufalls_seed: int, frist) -> dict:
    """Ein Lauf einer Zelle (gleichmäßig oder mit Spitze, Zuordnung `regel`) mit den Zufallsströmen des Zufalls-Seeds, bis zur Frist (Sammelfrist: bis Tick p + δ + 1, wie die Zellen
    der Messreihen) bzw. bis zur Leerung (paketbezogen). Die Ströme hängen nur vom Zufalls-Seed ab (Stromtrennung), die Paketzahl nur von ρ."""
    art, wert = frist_pruefen(frist)
    konfig = S.Konfig(rho=rho, q=q, k=C.K_STANDARD, g=C.G_STANDARD, r=C.R_MITTEL, art="geo", s=C.S_STANDARD, regel=regel, phi=phi if mit_spitze else 0.0, w=w,
                      ende=C.P_FENSTER + wert + 1 if art == "s" else None)
    return A.simuliere(konfig, zufalls_seed)


def szenen_live(rho: float, q: int, zellen, phi: float, w: float, zufalls_seed: int, frist, wahl: str, dauer: int, vorlaeufe: dict) -> dict:
    """Szenen für ein oder zwei Ringe mit gemeinsamem Ausschnitt. `zellen`: Liste von (Regel, mit_spitze). Beide Ringe haben dieselbe Paketzahl, dieselben Ziele und dieselben
    Räumzeitfolgen (Stromtrennung); bei gleichem `mit_spitze` auch dieselben Ankünfte. Rückgabe: {'szenen': [...], 'von': Beginn, 'wahl': wirksame Wahl}."""
    frist = frist_pruefen(frist)
    laeufe = [lauf_zelle(rho, q, regel, mit, phi, w, zufalls_seed, frist) for regel, mit in zellen]
    erste = [e for e in (erste_ankunft_spaet(res, frist) for res in laeufe) if e is not None]
    von, wirksam = ausschnitt_von(wahl, spitzenfenster(laeufe[0]["konfig"].p, w), vorlaeufe, min(erste) if erste else None,
                                  laeufe[0]["konfig"].p + frist[1] if frist[0] == "s" else None)
    szenen = []
    for res, (regel, mit) in zip(laeufe, zellen):
        kopf = {"rho": rho, "seed": zufalls_seed, "zelle": ("S" if mit else "F") + "|" + regel, "mit_spitze": bool(mit), "n": res["n"]}
        szenen.append(szene(res, von, dauer, frist, kopf))
    return {"szenen": szenen, "von": von, "wahl": wirksam}


def szene_text(sz: dict) -> str:
    """Kanonische Textform der Szene (für Hash und Einbettung): Schlüssel sortiert, keine Leerzeichen."""
    return json.dumps(sz, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def szene_hash(sz: dict) -> str:
    return hashlib.sha256(szene_text(sz).encode("utf-8")).hexdigest()


def seite(felder: list, dunkel: bool = False) -> str:
    """HTML der Draufsicht. `felder`: Liste von (Titel, Szene), ein oder zwei Felder mit demselben Ausschnitt. Nur selbst erzeugte Daten übergeben. `<` steht im Datenblock als
    JSON-Escape, damit kein Text den Block beenden kann."""
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": sz} for titel, sz in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    return VORLAGE.read_text(encoding="utf-8").replace("__DATEN__", text)
