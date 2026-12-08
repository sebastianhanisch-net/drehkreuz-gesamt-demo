"""Zweitumsetzung: Takt-Schleife nach KERN.md Abschnitt 7 und Ergebnisfelder nach Abschnitt 8."""

L = 60
C = 12
CPOS = [5 * c + 2 for c in range(C)]
UNEND = float("inf")


def stellenorte(k):
    orte = []
    for j in range(k):
        q, rest = divmod(12 * j, k)
        if rest * 2 < k:
            r = q
        elif rest * 2 > k:
            r = q + 1
        else:
            r = q if q % 2 == 0 else q + 1
        orte.append((5 * r) % 60)
    return orte


def laufe(p, q, k, g, ende, warm, arr, chute_of, svc):
    """Führt die Schleife aus. arr, chute_of: je Paket; svc: 12 Folgen. Liefert ein Wörterbuch der Ergebnisfelder."""
    N = len(arr)
    spos = stellenorte(k)
    grenze = ende if ende is not None else p + 80000
    ende_eff = grenze  # Ende des Messfensters
    bis_leerung = ende is None

    ind = [-1] * N
    disc = [-1] * N
    loaded = [-1] * N
    miss = [0] * N
    stat = [-1] * N

    ring = [-1] * L          # Tray j -> Paket oder -1
    in_ring = 0
    schlange = []            # FIFO als Liste mit Lesezeiger
    qkopf = 0
    rut = [[] for _ in range(C)]   # Pakete je Rutsche (Reihenfolge der Entnahme)
    rkopf = [0] * C
    nc = [0] * C
    cend = [None] * C
    zeiger = [0] * C
    letzte = [-10 ** 18] * k
    naechste = 0             # Index des nächsten noch nicht angekommenen Pakets
    insys = 0
    fenster = 0
    summe_n = 0
    t = 0

    def nichts_mehr():
        return (in_ring == 0 and len(schlange) - qkopf == 0 and naechste == N
                and all(e is None for e in cend))

    while t < grenze:
        if bis_leerung and nichts_mehr():
            break
        if in_ring == 0 and len(schlange) - qkopf == 0:
            na = arr[naechste] if naechste < N else UNEND
            ne = min((e for e in cend if e is not None), default=UNEND)
            ziel = min(na, ne, grenze)
            if ziel > t:
                summe_n += insys * (ziel - t)
                t = ziel
            if t >= grenze:
                break
        # Schritt 2: Räumungsenden
        for c in range(C):
            if cend[c] == t:
                x = rut[c][rkopf[c]]
                rkopf[c] += 1
                loaded[x] = t
                nc[c] -= 1
                insys -= 1
                if warm <= t < ende_eff:
                    fenster += 1
                if nc[c] > 0:
                    cend[c] = t + svc[c][zeiger[c]]
                    zeiger[c] += 1
                else:
                    cend[c] = None
        # Schritt 3: Ankünfte
        while naechste < N and arr[naechste] == t:
            schlange.append(naechste)
            naechste += 1
            insys += 1
        # Schritt 4: Rutschen
        for c in range(C):
            j = (CPOS[c] - t) % L
            x = ring[j]
            if x >= 0 and chute_of[x] == c:
                if nc[c] < q:
                    disc[x] = t
                    ring[j] = -1
                    in_ring -= 1
                    rut[c].append(x)
                    nc[c] += 1
                    if nc[c] == 1:
                        cend[c] = t + svc[c][zeiger[c]]
                        zeiger[c] += 1
                else:
                    miss[x] += 1
        # Schritt 5: Eingabestellen
        for s in range(k):
            if t - letzte[s] >= g:
                j = (spos[s] - t) % L
                if ring[j] < 0 and len(schlange) - qkopf > 0:
                    x = schlange[qkopf]
                    qkopf += 1
                    ring[j] = x
                    in_ring += 1
                    ind[x] = t
                    stat[x] = s
                    letzte[s] = t
        # Schritt 6
        summe_n += insys
        t += 1

    return {
        "ind": ind, "disc": disc, "loaded": loaded, "miss": miss, "stat": stat,
        "fenster": fenster, "summe_n": summe_n, "t_ende": t,
        "leer": bool(in_ring == 0 and len(schlange) - qkopf == 0 and naechste == N
                     and all(e is None for e in cend)),
        "in_ring": in_ring, "queue": len(schlange) - qkopf,
        "n_rutsche": list(nc), "insys": insys,
    }
