"""Protokollprüfer: prüft einen Lauf nur aus den Zeitstempeln (Eingabe, Entnahme, Verladung, Verpasser je Paket) und den Eingaben (Ankünfte, Rutschen,
Räumzeitfolgen); benutzt den Code des Simulators nicht (Nachbau von `pruefer.py` der Vormessung).
Geprüft: Reihenfolge der Zeitstempel, Bilanz, Ortsarithmetik der Runden, Tray-Belegung ohne Überlappung, Rutschenbelegung höchstens q, jeder Verpasser nur bei voller
Rutsche, Räumzeit aus der Folge, Eingaben in Ankunftsfolge mit Mindestabstand, Arbeitsvollständigkeit der Stellen, Little-Identität (bei Läufen bis zur Leerung)."""
from bisect import bisect_left, bisect_right



def pruefe(E, par, res, hoechstens=8):
    L, C, k, g, q = par["L"], par["C"], par["k"], par["g"], par["q"]
    cpos, spos = par["cpos"], par["spos"]
    arr, pchute, svc = E["arr"], E["chute"], E["svc"]
    ind, disc, loaded, miss, stat = res["ind"], res["disc"], res["loaded"], res["miss"], res["stat"]
    Tend = res["t_ende"]
    N = len(ind)
    fund = []

    def melde(text):
        if len(fund) < hoechstens:
            fund.append(text)

    # 1 Reihenfolge der Zeitstempel und Bilanz
    n_arr = n_load = n_queue = n_ring = n_chute = 0
    for i in range(N):
        if arr[i] < Tend:
            n_arr += 1
            if ind[i] < 0:
                n_queue += 1
            elif disc[i] < 0:
                n_ring += 1
            elif loaded[i] < 0:
                n_chute += 1
            else:
                n_load += 1
        else:
            if ind[i] >= 0 or disc[i] >= 0 or loaded[i] >= 0 or miss[i]:
                melde("Paket %d vor seiner Ankunft bewegt" % i)
        if ind[i] >= 0 and ind[i] < arr[i]:
            melde("Paket %d vor Ankunft eingegeben" % i)
        if disc[i] >= 0 and not disc[i] > ind[i] >= 0:
            melde("Paket %d Entnahme nicht nach Eingabe" % i)
        if loaded[i] >= 0 and not loaded[i] > disc[i] >= 0:
            melde("Paket %d Verladung nicht nach Entnahme" % i)
    if n_arr != n_load + n_queue + n_ring + n_chute:
        melde("Bilanz")
    if n_queue != res["queue"]:
        melde("Schlange: Zeitstempel %d, Zähler %d" % (n_queue, res["queue"]))
    if n_ring != res["in_ring"]:
        melde("Ring: Zeitstempel %d, Zähler %d" % (n_ring, res["in_ring"]))
    if n_chute != sum(res["n_rutsche"]):
        melde("Rutschen: Zeitstempel %d, Zähler %d" % (n_chute, sum(res["n_rutsche"])))
    # 2 Ortsarithmetik der Runden
    for i in range(N):
        if ind[i] < 0:
            continue
        c = pchute[i]
        dist = (cpos[c] - spos[stat[i]]) % L
        if dist == 0:
            melde("Ort gleich")
            continue
        if disc[i] >= 0:
            if disc[i] - ind[i] != dist + L * miss[i]:
                melde("Paket %d: Entnahme nach %d Ticks, erwartet %d bei %d Verpassern"
                      % (i, disc[i] - ind[i], dist + L * miss[i], miss[i]))
        else:
            # alle bisherigen Durchfahrten verpasst: Durchfahrten bei ind+dist+L*j <= Tend-1
            erw = 0 if ind[i] + dist > Tend - 1 else (Tend - 1 - ind[i] - dist) // L + 1
            if miss[i] != erw:
                melde("Paket %d: %d Verpasser, erwartet %d" % (i, miss[i], erw))
    # 3 Tray-Belegung ohne Überlappung
    tray = {}
    for i in range(N):
        if ind[i] >= 0:
            j = (spos[stat[i]] - ind[i]) % L
            tray.setdefault(j, []).append((ind[i], disc[i] if disc[i] >= 0 else 10 ** 12, i))
    tray_start = {}
    tray_iv = {}
    for j, lst in tray.items():
        lst.sort()
        for a, b in zip(lst, lst[1:]):
            if not b[0] > a[1]:
                melde("Tray %d doppelt belegt: Pakete %d und %d" % (j, a[2], b[2]))
        tray_iv[j] = lst
        tray_start[j] = [x[0] for x in lst]
    # 4 Rutschenbelegung und 5 Räumzeit
    for c in range(C):
        pk = [i for i in range(N) if disc[i] >= 0 and pchute[i] == c]
        pk.sort(key=lambda i: disc[i])
        dl = [disc[i] for i in pk]
        ll = sorted(loaded[i] for i in pk if loaded[i] >= 0)
        if len(set(dl)) != len(dl):
            melde("Rutsche %d: zwei Entnahmen im selben Tick" % c)
        for idx, i in enumerate(pk):
            t = disc[i]
            vorher = bisect_left(dl, t) - bisect_right(ll, t)      # Entnahmen < t minus Verladungen <= t
            if not (0 <= vorher < q):
                melde("Rutsche %d Tick %d: Belegung vor Entnahme %d bei q=%d" % (c, t, vorher, q))
            start = t if idx == 0 else max(t, loaded[pk[idx - 1]] if loaded[pk[idx - 1]] >= 0 else 10 ** 12)
            if loaded[i] >= 0:
                if loaded[i] != start + svc[c][idx]:
                    melde("Rutsche %d Paket %d: Räumzeit %d, Strom %d" % (c, i, loaded[i] - start, svc[c][idx]))
            else:
                if start + svc[c][idx] < Tend and start < 10 ** 12:
                    melde("Rutsche %d Paket %d: müsste vor Laufende verladen sein" % (c, i))
        # jeder Verpasser nur bei voller Rutsche
        for i in range(N):
            if pchute[i] == c and ind[i] >= 0 and miss[i] > 0:
                dist = (cpos[c] - spos[stat[i]]) % L
                for jj in range(miss[i]):
                    t = ind[i] + dist + L * jj
                    vorher = bisect_left(dl, t) - bisect_right(ll, t)
                    if vorher != q:
                        melde("Verpasser Paket %d Tick %d bei Belegung %d (q=%d)" % (i, t, vorher, q))
    # 6 Eingaben: FIFO, Abstand, arbeitsvollständig
    ins = [i for i in range(N) if ind[i] >= 0]
    if ins != list(range(len(ins))):
        melde("Eingaben nicht als Anfangsstück der Ankunftsfolge")
    for a, b in zip(ins, ins[1:]):
        if ind[b] < ind[a]:
            melde("Eingabe nicht in Ankunftsfolge")
            break
    for s in range(k):
        ts = sorted(ind[i] for i in ins if stat[i] == s)
        for a, b in zip(ts, ts[1:]):
            if b - a < g:
                melde("Stelle %d: Abstand %d < g" % (s, b - a))
    # Arbeitsvollständigkeit: wo Tray leer, Abstand erfüllt und Schlange nicht leer, wird eingegeben
    ind_s = [sorted(ind[i] for i in ins if stat[i] == s) for s in range(k)]
    ind_alle = sorted(ind[i] for i in ins)
    arr_sorted = sorted(arr)
    last = [-10 ** 9] * k
    zeiger = [0] * k
    for t in range(Tend):
        # Zahl der bis t Angekommenen (arr <= t) minus bereits Eingegebene (vor diesem Stellenschritt)
        angekommen = bisect_right(arr_sorted, t)
        eingegeben = bisect_left(ind_alle, t)
        for s in range(k):
            ist_eingabe = zeiger[s] < len(ind_s[s]) and ind_s[s][zeiger[s]] == t
            if ist_eingabe:
                last[s] = t
                zeiger[s] += 1
                eingegeben += 1
                continue
            if t - last[s] >= g and angekommen > eingegeben:
                j = (spos[s] - t) % L
                lst = tray_iv.get(j)
                frei = True
                if lst:
                    p = bisect_right(tray_start[j], t) - 1
                    if p >= 0 and lst[p][1] >= t:
                        frei = False
                if frei:
                    melde("Stelle %d Tick %d: Tray frei, Schlange nicht leer, trotzdem keine Eingabe" % (s, t))
                    break
        if len(fund) >= hoechstens:
            break
    # 7 Little-Identität (nur wenn der Lauf leer endete)
    if res.get("leer"):
        s = sum(loaded[i] - arr[i] for i in range(N))
        if s != res["summe_n"]:
            melde("Little: Summe Verweildauer %d, Summe Zahl im System %d" % (s, res["summe_n"]))
    return fund
