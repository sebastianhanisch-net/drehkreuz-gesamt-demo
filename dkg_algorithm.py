"""Kern des Hub-Modells: der Ring-Simulator, tickweise, nur Standardbibliothek.

Ring mit L Plätzen (Trays); Tray j steht im Tick t am Ort (j + t) mod L. Rutschen mit q Plätzen und einem Räumer (FIFO), Eingabestellen mit Mindestabstand g
vor einer gemeinsamen FIFO-Schlange. Ein Paket, das an seiner Rutsche vorbeifährt, weil sie voll ist, macht eine weitere Runde (Verpasser). Der Ablauf je Tick
steht in KERN.md (Abschnitt 7) und ist hier Zeile für Zeile umgesetzt. Die Schnittstelle für Zeitstempel ist `lauf(E, par, ...)`; `simuliere(konfig, zufalls_seed)`
baut die Eingaben E aus den Zufallsströmen (dkg_scenario) und ruft `lauf`."""

import heapq
from collections import deque

import dkg_constants as C
import dkg_scenario as S


def lauf(E: dict, par: dict, ende: int, warm: int = 0, bis_leer: bool = False, kappe: int | None = None) -> dict:
    """Ein Lauf über die Ticks 0 bis ende - 1 (mit bis_leer bis zur Leerung, höchstens bis kappe - 1).

    E: arr (aufsteigende Ankunftsticks), chute (Rutsche je Paket), svc (Räumzeitfolge je Rutsche). par: L, C, k, g, q, cpos, spos.
    Rückgabe: Zeitstempel je Paket (ind = Eingabe, disc = Entnahme, loaded = Verladung, -1 = (noch) nicht; miss = Zahl der Verpasser; stat = Eingabestelle)
    und Zähler (fenster = Räumungen im Tick-Fenster warm <= t < ende, summe_n = Summe der Zahl der Pakete im System über alle Ticks, t_ende, leer, ...)."""
    L, n_ruts, k, g, q = par["L"], par["C"], par["k"], par["g"], par["q"]
    cpos, spos = par["cpos"], par["spos"]
    arr, pchute, svc = E["arr"], E["chute"], E["svc"]
    n_pk = len(arr)
    ind = [-1] * n_pk
    disc = [-1] * n_pk
    loaded = [-1] * n_pk
    miss = [0] * n_pk
    stat = [-1] * n_pk
    ring = [-1] * L
    n = [0] * n_ruts
    si = [0] * n_ruts
    cq = [deque() for _ in range(n_ruts)]
    ev: list = []
    queue: deque = deque()
    ai = 0
    last = [-10 ** 9] * k
    insys = 0
    summe_n = 0
    in_ring = 0
    t = 0
    fenster = 0
    grenze = (ende if kappe is None else kappe) if bis_leer else ende
    cposl = list(enumerate(cpos))
    sposl = list(enumerate(spos))
    hpush, hpop = heapq.heappush, heapq.heappop
    while t < grenze:
        if bis_leer and in_ring == 0 and not queue and not ev and ai >= n_pk:
            break                                                    # nichts mehr zu tun (auch bei null Paketen)
        if in_ring == 0 and not queue:                               # Leerlauf: auf das nächste Ereignis springen
            nxt_t = grenze
            if ai < n_pk and arr[ai] < nxt_t:
                nxt_t = arr[ai]
            if ev and ev[0][0] < nxt_t:
                nxt_t = ev[0][0]
            if nxt_t > t:
                summe_n += insys * (nxt_t - t)
                t = nxt_t
                if t >= grenze:
                    break
        # 2 fällige Räumungen enden (kleinere Rutschennummer zuerst); das nächste Paket derselben Rutsche beginnt im selben Tick
        while ev and ev[0][0] == t:
            _, c = hpop(ev)
            x = cq[c].popleft()
            loaded[x] = t
            n[c] -= 1
            insys -= 1
            if warm <= t < ende:
                fenster += 1
            if n[c] > 0:
                d = svc[c][si[c]]
                si[c] += 1
                hpush(ev, (t + d, c))
        # 3 Ankünfte dieses Ticks stellen sich an
        while ai < n_pk and arr[ai] == t:
            queue.append(ai)
            ai += 1
            insys += 1
        # 4 Rutschen in der Reihenfolge c = 0 ... : Entnahme, wenn Platz ist, sonst Verpasser
        if in_ring:
            for c, pc in cposl:
                j = (pc - t) % L
                x = ring[j]
                if x >= 0 and pchute[x] == c:
                    if n[c] < q:
                        ring[j] = -1
                        in_ring -= 1
                        disc[x] = t
                        cq[c].append(x)
                        n[c] += 1
                        if n[c] == 1:
                            d = svc[c][si[c]]
                            si[c] += 1
                            hpush(ev, (t + d, c))
                    else:
                        miss[x] += 1
        # 5 Eingabestellen in Indexreihenfolge: Abstand erfüllt, Tray am Ort leer, Schlange nicht leer
        for s, ps in sposl:
            if t - last[s] >= g:
                j = (ps - t) % L
                if ring[j] < 0 and queue:
                    x = queue.popleft()
                    ring[j] = x
                    in_ring += 1
                    ind[x] = t
                    stat[x] = s
                    last[s] = t
        summe_n += insys
        t += 1
        if bis_leer and in_ring == 0 and not queue and not ev and ai >= n_pk:
            break
    leer = in_ring == 0 and not queue and not ev and ai >= n_pk
    return {"ind": ind, "disc": disc, "loaded": loaded, "miss": miss, "stat": stat, "arr": list(arr), "chute_of": list(pchute),
            "fenster": fenster, "summe_n": summe_n, "t_ende": t, "leer": leer, "in_ring": in_ring, "queue": len(queue),
            "n_rutsche": list(n), "insys": insys}


def simuliere(konfig: S.Konfig, zufalls_seed: int, zuord=None) -> dict:
    """Ein Lauf der Konfiguration mit den Zufallsströmen des Zufalls-Seeds. Ergänzt das Ergebnis von `lauf` um die Eingaben (E) und die Konfiguration."""
    E = S.eingaben(konfig, zufalls_seed, zuord)
    par = S.parameter(konfig)
    if konfig.ende is None:
        res = lauf(E, par, konfig.p + C.KAPPE_NACH_P, warm=konfig.warm, bis_leer=True)
    else:
        res = lauf(E, par, konfig.ende, warm=konfig.warm)
    res["E"] = E
    res["par"] = par
    res["konfig"] = konfig
    res["n"] = E["n"]
    return res
