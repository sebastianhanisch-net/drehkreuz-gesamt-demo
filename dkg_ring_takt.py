"""Zweite Umsetzung desselben Modells auf dem UNVERÄNDERTEN Kern-Takt des Containerterminals (dkg_takt.py, Prüfsumme gleich dem Original): Takt (Uhr, Reihenfolge je Zeitpunkt,
Geräte mit einer Dauer zugleich) und Plaetze (Rutschenkapazität q). Der Ring ist ein Gerät (Klasse 0) mit Dauer 1, jede Rutsche ein Räumer (Klasse 1), die Ankünfte ein Gerät
(Klasse 2). Nachbau von `hub_takt.py` der Vormessung; nur die Tests und der Abgleich benutzen diese Datei, die App nicht (sie braucht SimPy)."""

from collections import deque

from dkg_takt import Plaetze, Takt

KL_RING, KL_RAEUMER, KL_ANKUNFT = 0, 1, 2


class HubTakt:
    def __init__(self, E, par, Tend):
        self.L, self.C, self.k, self.g, self.q = par["L"], par["C"], par["k"], par["g"], par["q"]
        self.cpos, self.spos = par["cpos"], par["spos"]
        self.arr, self.pchute, self.svc = E["arr"], E["chute"], E["svc"]
        self.Tend = Tend
        N = len(self.arr)
        self.takt = Takt()
        self.plaetze = [Plaetze(self.takt, self.q) for _ in range(self.C)]
        self.ring = [-1] * self.L
        self.cq = [deque() for _ in range(self.C)]
        self.si = [0] * self.C
        self.busy = [False] * self.C
        self.queue = deque()
        self.last = [-10 ** 9] * self.k
        self.ind = [-1] * N
        self.disc = [-1] * N
        self.loaded = [-1] * N
        self.miss = [0] * N
        self.stat = [-1] * N
        self.erledigt = False

    # Prozesse
    def _ring(self):
        t = 0
        while t < self.Tend - 1:
            yield self.takt.nach(1, KL_RING, 0)
            t += 1

    def _ankuenfte(self):
        vorher = 0
        for i, a in enumerate(self.arr):
            yield self.takt.nach(a - vorher, KL_ANKUNFT, 0)
            vorher = a
            self.queue.append(i)

    def _raeumer(self, c, ereignis):
        yield ereignis
        x = self.cq[c].popleft()
        if self.takt.jetzt < self.Tend:
            self.loaded[x] = self.takt.jetzt
        self.plaetze[c].raeumen()
        self.busy[c] = False

    # Modellschnittstelle des Takts
    def sofortige_uebergaenge(self):
        if self.erledigt:
            return False
        self.erledigt = True
        t = self.takt.jetzt
        if t >= self.Tend:
            return False
        L = self.L
        for c in range(self.C):
            j = (self.cpos[c] - t) % L
            x = self.ring[j]
            if x >= 0 and self.pchute[x] == c:
                if self.plaetze[c].frei > 0:
                    self.ring[j] = -1
                    self.disc[x] = t
                    self.plaetze[c].belegen()
                    self.cq[c].append(x)
                else:
                    self.miss[x] += 1
        for s in range(self.k):
            if t - self.last[s] >= self.g:
                j = (self.spos[s] - t) % L
                if self.ring[j] < 0 and self.queue:
                    x = self.queue.popleft()
                    self.ring[j] = x
                    self.ind[x] = t
                    self.stat[x] = s
                    self.last[s] = t
        return True

    def beginne(self):
        getan = False
        for c in range(self.C):
            if self.cq[c] and not self.busy[c]:
                d = self.svc[c][self.si[c]]
                self.si[c] += 1
                self.busy[c] = True
                self.takt.starte(self._raeumer(c, self.takt.nach(d, KL_RAEUMER, c)))
                getan = True
        return getan

    def zeitpunkt_erledigt(self):
        self.erledigt = False


def lauf_takt(E, par, Tend):
    m = HubTakt(E, par, Tend)
    m.takt.starte(m._ring())
    m.takt.starte(m._ankuenfte())
    m.takt.laufe(m)
    return {"ind": m.ind, "disc": m.disc, "loaded": m.loaded, "miss": m.miss, "stat": m.stat}
