# KERN.md: Beschreibung des Hub-Modells ohne Bezug auf den Code

Diese Datei beschreibt den Kern der Demo `drehkreuz-gesamt-demo` (Paket-Hub, Stück P4) so, dass eine zweite Umsetzung allein aus dem Text dieselben Zahlen liefert,
Bit für Bit: gleiche Ankunftszeiten, gleiche Ziele, gleiche Räumzeiten, gleiche Zeitstempel je Paket. Geprüft wird das (auf den dort genannten Konfigurationen, kein Beweis für alle) durch den Abgleich in Abschnitt 11
(`kern_abgleich_konfigs.json`, `kern_abgleich_erwartet.json`). Das Modell ist ausgedacht (keine Branchendaten); alle Zahlen stehen als Festlegung hier, nicht als Messung.

Alle Rechnungen mit ganzen Zahlen sind exakt. Wo Gleitkomma (IEEE 754 double) vorkommt, steht die Rechenreihenfolge dabei; sie ist Teil der Festlegung.
„Tick“ ist die Zeiteinheit; Zeiten sind ganze Ticks ab 0.

## 1. Parameter und Schnittstelle

Eine Einstellung (`Konfig`) hat diese Felder (Standardwerte in Klammern):

| Feld | Bedeutung |
|---|---|
| `rho` (0,75) | Auslastung der heißesten Rutsche bei Regel G mit Zählgrenze 3; legt die Paketzahl fest, wenn `n` fehlt |
| `n` (leer) | feste Paketzahl; hat Vorrang vor `rho` |
| `p` (20 000) | Länge des Anlieferfensters in Ticks |
| `q` (2) | Plätze je Rutsche, das Paket in Räumung eingeschlossen; 10^9 heißt „unendlich“ (Rutschenbegrenzung aus) |
| `k` (4) | Zahl der Eingabestellen, 1 bis 12 |
| `g` (4) | Mindestabstand zweier Eingaben derselben Stelle in Ticks |
| `r` (24) | mittlere Räumzeit in Ticks |
| `art` ("geo") | Räumzeit "geo" (geometrisch mit Mittel `r`) oder "det" (immer genau `r`) |
| `s` (0,5) | Schiefe der Zielgewichte, 0 = alle gleich |
| `regel` ("G") | Zuordnung Ziel zu Rutsche: G, K, Z, P oder L |
| `zaehlgrenze` (3) | höchste Zahl Ziele je Rutsche bei Regel G |
| `phi` (0) | Anteil der Pakete im Spitzenfenster; 0 heißt: keine Spitze |
| `w` (0,2) | Breite des Spitzenfensters als Anteil von `p` |
| `ende` (leer) | leer: Lauf bis zur Leerung (höchstens bis Tick p + 80 000); sonst Lauf über die Ticks 0 bis ende − 1 |
| `warm` (0) | Beginn des Messfensters für die Zahl der Räumungen |

Schnittstelle: `simuliere(konfig, zufalls_seed)` liefert die Felder aus Abschnitt 8. Der Zufalls-Seed ist eine ganze Zahl ≥ 0 (Rechnung modulo 2^64).
Ein Lauf hängt nur von (Konfiguration, Zufalls-Seed) ab.

Festlegung „Stromtrennung“: Ankunftszeiten, Ziele und Räumzeitfolgen hängen nur vom Zufalls-Seed, `n` (bzw. `rho`, `p`, `r`, `s`), `p`, `phi`, `w` und `art` ab, nie von `regel`, `q`, `k`, `g`.
Die Zuordnung ändert nur, auf welche Rutsche ein Ziel fällt. Die Folge der Räumzeiten einer Rutsche ist ein Anfangsstück: die ersten m Werte hängen nicht davon ab, wie viele gebraucht werden.

## 2. Ring, Orte, Rutschen, Eingabestellen

* Der Ring hat L = 60 Plätze (Trays), nummeriert j = 0 bis 59. Im Tick t steht Tray j am Ort (j + t) mod 60. Ein Ort o wird im Tick t von Tray (o − t) mod 60 eingenommen.
* Es gibt 12 Rutschen c = 0 bis 11 an den Orten cpos[c] = 5 c + 2 (2, 7, 12, ..., 57).
* Eingabestellen j = 0 bis k − 1 stehen an den Orten spos[j] = (5 · R(12 j / k)) mod 60. R ist Rundung auf die nächste ganze Zahl, bei genau .5 auf die gerade Zahl (rein ganzzahlig: q, Rest = Division von 12 j durch k; Rest·2 < k abrunden, > k aufrunden, = k zur geraden).
  Alle Stellenorte sind Vielfache von 5, alle Rutschenorte ≡ 2 mod 5: eine Stelle liegt nie auf dem Ort einer Rutsche, jedes Paket braucht mindestens einen Tick bis zur Rutsche.
* Die Entfernung von Stelle s zur Rutsche c ist d = (cpos[c] − spos[s]) mod 60, immer 1 bis 59. Ein Paket, das im Tick t an der Stelle s auf ein Tray gelegt wird, erreicht den Ort der Rutsche c in den Ticks t + d, t + d + 60, t + d + 120, ...
* 36 Ziele, Ziel d = 0 bis 35; je Rutsche 3 Ziele bei den Regeln K, P, Z (und bei G mit Zählgrenze 3).

## 3. Zufallsströme

Erzeuger: SplitMix64 mit 64-Bit-Zustand. `next_u64`: Zustand = (Zustand + 0x9E3779B97F4A7C15) mod 2^64; z = Zustand; z = ((z xor (z >> 30)) · 0xBF58476D1CE4E5B9) mod 2^64; z = ((z xor (z >> 27)) · 0x94D049BB133111EB) mod 2^64; Ergebnis z xor (z >> 31).

* `random()` = (next_u64 >> 11) / 2^53 (double, Zahl in [0, 1)).
* `below(n)` = next_u64 mod n (ganze Zahl 0 bis n − 1).
* `shuffle(Liste)`: für i von len − 1 abwärts bis 1: j = below(i + 1); Elemente i und j vertauschen.

Ströme je (Zufalls-Seed, Zweck, Nummer): `mische(x)` ist der Ausgabeschritt von SplitMix64 auf x ohne Zustand: z = (x + 0x9E3779B97F4A7C15) mod 2^64, dann die beiden Multiplikationsschritte und das letzte xor wie oben.
Anfangszustand h des Stroms: h = mische(seed mod 2^64); h = mische(h xor (((zweck + 1) · GAMMA) mod 2^64)); h = mische(h xor (((nr + 1) · GAMMA) mod 2^64)), mit GAMMA = 0x9E3779B97F4A7C15.
Der Strom ist SplitMix64 mit Zustand h.

| Zweck | Nummer | Verwendung |
|---|---|---|
| 1 | 0 | Ankunftszeiten |
| 2 | 0 | Ziele der Pakete |
| 3 | c (Rutsche) | Räumzeiten der Rutsche c (nur bei art = "geo") |
| 4 | 0 | Zuordnung Z |
| 5 | | reserviert, nicht benutzt |

## 4. Zielgewichte und Paketzahl

Gewicht des Ziels d: w[d] = ganze Zahl, die 10^9 / (d + 1)^s am nächsten liegt (bei genau .5 zur geraden). Gerechnet mit Dezimalzahlen von 45 Stellen Genauigkeit (decimal), der Exponent s als
Dezimalzahl der kürzesten Darstellung des double (z. B. 0,3 als „0.3“), nicht als binärer Wert. Für s = 0 ist jedes Gewicht 10^9.

Last einer Rutsche = Summe der Gewichte ihrer Ziele. m_G = größte Rutschenlast bei der Zuordnung G mit Zählgrenze 3 (immer 3, unabhängig von `regel` und `zaehlgrenze` der Konfiguration), Summe = Summe aller 36 Gewichte.

Paketzahl bei gegebenem `rho` (und ohne `n`): x = ((rho · p) · Summe) / (r · m_G) (Gleitkomma in genau dieser Reihenfolge; Summe und m_G sind ganze Zahlen, die vor der Rechnung in double umgewandelt werden),
N = floor(x + 0,5). Dasselbe N gilt in allen Zellen eines Experiments (auch bei anderer Regel, anderem q, mit und ohne Spitze). Mit `n` ist N = n.

## 5. Zuordnung Ziel zu Rutsche

* **K**: Ziel d auf Rutsche d div 3 (ganzzahlige Division): die schwersten Ziele 0, 1, 2 gehören zusammen auf Rutsche 0.
* **P**: Ziel d auf Rutsche (5 · (d div 3)) mod 12. Dieselben Rutschenlasten wie K, aber die schweren Rutschen liegen verstreut.
* **Z**: Liste 0, 1, ..., 35, `shuffle` mit dem Strom (Zufalls-Seed, Zweck 4, Nummer 0); an Position i der gemischten Liste steht Ziel perm[i], dieses kommt auf Rutsche i div 3.
* **G**: Ziele in der Reihenfolge (Gewicht absteigend, bei Gleichstand Zielnummer aufsteigend). Jedes Ziel kommt auf die Rutsche mit der kleinsten bisherigen Last unter den Rutschen mit weniger als `zaehlgrenze` Zielen; bei gleicher Last gewinnt die kleinste Rutschennummer. Die Last der Rutsche wird um das Gewicht des Ziels erhöht.
  Ist zaehlgrenze · 12 < 36, ist die Konfiguration ungültig.
* **L**: wie G ohne Zählgrenze.

## 6. Ankünfte, Spitze, Ziele, Räumzeiten

**Ankunftszeiten.** Aus dem Strom (Zufalls-Seed, Zweck 1, Nummer 0) werden N Werte `random()` gezogen (in Ziehungsreihenfolge) und aufsteigend sortiert: u_0 ≤ u_1 ≤ ... Paket i (i = 0, ..., N − 1) ist das Paket mit Rang i in der Ankunftsfolge und
hat die Ankunftszeit a_i = Q(u_i):

* phi = 0 (keine Spitze): x = p · u.
* phi > 0: a = p · (0,5 − w / 2,0); b = p · (0,5 + w / 2,0); Knickwerte F0 = 0,0; F1 = ((1 − phi) · a) / p; F2 = (((1 − phi) · b) / p) + phi; F3 = 1,0; Stützstellen x0 = 0,0; x1 = a; x2 = b; x3 = double(p).
  Für i = 0, 1, 2 der Reihe nach: ist u < F_{i+1}, so ist x = x_i + ((u − F_i) / (F_{i+1} − F_i)) · (x_{i+1} − x_i), Schluss. Trifft keines zu, ist x = double(p).
* Ergebnis a_i = min(floor(x), p − 1). Es gibt also Ankünfte nur in den Ticks 0 bis p − 1, mehrere im selben Tick sind möglich.

**Ziele.** Aus dem Strom (Zufalls-Seed, Zweck 2, Nummer 0): für Paket i = 0, ..., N − 1 in dieser Reihenfolge u = below(Summe der Gewichte); Ziel des Pakets i ist das kleinste d mit u < w[0] + ... + w[d] (höchstens 35).
Das Paket i hat die Rutsche zuord[Ziel_i].

**Räumzeiten.** Je Rutsche c eine Folge: bei "det" immer r. Bei "geo" aus dem Strom (Zufalls-Seed, Zweck 3, Nummer c): jede Räumzeit ist 1 + die Zahl der Ziehungen `below(r)` ≠ 0 vor der ersten Ziehung mit `below(r)` = 0, also die Zahl der Ziehungen bis einschließlich der ersten Null
(für r = 1 immer 1). Die Folge der Rutsche c wird in der Reihenfolge der Räumungsbeginne verbraucht: der m-te begonnene Räumvorgang der Rutsche benutzt den m-ten Wert (m ab 0). Für Rutsche c werden so viele Werte erzeugt, wie Pakete dorthin gehen (Folge als Anfangsstück).

## 7. Ablauf eines Laufs

Anfangszustand: Ring leer, Schlange leer, alle Rutschen leer, t = 0. Eine Räumung hat einen Beginn und ein Ende; `n[c]` ist die Zahl der Pakete in Rutsche c (das in Räumung eingeschlossen).
Jede Rutsche hat genau einen Räumer und eine FIFO-Warteschlange (Reihenfolge der Entnahme vom Ring). `grenze` ist `ende` (wenn gegeben), sonst p + 80 000.

Schleife, solange t < grenze:

0. Ist der Lauf einer „bis zur Leerung“ (ende leer) und nichts mehr zu tun (Ring leer, Schlange leer, keine laufende Räumung, alle Pakete angekommen), Schluss.
   *Leerlauf*: sind Ring und Schlange leer, springt t auf das Minimum aus nächster Ankunftszeit, nächstem Räumungsende und `grenze`; dabei wächst `summe_n` um (Zahl der Pakete im System) · (Sprungweite). Ist t danach ≥ grenze, Schluss.
2. **Räumungsenden.** Alle Räumungen, die im Tick t enden, in der Reihenfolge der Rutschennummer: das Paket ist verladen (`loaded` = t), n[c] sinkt um 1, die Zahl im System sinkt um 1. Liegt t im Messfenster (warm ≤ t < ende, mit ende = grenze, wenn `ende` leer ist), zählt `fenster` um 1 hoch.
   Hat die Rutsche noch Pakete, beginnt die nächste Räumung sofort im selben Tick und endet im Tick t + (nächster Wert der Räumzeitfolge).
3. **Ankünfte.** Alle Pakete mit Ankunftszeit t stellen sich hinten in die gemeinsame FIFO-Schlange (in Rangfolge); die Zahl im System steigt je Paket um 1.
4. **Rutschen**, in der Reihenfolge c = 0 bis 11: Das Tray am Ort cpos[c] ist das Tray j = (cpos[c] − t) mod 60. Liegt auf ihm ein Paket x, dessen Rutsche c ist, dann:
   * ist n[c] < q (auch ein Platz, der in Schritt 2 im selben Tick frei wurde, zählt): das Paket wird entnommen (`disc` = t), das Tray ist frei, das Paket kommt in die Rutsche, n[c] steigt um 1; war die Rutsche vorher leer (n[c] jetzt 1), beginnt die Räumung sofort und endet im Tick t + (nächster Wert der Räumzeitfolge);
   * sonst bleibt das Paket auf dem Tray, `miss` des Pakets steigt um 1 (Verpasser); es kommt nach 60 Ticks wieder vorbei.
5. **Eingabestellen**, in der Reihenfolge s = 0 bis k − 1: ist t − (Tick der letzten Eingabe der Stelle) ≥ g (anfangs „unendlich lange her“), das Tray j = (spos[s] − t) mod 60 leer und die Schlange nicht leer, wird das vorderste Paket der Schlange auf das Tray gelegt: `ind` = t, `stat` = s, letzte Eingabe der Stelle = t.
   Reihenfolge der Stellen: eine Stelle mit kleinerem Index sieht die Schlange zuerst.
6. summe_n wächst um die Zahl der Pakete im System (nach den Schritten 2 bis 5), t wächst um 1. Bei einem Lauf bis zur Leerung: ist nichts mehr zu tun, Schluss (t ist dann der Tick nach dem letzten Ereignis).

Die Reihenfolge der Schritte legt Gleichstände fest: eine Räumung, die im Tick t endet, gibt den Platz im selben Tick t frei, ein im Tick t entnommenes Paket beginnt frühestens im Tick t zu räumen und endet frühestens im Tick t + 1 (jede Räumzeit ist ≥ 1),
ein im Tick t auf das Tray gelegtes Paket wird erst in einem späteren Tick entnommen (Abstand mindestens 1).

## 8. Ergebnisfelder

Je Paket i (Index = Rang der Ankunft): `arr` (Ankunftstick), `chute_of` (Rutsche), `ind` (Tick der Eingabe auf den Ring, −1 wenn nie), `disc` (Tick der Entnahme, −1), `loaded` (Tick der Verladung, −1 wenn nicht verladen), `miss` (Zahl der Verpasser), `stat` (Eingabestelle, −1).
Zähler: `fenster`, `summe_n`, `t_ende`, `leer` (Ring, Schlange, Räumungen leer und alle Pakete angekommen), `in_ring` (Zahl der Pakete auf dem Ring am Ende), `queue` (Länge der Schlange), `n_rutsche` (Liste der n[c]), `insys`.
`simuliere` ergänzt `E` (die Eingaben: `arr`, `chute`, `zd` = Ziel je Paket, `svc` = Räumzeitfolgen, `assign` = Zuordnung, `n`), `par` und `konfig`.
Bei einem Lauf mit `ende` ist der Tick `ende` selbst nicht mehr simuliert (letzter Tick ende − 1); `t_ende` ist dann `ende`.

## 9. Fristen, Kennzahlen, Verdikt

* **Sammelfrist** D = p + δ: ein Paket ist verspätet, wenn `loaded` < 0 (nicht verladen) oder `loaded` > D. Der Lauf muss mindestens bis Tick D + 1 gehen (`ende` ≥ D + 1).
* **Paketbezogene Frist** mit Spielraum τ: verspätet, wenn nicht verladen oder `loaded` − `arr` > τ. Der Lauf geht bis zur Leerung.
* Verspätungsanteil in Pp (Prozentpunkten aller Pakete): 100 · (verspätete Pakete) / N.
* **Vier Zellen** je Zufalls-Seed: F|Bezug (ohne Spitze, Zuordnung Bezug), S|Bezug (mit Spitze, Bezug), F|Regel, S|Regel. N ist in allen vier gleich. V_G = Anteil der Zelle F|Bezug; V_S = Anteil(S|Bezug) − V_G; V_Z = Anteil(F|Regel) − V_G; V_SZ = Anteil(S|Regel) − V_G.
  W = V_SZ − V_S − V_Z (ganzzahlig gerechnet: (c_SZ − c_S − c_Z + c_G) / N · 100). Positiv: der gemeinsame Verlust ist größer als die Summe der Einzelverluste.
* Mittel über die Zufalls-Seeds, Standardfehler SE = Stichprobenabweichung (n − 1) / sqrt(n); bei n = 1 ist SE nicht definiert (nan).
* **Signifikant**: |W| ≥ 1 Pp und |W| ≥ 2 SE.
* **Bezug G oder L**: für die Zelle F|X mit X = G oder L (L: LPT ohne Zählgrenze). Identität: W_L − W_G = V_S(G) − V_S(L) (aus ganzen Zahlen).
* **Überdeckungsanteil** λ = −W_X / min(L_E, L_Z), mit den Einzelverlusten L_E = V_S, L_Z = V_Z. λ = 0 heißt additiv, λ = 1 Minimum-Struktur. Klassen: *Boden*, wenn min(L_E, L_Z) < 2 %; sonst *Minimum-nah* bei λ − 2 SE > 0,5, *Summe-nah* bei λ + 2 SE < 0,5, sonst *offen*.
* Durchsatz = `fenster` / (ende − warm).

## 10. Fluid-Rechnung (Orakel ohne Ring)

Je Rutsche mit N_c Paketen (N_c = N mal Anteil der Rutsche an den Gewichten): bis zur Frist abgefertigt = min(N_c, min über die Knickpunkte t ≤ T_m von N_c · F(t) + (T_m − t) / r), verspätet = N_c − abgefertigt (nicht negativ).
F ist die Verteilungsfunktion der Ankünfte (stückweise linear mit den Knickpunkten 0, a, b, p). T_m = p + δ − 30 (30 = Laufzeit L/2 vom Ring zur Rutsche). Das Orakel nutzt weder den Ring noch einen Zufallsstrom der Ankünfte; die Rutschenanteile kommen aus der Zuordnung.
Exakte Fassung mit Brüchen: `dkg_fluid.*_bruch`.

## 11. Abgleich für die zweite Umsetzung

Dateien im Demo-Ordner: `kern_abgleich_konfigs.json` (Liste von Einträgen `{id, konfig, zufalls_seed}`) und `kern_abgleich_erwartet.json` (je Eintrag `n`, `assign`, `hash`, `zaehler`, `erste`). 240 Konfigurationen, Zufalls-Seeds 7000 bis 7239 (nicht im Bereich 11400 bis 11499 der Messreihen).
Sie decken ab: Regeln G, K, Z, P, L; Zählgrenze 3, 4, 6; q = 1, 2, 3, 4, unendlich; Spitze aus und an (phi 0,3 bis 1,0; w 0,05 bis 1,0); Räumzeit geometrisch und konstant (r = 8, 12, 24, 40); k = 1 bis 6; g = 1 bis 6; s = 0, 0,3, 0,5, 0,6, 0,9, 1,2;
Lauf bis zur Leerung, Lauf bis zu einem Tick, Messfenster; ρ- und N-Modus (auch N = 0, 1, 2); Überlast (ρ bis 1,3); Läufe, die nicht leer enden.

Prüfsumme eines Feldes: SHA-256 (hexadezimal, klein) des UTF-8-Textes aus den Dezimaldarstellungen der ganzen Zahlen, getrennt durch „,“ ohne Leerzeichen. Bei `svc` (12 Folgen): die Folgen mit „;“ getrennt (jede Folge wie oben; eine leere Folge ist der leere Text).
Ein Feld ohne Einträge hat die Prüfsumme des leeren Textes. Erfasste Felder: `arr`, `zd`, `chute`, `svc`, `ind`, `disc`, `loaded`, `miss`, `stat` (je Paket in Indexreihenfolge). `assign` steht als Liste (36 Zahlen), `zaehler` mit `fenster`, `summe_n`, `t_ende`, `leer`, `in_ring`, `queue`, `n_rutsche`, `insys`;
`erste` sind die Zeilen [arr, chute, ind, disc, loaded, miss, stat] der ersten bis zu fünf Pakete.
Ein Konfigurationseintrag enthält alle Felder aus Abschnitt 1 (`rho` oder `n` ist leer = null; `q` unendlich ist 1000000000). Die Datei kann mit `python tools/kern_abgleich.py erzeugen` neu geschrieben, mit `pruefen` verglichen werden; ändert sich der Kern absichtlich, ändern sich diese Dateien und die Prüfsummen in `tests/kern_pruefsummen.json`.

## 12. Festlegungen und bekannte Eigenheiten

* Die Plan-Erwartung, bei ρ = 0,75 kämen etwa 1 500 Pakete, stimmt nicht: mit den Festlegungen aus Abschnitt 4 sind es etwa 5 000 (P = 20 000, r = 24, s = 0,5, Zählgrenze 3).
* phi = 0 bedeutet „keine Spitze“, auch wenn `w` gesetzt ist: die Ankünfte hängen dann nicht von `w` ab.
* Der Zufallsgenerator und die Zielgewichte sind ganzzahlig definiert (keine Funktionen der C-Bibliothek), damit Windows und Linux dieselben Folgen geben.
* Der Takt der Reihe (`dkg_takt.py`, Kopie von `ts_takt.py`) wird nur für die zweite Umsetzung des Rings in der Abschaltprüfung (SimPy) benutzt, nicht vom Kern; die Laufzeitumgebung der App braucht SimPy nicht.
* Die Zuordnungstabellen G, K, P, L stimmen mit der Vormessung (`hub_sim.zuordnung`) überein; die Regel Z hat dort einen anderen Zufallsgenerator und stimmt nur in der Struktur überein (drei Ziele je Rutsche).

## 13. Präzisierungen

Die folgenden Punkte stammen aus der blinden Zweitumsetzung (`kern_zweit/LUECKEN.md`): Stellen, an denen die Abschnitte 1 bis 12 mehrdeutig oder unvollständig waren. Sie **ergänzen** den Text und ändern keine Festlegung; der Kern rechnet so, wie sie es beschreiben.

1. **Aufbau der Abgleichsdateien (Abschnitt 11):** `kern_abgleich_erwartet.json` ist eine Liste von Einträgen mit `id`. `hash` ist ein Wörterbuch Feldname → SHA-256 (Felder `arr`, `zd`, `chute`, `svc`, `ind`, `disc`, `loaded`, `miss`, `stat`); `zaehler` ist ein Wörterbuch mit den acht genannten Namen; `leer` ist ein Wahrheitswert (true oder false), nicht 0 oder 1; `erste` ist eine Liste von Zeilen.
2. **Räumzeitfolge bei `art` = "det":** Sie ist nicht leer, sondern besteht aus der Zahl `r`, so oft wiederholt, wie Pakete zur Rutsche gehen (wie bei "geo" ein Anfangsstück der Länge „Zahl der Pakete der Rutsche“).
3. **Länge der Räumzeitfolge einer Rutsche:** Sie ist gleich der Zahl der Pakete mit dieser Rutsche, auch wenn der Lauf wegen `ende` nicht alle verbraucht; eine Rutsche ohne Pakete hat die leere Folge.
4. **Zielgewichte (Abschnitt 4), Rechenreihenfolge:** Erst die Potenz (d+1)^s im 45-stelligen Dezimalkontext (`Decimal(repr(s))` als Exponent), dann 10^9 geteilt durch diese Potenz im selben Kontext, dann Rundung zur nächsten ganzen Zahl (bei genau .5 zur geraden). Ein anderer Rechenweg, etwa 10^9 · (d+1)^(−s), kann in der letzten Stelle abweichen.
5. **Paketzahl:** `r · m_G` wird als Produkt der ganzen Zahl r mit m_G als double gerechnet (nicht als ganze Zahl vor der Umwandlung; das Ergebnis ist hier dasselbe, weil beide Wege exakt sind). m_G ist die größte Rutschenlast der Zuordnung G mit Zählgrenze 3; die Last einer Rutsche ist die Summe der ganzzahligen Gewichte ihrer Ziele.
6. **Stellenorte, Rundung bei genau .5:** „Zur geraden Zahl“ bezieht sich auf R(12 j / k): gerade ist der gerade Wert unter q und q+1, nicht eine gerade Ortszahl 5·R.
7. **Zuordnung Z:** An Position i der Permutation steht das Ziel `perm[i]`; es kommt auf die Rutsche i div 3, also `zuord[perm[i]] = i div 3`.
8. **Zuordnung L und G, Gleichstände:** Bei gleicher Last gewinnt die kleinste Rutschennummer, auch bei L (dort „wie G ohne Zählgrenze“). Bei G sind Rutschen mit Zielzahl gleich Zählgrenze ausgeschlossen; ist `zaehlgrenze` · 12 < 36, ist die Konfiguration ungültig (Fehler). `zaehlgrenze` wirkt nur bei G.
9. **Spitzenprofil (Abschnitt 6):** `(1 − phi) · a` wird als Produkt in dieser Reihenfolge gerechnet und durch `p` als double geteilt. Trifft u keinen Abschnitt (Fälle mit F_i gleich F_{i+1} werden übersprungen, weil dort `u < F_{i+1}` nie wahr ist), ist x = `p` als double. Bei w = 1 oder phi = 1 tritt keine Division durch 0 auf.
10. **Nummerierung des Ablaufs (Abschnitt 7):** Schritt 1 fehlt in der Zählung; er ist die Drehung des Rings und steckt in der Formel „Tray j steht im Tick t am Ort (j + t) mod 60“, ohne eigene Rechnung.
11. **Leerlauf (Schritt 0):** „Ring und Schlange leer“ heißt: kein Paket auf einem Tray und keine Warteschlange; laufende Räumungen und künftige Ankünfte stören nicht. Die Prüfung „nichts mehr zu tun“ (nur bei `ende` leer) kommt vor dem Leerlauf-Sprung, beide am Anfang jedes Schleifendurchlaufs. Der Sprung geht nur nach vorn (Ziel > t); ist das Minimum gleich t, geschieht nichts, und der Tick läuft normal. `summe_n` wächst um `insys` · Sprungweite, mit `insys` als Zahl im System zu Beginn des Sprungs.
12. **`t_ende`:** Bei Lauf bis zur Leerung ist `t_ende` der Wert von t beim Abbruch (nach dem letzten Tick, einschließlich des +1 aus Schritt 6). Bei gesetztem `ende` ist `t_ende` das t nach dem Schleifenende, also `ende` für `ende` ≥ 1 (für `ende` ≤ 0, das in den Konfigurationen nicht vorkommt, wäre es 0). Erreicht ein Lauf ohne `ende` die Grenze p + 80 000, ist `t_ende` = p + 80 000.
13. **Messfenster:** Bei leerem `ende` ist die obere Grenze p + 80 000 (= `grenze`), also ohne praktische Wirkung; die Bedingung lautet `warm` ≤ t < Obergrenze.
14. **„Letzte Eingabe der Stelle“ anfangs „unendlich lange her“:** Der Abstand erfüllt jedes g; der Startwert ist −10^18.
15. **Eingabe in einem Tick:** Eine Stelle gibt höchstens ein Paket je Tick. Die Prüfung „Tray leer“ geschieht erst nach den Entnahmen von Schritt 4 desselben Ticks (die Stellenorte liegen nie auf Rutschenorten, die Reihenfolge hat deshalb keine Wirkung). `queue` im Ergebnis ist die Länge der Schlange am Ende.
16. **Ergebnisfelder `leer` und `in_ring` bei `ende`:** `leer` folgt aus dem Endzustand (Ring leer, Schlange leer, keine Räumung, alle Pakete angekommen); `in_ring` ist die Zahl der belegten Trays am Ende.
17. **Konfiguration mit `n` = 0 (kein Paket):** Der Lauf hat keine Pakete; Ankunfts-, Ziel- und Räumzeitströme werden nicht gezogen; alle Hashes des Ergebnisses sind die des leeren Textes.
18. **Standardwerte bei fehlenden Feldern:** `simuliere` füllt fehlende Felder mit den Standardwerten aus Abschnitt 1 und lässt ein vorhandenes `null` (etwa bei `n` oder `ende`) als „leer“ stehen; sind `rho` und `n` beide leer, wird kein Standard nachgetragen.
