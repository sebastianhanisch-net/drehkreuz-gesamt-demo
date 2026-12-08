"""Zweitumsetzung: Zufallsquelle nach KERN.md Abschnitt 3 (SplitMix64, Ströme je Zufalls-Seed, Zweck, Nummer)."""

M64 = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15


def mische(x):
    z = (x + GAMMA) & M64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
    return z ^ (z >> 31)


class Strom:
    def __init__(self, zustand):
        self.z = zustand & M64

    def next_u64(self):
        self.z = (self.z + GAMMA) & M64
        z = self.z
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def random(self):
        return (self.next_u64() >> 11) / 9007199254740992.0  # 2**53

    def below(self, n):
        return self.next_u64() % n

    def shuffle(self, liste):
        for i in range(len(liste) - 1, 0, -1):
            j = self.below(i + 1)
            liste[i], liste[j] = liste[j], liste[i]


def strom(seed, zweck, nr):
    h = mische(seed & M64)
    h = mische(h ^ (((zweck + 1) * GAMMA) & M64))
    h = mische(h ^ (((nr + 1) * GAMMA) & M64))
    return Strom(h)
