# BAUSTAND `drehkreuz-gesamt-demo` (Stück P4, Linie Paket-Hub)

Stand: 2026-12-08, Abschnitt S0 „Kern“ abgeschlossen (alles lokal; nichts committet, kein Repo, kein Push, kein Deploy, keine Website-Einbindung, kein Eintrag in `suche-index.json`; `git init -b main` ist erfolgt).
Claim `hub-p4` gesetzt (Freigabe `release` erst am Ende von S4).

## 1. Hypothesen vor dem Messen

`BAU_HYPOTHESEN.md` wurde vor dem Kern geschrieben und danach nicht mehr geändert.
SHA-256 (Zeilenenden LF): `75370badd567c412c306542fdead836e9d7f00c87ddbeb73363c9f940e61268c`.
Nach allen Messläufen von S0 (Vorprobe K9, Fluid K10, Laufzeit K11, voller Testlauf) erneut berechnet: gleicher Wert. Vor dem ersten Lauf von S2 und nach dem vollen Testlauf von S2 ebenfalls nachgerechnet: gleicher Wert (75370badd567…). Die Kernhypothesen K1 bis K11 stehen in Abschnitt 4, die Hypothesen A1 bis A17 in Abschnitt 7.

## 2. Stand der Dateien (S0)

* Kern (`dkg_*.py`): `dkg_takt.py` (Byte-Kopie von `terminalsimulation-planung\kern_simpy\ts_takt.py`), `dkg_rng.py` (Vorlage plus `strom(Zufalls-Seed, Zweck, Nummer)`), `dkg_constants.py`, `dkg_scenario.py` (Konfiguration, Gewichte, Zuordnung G/K/Z/P/L, Eingaben),
  `dkg_algorithm.py` (Ring-Simulator, `simuliere(konfig, zufalls_seed)`), `dkg_pruefer.py` (Protokollprüfer aus Zeitstempeln), `dkg_vorgaenger.py` (Lindley), `dkg_ring_takt.py` (zweite Umsetzung auf dem Takt, nur Tests und Abschaltprüfung),
  `dkg_fluid.py` (Brüche und Gleitkomma), `dkg_evaluation.py` (Fristen, Statistik, `verdikt_w`, `zaehlung`, `ueberdeckung`), `dkg_experiment.py` (Vier-Zellen-Rechnung, Fristen), `dkg_abschaltung.py` (Abschaltprüfung).
* `KERN.md` (Beschreibung ohne Bezug auf den Code, Abschnitt 11: Abgleich), `kern_abgleich_konfigs.json` (240 Konfigurationen, Zufalls-Seeds 7000 bis 7239), `kern_abgleich_erwartet.json`, `tools/kern_abgleich.py` (`summen`, `erzeugen`, `pruefen`), `tests/kern_pruefsummen.json`.
* `app.py` ist ein Platzhalter (Titel, Regler für die Paketzahl, das Handbeispiel Teil A live, Fußzeile); README bleibt das Gerüst. Beides gehört zu S3. Vom Gerüst entfernt: `dkg_presets.py`, `dkg_visualization.py` und die Tests dazu (Platzhalter-Orakel-Test ersetzt durch drei echte).
* Die Laufzeitumgebung der App braucht SimPy nicht: außer `dkg_ring_takt.py`, `dkg_takt.py` und `dkg_abschaltung.py` (nur Tests) bindet kein Modul SimPy oder den Takt ein (`test_kern_ohne_simpy.py`). `requirements.txt` führt `simpy>=4.1` trotzdem auf, weil der Plan den kopierten Takt festlegt; S3 entscheidet, ob die Zeile für die App bleibt.

## 3. Tests (selbst ausgeführt, Windows, Python 3.14.6 im Test-venv, `OMP_NUM_THREADS=1`)

`pytest drehkreuz-gesamt-demo\tests -q -x`: **266 bestanden, 0 fehlgeschlagen, 0 übersprungen** (rund 76 s). `ruff check --select E9,F,E7,E4` ohne Befund.

| Datei | Inhalt |
|---|---|
| `test_handwerte.py` | alle 55 Prüfungen von `handbeispiele_P4.py` (Zähltest `test_55_pruefungen`), Gegenprobe, Vergleich Zahl für Zahl mit dem Planungsskript (überspringt sich, wenn es fehlt) |
| `test_abschaltung.py` | Abschaltprüfung: 240 Konfigurationen, 40 Schalterstellungen, Prüfarten T, Pr, V, S, Z, Negativkontrollen (Abschnitt 5) |
| `test_vormessung_gleich.py` | K1 (Kern gegen `hub_sim.lauf`, 300 Konfigurationen, beide Modi), K7 (Zuordnungstabellen); überspringt sich ohne Vormessung |
| `test_oracle_lindley.py`, `test_oracle_fluid.py`, `test_oracle_ueberdeckung.py` | Orakel: Lindley (≥ 200 Konfigurationen, Negativkontrolle), Fluid (K10, Brüche gegen Gleitkomma), Überdeckungsanteil gegen Mengenzählung |
| `test_protokollpruefer.py` | 0 Funde auf 90 Läufen, sechs absichtlich verfälschte Läufe, alle gefunden; Little-Identität und Bilanz |
| `test_stromtrennung.py`, `test_zufall.py` | Stromtrennung (Spitze, Zuordnung, q, k, g ändern keine Eingabe), RNG-Eigenschaften, bekannte SplitMix64-Folge |
| `test_bezug.py` | Identität W_L − W_G = V_S(G) − V_S(L), gleiche Paketzahl |
| `test_verdikte.py` | beide Seiten jeder Schwelle (1,0 gegen 0,99 Pp; 2 SE gegen 1,99 SE; λ − 2 SE gegen 0,5), Zählung, Formatierung |
| `test_randfaelle.py` | N = 0, N = 1, eine Stelle, großer Abstand, q = 1, Spitze am Rand, Zählgrenze, ungültige Eingaben, Kappe |
| `test_kern_pruefsumme.py`, `test_kern_abgleich.py`, `test_kern_beschreibung.py` | Prüfsummen (Takt gegen Quelle, Vorlagenteil des Zufallsgenerators), Abgleich 240 Konfigurationen, Umsetzung nur aus `KERN.md` auf 120 Konfigurationen |
| `test_vorprobe.py`, `test_laufzeit.py`, `test_claims.py` | Vorprobe K9, Laufzeit K11, verbotene Wörter (Liste in der Datei), Umlaute |
| `test_app.py`, `test_footer.py`, `test_runtime_imports.py`, `test_kern_ohne_simpy.py` | Platzhalter-App, Fußzeile, Importe der Laufzeitumgebung, kein SimPy außerhalb der Tests |

## 4. Kernhypothesen gegen Messung (Vormessungszahlen nur als Erwartung)

| Nr | Erwartung | Messung im Bau | Urteil |
|---|---|---|---|
| K1 | Kern gleich `hub_sim` bitgleich, ≥ 300 Konfigurationen | 300 Konfigurationen, beide Modi (bis Tick, bis Leerung), alle Zeitstempelfelder und Zähler gleich | bestätigt |
| K2 | Lindley: 0 Abweichungen in ≥ 200 Konfigurationen; Negativkontrolle ≥ 90 % | 210 Konfigurationen mit q unendlich: 0 Abweichungen; Negativkontrolle q ∈ {1, 2}: 200 von 200 Läufen weichen ab | bestätigt |
| K3 | zweite Umsetzung auf dem Takt in ≥ 60 Konfigurationen gleich | 240 Konfigurationen: 0 Abweichungen | bestätigt |
| K4 | Prüfer: 0 Funde, 6 von 6 Manipulationen gefunden | 0 Funde auf 240 + 90 Läufen, 6 von 6 | bestätigt |
| K5 | Mittel des Zufallsgenerators und der Räumzeit innerhalb 4 SE, 10 000 Tripel verschieden | alle Grenzen eingehalten (Tests), 10 000 Tripel mit verschiedenem ersten Wert | bestätigt |
| K6 | Stromtrennung | Spitze ändert nur Ankünfte; Zuordnung nur die Rutsche je Ziel; q, k, g ändern keine Eingabe | bestätigt |
| K7 | Zuordnungstabellen G, K, P, L gleich Vormessung | bitgleich für fünf Schiefen; Z nur strukturell (anderer Zufallsgenerator) | bestätigt (Z: nur Struktur, siehe 6) |
| K8 | Verdikt-Grenzfälle | beide Seiten jeder Schwelle getestet | bestätigt |
| K9 | ρ 0,80 q 2: W in +3 bis +15 Pp; ρ 0,50 nicht signifikant; q unendlich in +0,2 bis +5 und kleiner als q 2; ρ 1,05 nicht größer | ρ 0,80 q 2: W = +7,9 Pp (SE 0,8); ρ 0,50 q 2: 0,0 Pp (nicht signifikant); ρ 0,80 q unendlich: +1,6 Pp (SE 0,2); ρ 1,05 q 2: −4,3 Pp (SE 0,9). Zufalls-Seeds 4001 bis 4020, k = 4, g = 4, s = 0,5, φ 0,5, w 0,2, δ 400, Bezug G, Regel Z | bestätigt |
| K10 | Fluid gegen Simulation (q unendlich) in ρ 0,55 / 0,75 / 0,95: \|ΔW\| ≤ 1,0 Pp, Klasse in ≥ 2 von 3; Brüche gegen Gleitkomma gleich | Simulation / Fluid: +0,08 / +0,03; +0,83 / +0,91; +1,31 / +1,48 Pp (größte Abweichung 0,18 Pp); Klasse 3 von 3; Brüche gegen Gleitkomma bis 1e-12 gleich | bestätigt |
| K11 | ein Lauf (P = 20 000, ρ 0,75) unter 0,35 s | 0,13 s bei q = 2 (bis Tick 20 300), 0,04 s bei q unendlich; etwa 4 970 Pakete | bestätigt |

## 5. Abschaltprüfung (Zahlen für das README, Zufalls-Seed der Konfigurationen 20261215, P = 1 200)

40 Schalterstellungen (Spitze an oder aus × Regel G, K, Z, P × q ∈ {1, 2, 3, 4, unendlich}), je 6 Konfigurationen, also 240 Konfigurationen. Zahl der Konfigurationen und abgedeckter Zellen je Prüfart:

| Prüfart | Konfigurationen | Zellen von 40 | Abweichungen |
|---|---|---|---|
| T zweite Umsetzung auf dem Takt (SimPy) | 240 | 40 | 0 |
| Pr Protokollprüfer aus Zeitstempeln | 240 | 40 | 0 |
| V Lindley-Vorgänger (nur q unendlich) | 48 | 8 | 0 |
| S Spitze aus / an (Selbstvergleich) | 240 | 40 | 0 |
| Z Stromtrennung der Zuordnung (Selbstvergleich) | 240 | 40 | 0 |

Negativkontrollen je Baustein: q endlich gegen den q-blinden Vorgänger weicht in 189 von 192 Konfigurationen ab (in 2 der 192 Konfigurationen gab es keinen einzigen Verpasser);
Spitze an gegen Spitze aus ändert das Ergebnis in 114 von 120 Konfigurationen; andere Zuordnung ändert es in 240 von 240.
Vorsicht beim Lesen: S und Z sind **Selbstvergleiche** (derselbe Kern mit einem Baustein abgeschaltet); streng gegen eine unabhängige Rechnung gemessen sind T, Pr und V (V nur bei q unendlich).

## 6. Plan-Entscheidungen nach Empfehlung, Abweichungen, offene Punkte

* Nach Empfehlung entschieden: Name `drehkreuz-gesamt-demo`, Präfix `dkg_`, Port 11304, SplitMix64 aus der Vorlage, getrennter Kern mit kopiertem Takt und Prüfsummentest, Zählgrenze der Regel G als Parameter, Bezug G | L, fester Zufalls-Seed-Bereich 11400 bis 11499 (für S2; der Abgleich nutzt 7000 bis 7239, die Vorproben 4001 bis 4040).
* **Paketzahl:** bei ρ 0,75 (P = 20 000, r = 24, s = 0,5) sind es etwa 4 970 Pakete; die Plan-Erwartung von etwa 1 500 war falsch (verschoben; die Laufzeit ist trotzdem unter der Grenze).
* **Spitze aus:** `phi = 0` heißt „keine Spitze“, `w` hat dann keine Wirkung. Der Selbstvergleich „Spitze aus“ prüft deshalb, dass Ankünfte und Lauf für jedes `w` gleich sind; er ist nicht dieselbe Prüfung wie in der Vormessung.
* **Zuordnungstabellen gleich P2-Kern:** P2 ist nicht gebaut; nur gegen die Vormessung (`hub_sim.zuordnung`) prüfbar (G, K, P, L bitgleich, Z strukturell). Der Test gegen den echten P2-Kern fehlt und ist offen, bis P2 existiert.
* **Takt:** Prüfsumme von `dkg_takt.py` gleich der von `ts_takt.py` und `kai-gesamt-demo`; Test mit Bytevergleich überspringt sich ohne Quelle.
* **Räumzeit-Zwischenspeicher:** `raeumzeiten` speichert die gezogene Folge je (Zufalls-Seed, Rutsche, r); die Folge bleibt Anfangsstück (Test), der Speicher wird bei über 6 000 Einträgen geleert.
* **KERN.md:** eine unabhängig geschriebene, schlichte Umsetzung nur nach dem Text gibt auf 120 Konfigurationen dieselben Zahlen (`test_kern_beschreibung.py`). Das ersetzt S1 (blinde Zweitumsetzung eines anderen Helfers) nicht; Lücken, die S1 findet, gehören in `KERN.md`.
* Offen: S1 bis S4; A1 bis A17 (Messreihen, S2); README, App, Presets, Reiter (S3); Linux-Prüfung mit Docker und `requirements_check.py` (S4); Prüfsummen müssen mit `python tools/kern_abgleich.py summen` und `erzeugen` neu geschrieben werden, wenn der Kern absichtlich geändert wird.

## 7. Vormessung gegen Bau (Abschnitt S2: Vorrechnen und Bestätigen)

Stand 2026-12-08. Gerechnet mit dem Kern aus S0 (unverändert; kein Fehler im Kern gefunden), Zufalls-Seeds 11400 bis 11499 (100; N2 die ersten 20), Windows, Python 3.14, `OMP_NUM_THREADS=1`, höchstens zwei Rechenprozesse.
`BAU_HYPOTHESEN.md` unverändert (SHA-256 vor dem ersten Lauf und nach dem vollen Testlauf: `75370badd567c412c306542fdead836e9d7f00c87ddbeb73363c9f940e61268c`). Die Zahlen der Vormessung sind hier nur Erwartung, keine übernommene Zahl; alle Zahlen unten stehen in `data\*.json`.

### 7.1 Werkzeuge, Dateien, Laufzeiten, Prüfung

| Werkzeug (`tools\`) | Teile (`--teil`) | Datei in `data\` | Rechenzeit je Teil (zwei Prozesse, Maschine zugleich von anderen Sitzungen belastet) |
|---|---|---|---|
| `dkg_make_raster.py` | `r_q1`, `r_q2`, `r_q4`, `r_qinf` (Raster R mit ρ 0,50 bis 0,95 und 1,05, 1,15, alle δ aus einem Lauf, Z gegen G; K bei q 2; Bezug L bei q 2 und unendlich = N5) | `raster_r_q*.json` | 106 bis 227 s |
| | `n2_qinf`, `n2_q2`, `n2_q1` (N2: fünf Varianten × sieben ρ, 20 Zufalls-Seeds, dazu Fluid) | `raster_n2_q*.json` | 52 bis 65 s |
| `dkg_make_min.py` | `m1`, `m2`, `m3` (51 Einstellungen, Überlast), `zusammen` | `min_m1..m3.json`, `min_zusammen.json` | 155 bis 172 s, `zusammen` unter 1 s |
| `dkg_make_bestaetigung.py` | `b_n4` (S1 bis S6, 100 Zufalls-Seeds, Läufe bis zur Leerung: B und N4) | `bestaetigung_b_n4.json` | 84 bis 99 s |
| | `aussagen` (A1 bis A17 aus den Dateien, A12 und A13 live) | `bestaetigung_aussagen.json` | 16 bis 29 s |

Gemeinsam: `tools\dkg_vorrechnen.py` (Dateiausgabe deterministisch, eine Zeile je Zelle, keine Zeitstempel; `--check`, `--teil`, `--procs`, `--list`). Reihenfolge: Raster, `min` (alle Teile, zuletzt `zusammen`), `b_n4`, `aussagen`.
`--check` rechnet jeden Teil neu und vergleicht den Text bitgleich: alle 13 Teile **bitgleich** (Raster 836 s, `min` 485 s, Bestätigung 100 s; Windows). Das Raster der Vormessung brauchte mit numpy etwa 107 s, der Kern in reinem Python je Teil 1 bis 4 Minuten: alle Teile unter 8 Minuten.
Tests: `tests\test_vorgerechnet.py` (17 Tests: Dateien und Struktur, Zufalls-Seeds im Block, keine Nullspalte, kein offener Lauf, Zellenzahl, Identität des Bezugs, Aussagen aus den Dateien neu gezählt, Hypothesen-Hash, Neu-Rechnen einer Stichprobe als Band: Raster q 1 ρ 0,50, q ∞ ρ 0,55 (je 100 Zufalls-Seeds), N2 V3 ρ 0,55, Einstellung 44 des Durchsatzmaßes, die ersten zehn Zufalls-Seeds von S2). Gesamtlauf aller Tests der Demo: **287 bestanden, 0 fehlgeschlagen** (122 s); `ruff` ohne Befund.

### 7.2 Entscheidungen und Auslegungen (wo Plan oder Hypothesen etwas offen ließen)

* **N5 aus denselben Läufen wie R.** Bezug L steht als Kombination `LZ` in `raster_r_q2` und `raster_r_qinf`; R und N5 teilen damit die Zufalls-Seeds (die Vormessung hatte zwei getrennte Stichproben). Ersatz für die Stichprobenabhängigkeit: je Zelle `W_h1` und `W_h2` (Mittel über die ersten und die zweiten 50 Zufalls-Seeds).
* **R auch bei ρ 1,05 und 1,15** (E2 reicht bis 1,15); K (q 2) und Bezug L (q 2, ∞) nur dort, wo der Plan sie braucht; für andere q gibt es diese Kombinationen nicht (die App muss sie ausblenden).
* **N2 mit 20 Zufalls-Seeds** (11400 bis 11419), weil A11 „20 Zufalls-Seeds“ nennt; die Fluid-Rechnung benutzt dieselben Zufalls-Seeds für Z.
* **Durchsatzmaß:** die 51 verschiedenen Einstellungen der Vormessung (Ziehungen 20261211 und 20261212, Duplikate entfernt) stehen als feste Liste in `dkg_make_min.py`; 100 statt 40 Zufalls-Seeds. λ nach Plan 2.5 als −mittel(W_X) ÷ mittel(min(L_E, L_Z)); Bootstrap-Standardfehler (2 000 Ziehungen) aus einem SplitMix64-Strom statt numpy; Klasse und Strukturzelle aus `dkg_evaluation.ueberdeckung`, dabei bekommt die Funktion das Mittel der Minima als L_E und L_Z. Folge: 3 von 51 Einstellungen gelten als Boden, obwohl beide Mittel L_E und L_Z mindestens 2 % sind (die Vormessung zählte sie als Strukturzellen); das erklärt einen Teil des Unterschieds 27 gegen 30 Strukturzellen. Kontrollen (künstlich additiv und Minimum) mit denselben Rohdaten wie in der Vormessung.
* **Urteilsregeln** wie in `BAU_HYPOTHESEN.md` Abschnitt 1; wo dort offen, steht die Auslegung im Feld `auslegung` der Aussage in `bestaetigung_aussagen.json` (z. B. A10: jede nicht ausdrücklich genannte verfehlte Schwelle gilt als verschoben; A11: „nicht bewertbar“ zählt als verfehlt; A4 q 1: 0 von 2 Punkten gilt als widerlegt).
* Gipfel (A2, A5, A6) über das Raster ρ 0,50 bis 0,95 bei δ 400 (wie in der Vormessung), nicht über 1,05 und 1,15.

### 7.3 Aussagen A1 bis A17

Zählung mit den reinen Funktionen aus `dkg_evaluation.py` (`zaehlung`, `klasse_w`, `gipfel`, `spearman`, `ueberdeckung`, `verdikt_w`). W in Pp aller Pakete, Z gegen den Bezug G, q 2, δ 400, k 4, g 4, r 24, s 0,5, Spitze φ 0,5 / w 0,2, wenn nichts anderes steht; SE in Klammern.

| Nr. | Urteil | Gemessene Zahl (Bau) | Abweichung von der Erwartung |
|---|---|---|---|
| A1 | **bestätigt** | W signifikant positiv in **7 von 8** Rasterpunkten ρ 0,60 bis 0,95: +0,48 (SE 0,16, nicht signifikant bei ρ 0,60), +1,35, +2,95, +5,19, +7,16, +6,92, +4,76, +1,91 | Schwelle 7 erreicht, nicht übertroffen: ρ 0,60 fällt in den Boden (Vormessung hatte dort ein signifikantes Ergebnis) |
| A2 | **widerlegt** (nur der Teil q ∞) | Gipfel q 1: ρ 0,70, +6,27 (0,44) im Band; q 2: ρ 0,80, +7,16 (0,49; Hälften +6,99 und +7,34) im Band; q 4: ρ 0,85, +7,25 (0,48) im Band; **q ∞: Gipfel bei ρ 0,95, +1,47 (0,12)**, Höhe im Band, Lage zwei Schritte rechts vom Band 0,70 bis 0,85: W steigt von +1,16 (0,75) langsam bis +1,66 (1,15) | q 1, 2, 4 bestätigt, die Höhen liegen am unteren Rand der Bänder (kleiner als in der Vormessung); bei q ∞ gibt es keinen Gipfel im Band, W wächst monoton mit ρ |
| A3 | bestätigt | ρ 0,50: W +0,01 in allen vier q, nicht signifikant (4 von 4) | – |
| A4 | bestätigt | q 1: −2,22 (0,26) bei ρ 0,90 und −3,66 (0,24) bei ρ 0,95, beide signifikant; q 2: in **5 von 5** Varianten bei ρ 1,05 oder 1,15 signifikant negativ (V5 nur bei 1,15); im Raster R (100 Zufalls-Seeds) q 2: −3,50 (ρ 1,05) und −4,07 (ρ 1,15); q ∞: **0 von 35** signifikant negativ | – (Höhen etwas kleiner) |
| A5 | bestätigt | Gipfel bei δ 400: ρ 0,80 (+7,16); bei δ 1 500: ρ 0,90 (+6,86); W bei ρ 0,75: +5,19 (δ 400) gegen +2,61 (δ 1 500, SE 0,43) | – |
| A6 | bestätigt | W_max(q 2) ÷ W_max(q ∞) = 7,16 ÷ 1,47 = **4,87** | Der Nenner ist der Wert am Rand des Rasters (ρ 0,95), nicht an einem Gipfel im Band |
| A7 | bestätigt | **4 von 6** signifikant positiv, 0 negativ: S2 +2,95, S3 +7,16, S5 +1,83 (0,38), S6 +7,06; S1 +0,48 und S4 +0,51 nicht signifikant | an der Schwelle 4 wie erwartet; S5 liegt mit +1,83 (SE 0,38) knapp über der Schwelle von 1 Pp |
| A8 | bestätigt | Spearman W je Zufalls-Seed gegen m_Z/m_G: S2 +0,84, S3 +0,83, S6 +0,85 (m_Z/m_G von 1,00 bis 1,54) | – |
| A9 | bestätigt | τ = 19 200: W = 0 in 6 von 6; Vorzeichenwechsel im τ-Raster in S3 (negativ bei τ 150 bis 600) und S6 (negativ bei 150, 300); größtes W bei V_S zwischen 6,7 und 28,1 % in **6 von 6** (S1 +15,2 bei τ 2 400; S2 und S5 +12,8 bei 2 400; S3 +16,0 bei 4 800; S4 +21,4 bei 600; S6 +11,2 bei 4 800) | – |
| A10 | bestätigt (Zahlen verschoben, Klassen im Band) | **27 Strukturzellen** von 51 Einstellungen (24 Boden); W_X negativ in 27 von 27, signifikant negativ in **25**, signifikant positiv in 0; λ-Median **0,64** (Spanne 0,20 bis 0,99); Minimum-nah 17 (63 %), Summe-nah 10, offen 0; N1-a **verfehlt** (63 % statt 70 %, Median 0,64 statt 0,75); Kontrollen: additiv 27 von 27 Summe-nah, Minimum 27 von 27 Minimum-nah | Mit 100 statt 40 Zufalls-Seeds und der Auslegung aus 7.2: 27 statt 30 Strukturzellen, λ-Median 0,64 statt 0,56, „offen“ 0 statt 11, Summe-nah 10 statt 4: die Aussage „überdeckt sich nur teilweise“ bleibt, die Klassenzählung ändert sich |
| A11 | bestätigt | Klassentreffer **34 von 35** (97 %), häufigste Klasse 51 %; mittlerer Abstand 0,15 Pp gegen 0,62 Pp der besten konstanten Vorhersage; Gipfel in 5 von 5; Spearman +0,97; q 2: W_fluid < W_sim in **15 von 15** signifikant positiven Einstellungen, Median-Faktor 3,9 | Höhe bei q 2 etwas näher am Fluid (Faktor 3,9 statt 4,6); alle Schwellen mit Abstand erfüllt |
| A12 | bestätigt (exakt) | W = +10 Pp (N 40), −35/3 Pp (N 60); λ = 0, 1, 2/5; Bezug 6 und 10 (Brüche, `Fraction`) | – |
| A13 | bestätigt | 0 Abweichungen in T, Pr, V, S, Z (240, 240, 48, 240, 240 Konfigurationen in 40, 40, 8, 40, 40 Zellen); Negativkontrollen 189/192 (q), 114/120 (Spitze), 240/240 (Zuordnung) | – (gleich der Messung in S0) |
| A14 | bestätigt | R2 erfüllt (signifikant positive Rasterpunkte q 1: 5, q 2: 7, q 4: 7); R3 verfehlt (nur q 1 mit signifikant negativem W bei ρ ≥ 0,85); R5 verfehlt (δ 1 500: +2,61 signifikant positiv); B2 verfehlt (τ 600 signifikant positiv in 4 von 6: S1, S2, S4, S5; S3 −5,13, S6 nicht signifikant); N1-a verfehlt; N5-b verfehlt | genau das erwartete Muster, Urteil „teils“ bleibt |
| A15, A16 | nicht gemessen | keine Messung im Bau; Fundstelle und „Modelle verschieden“ gehören in die Texte (S3, Test) | – |
| A17 | bestätigt | ρ 0,90, q 2: W gegen G +4,76, gegen L **+13,25**, Differenz +8,49; Gipfel gegen G bei ρ 0,80 (+7,16), gegen L bei ρ 0,90 (+13,25), Abstand 0,10; V_S(L) ≤ V_S(G) in 10 von 10; Klassen gleich in 10 von 10; Identität W_L − W_G = V_S(G) − V_S(L) bis 3,6e-15; N5-b verfehlt; q ∞: Gipfel beide bei ρ 0,95 (+1,47 gegen G, +3,35 gegen L) | – |

Gesamt: **bestätigt 14** (A1, A3 bis A14, A17; davon A10 mit verschobenen Zahlen), **verschoben 0**, **widerlegt 1** (A2, nur der q-∞-Teil), **nicht gemessen 2** (A15, A16).
Was sich gegenüber der Vormessung spürbar verschoben hat, ohne ein Urteil zu ändern: die Höhe von W (Gipfel bei q 2 +7,2 statt +9,4 bzw. +7,5; q 4 +7,3 statt +9,4; q 1 +6,3 statt +8,6), der Boden bei ρ 0,60, die Klassenzählung der Überdeckung (A10). Ein Urteil gekippt hat die Gestalt von W bei q ∞ (monoton steigend statt Gipfel bei 0,80): A2 ist dort widerlegt (Korrektur in S4; vorher stand sie hier fälschlich unter „ohne ein Urteil zu ändern“). Nicht in den Urteilen, aber lesenswert (nicht vorab festgelegt): W bei q ∞ bleibt bis ρ 1,15 positiv (+1,66), bei q 2 liegt der Vorzeichenwechsel zwischen ρ 0,95 (+1,91) und 1,05 (−3,50); Zuordnung K (q 2) +14,9 bei ρ 0,65, −2,7 bei 0,90, −7,6 bei 0,95.

### 7.4 Kernhypothesen K1 bis K11

Unverändert wie in Abschnitt 4 (in S0 gemessen, alle bestätigt); der volle Testlauf von S2 (287 Tests) enthält ihre Tests und ist grün.

### 7.5 Offen

* A2 (q ∞) ist widerlegt: die App darf für q unendlich keinen „Gipfel bei ρ 0,80“ nennen; die README-Zahl ist die gemessene (monoton steigend, +1,47 bei ρ 0,95, +1,66 bei ρ 1,15).
* S3 muss die Lagen und Höhen aus `data\*.json` lesen (nie aus der Vormessung); Kombinationen K und Bezug L gibt es nur für die oben genannten q.
* Die Linux-Prüfung (Docker, S4) muss die `--check`-Läufe als Band wiederholen (Gleitkommasummen); die Tests vergleichen Zahlen mit 1e-9, die Zählungen und Klassen exakt.

## 8. App, README, Tests (Abschnitt S3)

Stand 2026-12-08, lokal, nichts committet. Der Kern (`dkg_algorithm.py`, `dkg_scenario.py`, `dkg_constants.py` und weitere) ist **unverändert**; kein Fehler im Kern gefunden. Voller Lauf `pytest drehkreuz-gesamt-demo\tests -q`: **381 bestanden**, 0 fehlgeschlagen, 0 übersprungen (173 s); `ruff check --select E9,F,E7,E4` ohne Befund; `text_lint --demos drehkreuz-gesamt-demo`: 0 Fehler, 0 Warnungen; `kern_abgleich pruefen`: 0 von 240 weichen ab; `requirements_check`, `readme_links --offline`, `readme_test_counts`: ohne Befund (die README nennt keine Gesamtzahl der Tests).

* **Neu:** `app.py` (Seitenleiste mit 8 Presets und 8 Reglern, Kopf, Annahmen, Kernfragen, vier Reiter E1 bis E4, Block „Bestätigung auf frischen Zufalls-Seeds“ mit A1 bis A17, „Nicht bestätigt und Grenzen“, Expander „📐 Mathematische Formulierung“, Footer), `dkg_presets.py`, `dkg_daten.py` (reiner Zugriff auf `data\*.json`), `dkg_visualization.py`, `modul_frisch.py` (Kopie aus `kai-gesamt-demo`), `README.md`; `dkg_layout.py` unverändert aus dem Gerüst. `dkg_evaluation.py` um Texte der Reiter ergänzt (`messung_text`, `verdikt_verlauf`, `verdikt_spielraum`, `verdikt_hand`, `verdikt_fluid`, `verdikt_ueberdeckung`, `urteile_zaehlung`, `nicht_bestaetigt` und kleine Hilfen); bestehende Funktionen nicht geändert, nur R5 in `nicht_bestaetigt` zeigt W mit zwei Stellen.
* **Entscheidung UI-Konstanten:** Presets, Hilfetexte und Stützstellen der Regler stehen in `dkg_presets.py`, nicht in `dkg_constants.py`, weil diese Datei zum Kern gehört und eine festgehaltene Prüfsumme hat (`tests/kern_pruefsummen.json`).
* **Entscheidung Regler:** Die App rechnet nichts außer dem Handbeispiel Teil A; die Regler wählen Zellen der vorgerechneten Messreihen (ρ, q, Zuordnung Z oder K, Bezug G oder L, δ, Einstellung S1 bis S6, Variante V1 bis V5, N im Handbeispiel). Nicht vorgerechnete Kombinationen (K nur bei q 2 und Bezug G, Bezug L nur bei q 2 und unendlich) zeigen „nicht vorgerechnet“. Es gibt keinen Zufalls-Seed-Regler. Die acht Presets: Mittlere Auslastung (= Standard, das erste), Hohe Auslastung, ohne Rutschenbegrenzung, Bezug L, Zuordnung K, Bodeneffekt, kleiner Spielraum (S6), Handbeispiel in Sättigung.
* **Pläne gegen Bau:** (1) A2: die Planung erwartete bei q unendlich einen Gipfel bei ρ 0,70 bis 0,85; **widerlegt** (Randwert bei ρ 0,95). Die Seite und die README sagen „kein Gipfel im Innern“ und nennen nie „Gipfel bei ρ 0,80“ für q unendlich. (2) Die Paketzahl bei ρ 0,75 ist 4971, nicht etwa 1500. (3) R3, R5, B2, N1-a, N5-b sind verfehlt (Seite und README „Nicht bestätigt“). (4) K und Bezug L sind nur teilweise vorgerechnet, die Seite zeigt das offen. (5) Die Gegenprobe „Spitze aus“ (φ = 0) ist ein Selbstvergleich und nicht dieselbe Prüfung wie in der Vormessung.
* **Kante zum Nachbarstück P2:** Die Zuordnungstabellen G, K, L, P stimmen mit denen des unveröffentlichten Stücks P2 überein (640 Vergleiche, vom Aufrufer geprüft, nicht in einem Test dieses Repos); Z unterscheidet sich Seed für Seed. Die README nennt das ohne die Zahl 640 und ohne Link; ein Test (`test_readme_nennt_die_kante_zum_nachbarstueck`) sorgt dafür, dass weder die Zahl noch ein Link dort steht.
* **KERN.md:** neuer Abschnitt 13 „Präzisierungen“ (18 Punkte aus `kern_zweit\LUECKEN.md`, nur Ergänzungen); `test_kern_beschreibung` (120 Konfigurationen) und `kern_abgleich pruefen` grün.
* **Tests neu oder neu geschrieben:** `test_app.py` (beginnt mit der Vorlage `test_app_smoke.py`, danach: W der Hauptseite gleich der Messreihe, Handbeispiel +10,00 bei N 40 und Sättigung bei N 60, jede Stellung jeder Auswahl, nicht vorgerechnete Zelle, Permalink begrenzt und Unsinn ignoriert), `test_layout.py`, `test_presets.py` (inkl. Hilfetexte gegen die Messreihen), `test_urteile_seite.py` (Texte der Reiter mit Grenzfällen), `test_claims.py` (erweitert: jede Dezimalzahl und jede ganze Zahl ab 100 der README in `data\*.json`, den Seitentexten oder den Konstanten; Befunde, Nicht bestätigt, Abschaltprüfung, Gegenprobe φ = 0, S5 gleich S2, Zitate, Tabelle „Zahl und Test“; die Wendung mit „Zwilling“ ist nur verneint erlaubt).
* **Offen:** Browserprüfung (Aufrufer), Linux-Prüfung (Docker, S4), `/demo-check`, Prüfung der Aussagen durch einen Menschen, Repo-Anlage, Push, Deploy, Website-Einbindung (alle ohne Freigabe nicht zu tun). `requirements.txt` führt `numpy` und `simpy` weiter auf (kein Modul der App importiert numpy; `dkg_takt.py` importiert SimPy, das `test_runtime_imports` verlangt).

## 9. Prüfen (Abschnitt S4)

Stand 2026-12-08, lokal, nichts committet. Prüfer ohne Vorwissen über die Aussagen; Befunde nach Schwere A bis C, Stand je Befund unten.

**Werkzeuge:** `requirements_check --pip`, `text_lint --demos`, `readme_links --offline`, `legal_check`, `ruff --select E9,F,E7,E4`, `kern_abgleich pruefen` (0 von 240): ohne Befund; `readme_test_counts`: „keine Nennung“ (README nennt keine Testzahl); `claims_drift`: die Demo steht nicht auf der Website (0 Demos). `requirements.txt`: `numpy` entfernt (kein Modul importiert es, Streamlit bringt es mit); `simpy` bleibt (`dkg_takt.py` im Wurzelordner importiert es, `test_runtime_imports` verlangt den Eintrag).

**Linux (Docker, `python:3.12`, 2026-12-08):** `demo_linux_check` grün, 370 bestanden, 11 übersprungen (Tests gegen die Planungsdateien: `test_vormessung_gleich`, Teile von `test_kern_pruefsumme` und `test_handwerte`; sie überspringen sich ohne Planungsordner, also auch in der CI). `--check` der 13 Teile: zuerst **zwei Abweichungen** (`r_q1` ρ 0,55 und `r_qinf` ρ 1,15, je ein Standardfehler im letzten Bit). Ursache: `** 2` in `dkg_evaluation.mittel_se` und `spearman` ruft `pow` der C-Bibliothek auf; Windows (MSVC) und Linux (glibc) runden dort in einzelnen Fällen verschieden (3 Millionen Stichproben: `x ** 2` gegen `x * x` weicht bei Windows in 1 540, bei Linux in 2 535 Fällen ab, jeweils in anderen). Behoben mit `x * x` (IEEE-Multiplikation, auf jeder Plattform gleich). Alle 13 `data\*.json` auf Windows neu erzeugt: **byte-identisch** zu den alten (kein Wert hat sich geändert); Linux danach bitgleich (`r_q1`, `r_qinf`, `aussagen` mit installiertem SimPy neu geprüft; die übrigen Teile waren schon vorher bitgleich).

**Befunde und Stand:**

| Schwere | Befund | Stand |
|---|---|---|
| A | Bodeneffekt-Satz falsch („V_S und V_Z unter 1 Pp, also W nicht signifikant“: S2, S5, S6 und 138 von 302 Rasterzellen widerlegen ihn) in README und `app.py` | behoben (nur bei ρ 0,50, S1, S4: V_SZ unter 1 Pp), Test |
| A | `verdikt_hand`: „jede Ursache wird aufgefangen“ bei N 44 bis 52, „fast verloren“ bei N 56 bis 60; Preset-Hilfe ebenso | behoben (Wortlaut nach V_S, V_Z), Test |
| B | README „ohne dass ein Urteil kippte“ gegen A2 widerlegt; derselbe Satz in §7.3 | behoben (README, BAUSTAND) |
| B | README und `tests`: `dkg_vorrechnen.py --check` (nur Bibliothek) statt `dkg_make_*.py --check` | behoben |
| B | `**2`-Abweichung zwischen Windows und Linux (oben) | behoben |
| B | A10, A14, A17 zählen als bestätigt, weil eine vorab erwartete Verfehlung eintrat | behoben: README, Info-Kasten, Bestätigungsblock, Einleitung „Nicht bestätigt“, Test |
| B | A2: Lage des Gipfels bei q ∞ (ρ 0,80 bis 0,95: +1,36 bis +1,47), q 1 (0,70 gegen 0,75) und q 2 (0,80 gegen 0,85) nicht von der Nachbarschaft unterscheidbar; bei q ∞ und Bezug L liegt der größte Wert bei ρ 1,05 | behoben: README (Befundtabelle, Nicht bestätigt), Seite (`a2_zusatz`, Unterschrift in Reiter 2), Test |
| B | A11-Zeile ohne 20 Zufalls-Seeds und 35 Einstellungen | behoben, Test |
| B | Begriffe ohne Definition (ρ, S1 bis S6, V1 bis V5, Strukturlesart, Reserve, Decke, Prüfmarke, Strukturzelle, λ, Zuordnung P, m_Z/m_G, w) | behoben: README „Begriffe“, Test gegen Konstanten |
| B | „bitgleich gegen Vormessung (Test)“ läuft in der CI übersprungen; „jeder Baustein einzeln abgeschaltet“ zu stark | behoben: Wortlaut (fünf Prüfarten, vier Bausteine), README und Seite |
| C | README-Stand veraltet (Linux), Dateistruktur ohne `kern_zweit`, `kern_abgleich_*.json`; „im Lager negativ“ ohne Fundstelle; „Alle Messreihen“ (Abschaltprüfung hat eigene Zufalls-Seeds); „andere Formen nur in S4 und S6“ (auch V2, V3) | behoben bzw. gestrichen |
| C | KERN.md „Beweis“ für den Abgleich | behoben (Wortlaut) |
| offen | `/demo-check`, Prüfung der Aussagen durch einen Menschen, Browser-Prüfung, Repo, Push, Deploy, Website-Einbindung (alle ohne Freigabe nicht zu tun) | offen |

Danach: Windows 385 Tests bestanden, Linux erneut grün (siehe unten), Claim `hub-p4` gelöst.

## 10. Draufsicht (Animation eines einzelnen Laufs)

Stand 2026-12-08, lokal, nichts committet. Der Kern (`dkg_algorithm.py`, `dkg_scenario.py`, `dkg_constants.py` und weitere) ist **unverändert** (Prüfsummentest grün, `kern_abgleich pruefen`: 0 von 240 weichen ab). Aus der Animation folgt keine neue Aussage.

* **Neu:** `dkg_szene.py` (macht aus dem Protokoll von `A.simuliere` eine Szene: Pakete mit Ankunft, Eingabe, Vorbeifahrten, Abnahme, Räumbeginn, Verladung, Frist und Marke „verspätet“; Füllstände, Zähler, Zeitleiste, Spitzenfenster; nur Ganzzahlen und Grundrechenarten, kein `**`, `pow`, `exp`, `log`), `dkg_draufsicht.html` (selbständige Seite, Vorlage aus der Draufsicht des Ringsorters kopiert und erweitert), `tests/draufsicht_pruefen.js`, `tests/test_szene.py`, `tests/test_draufsicht.py`; in `dkg_presets.py` die UI-Konstanten (Ausschnitt, Vergleiche, Fristen), in `app.py` der Abschnitt „Draufsicht“ über den Reitern; `requirements.txt`: Streamlit mindestens 1.64 (`st.iframe`).
* **Entscheidungen:** (1) Zwei Ringe nebeneinander mit gemeinsamem Abspielregler, fünf Vergleiche; gleiche Ziele, Räumzeitfolgen und Paketzahl (Stromtrennung), bei gleicher Ankunftsart auch gleiche Ankünfte. (2) Ein Ausschnitt von 300 Ticks um Beginn der Spitze, Ende der Spitze, erste Ankunft, die ihre Frist verfehlt, oder die Ticks bis zur Sammelfrist (letzteres, weil im Ausschnitt um das Spitzenfenster die Frist meist noch nicht erreicht ist; bei paketbezogener Frist weicht die Wahl auf „Ende der Spitze“ aus, die App sagt es). (3) Die Marke „verspätet“ benutzt die Definition des Kerns (`EV.spaet_sammel`, `EV.spaet_paket`), je Paket angewandt; der Lauf muss dafür bis Tick D + 1 (Sammelfrist) bzw. bis zur Leerung (paketbezogen) reichen, sonst Fehler statt stiller Fehlmarke. (4) Zusätzlich zum Zähler „davon verspätet“ (nur Ankünfte im Ausschnitt) der Bestand „verspätet im System jetzt“, weil im Ausschnitt um die Sammelfrist keine Ankünfte liegen. (5) Zufalls-Seeds 11400 bis 11409; der Lauf ist ein einzelner, keine Messreihe; das Verdikt unter der Animation ist das der vorgerechneten Messreihe und nur für die Spitzenform des Rasters mit Sammelfrist.
* **Tests (Windows, Test-venv, `OMP_NUM_THREADS=1`):** `tests/test_szene.py` 43 Tests (jedes Paket einmal, Ort gleich (Platz + t) mod L, Füllstand höchstens q, Zähler gleich Prüfer und Lauf, Marke gleich Definition und gleich Zählung der Messreihen, Spitzenfenster, Zeitleiste, gepaarte Ströme, Hash zweier Referenzszenen, Randfälle q 1 und q unendlich, README-Abschnitt), `tests/test_draufsicht.py` 24 Tests (selbständige Seite, Datenblock, Nachricht der Höhe, Zugänglichkeit, Skript mit Node in neun Szenen, drei Negativkontrollen, vier App-Tests); ohne Node werden die Skripttests übersprungen. Voller Lauf `pytest drehkreuz-gesamt-demo\tests`: 453 bestanden (vor den letzten Textänderungen; danach die vier betroffenen Dateien erneut: 126 bestanden). `text_lint --demos`: 0 Fehler, 0 Warnungen; ruff auf den eigenen Dateien ohne Befund.
* **Geprüft im Browser-Fenster der Sitzung:** Seite mit zwei Ringen, Zeitleiste, Spitzenfenster, gestrichelte verspätete Pakete, Kacheln; gefundener und behobener Fehler: „davon verspätet“ war im Ausschnitt um die Sammelfrist null, obwohl viele Pakete verspätet waren.
* **Nicht geprüft:** Linux (Docker) und CI nach der Draufsicht; ein anderer Browser als das Fenster der Sitzung; Bedienung auf Touch-Geräten; die Laufzeit der Seite bei sehr kleinem Fenster; `/demo-check`; Prüfung der Texte durch einen Menschen. Der Hash der Referenzszenen ist nur unter Windows gemessen (nur Ganzzahlen im Kern, daher auf anderen Plattformen derselbe Wert erwartet, nicht belegt).

### 10a. Draufsicht: Linux, Prüfwerkzeuge und Aussagenprüfung (Sitzung `hub-pruef`, 2026-12-08)

* **Linux (`demo_linux_check.py`, Docker, Python 3.12, frische Installation):** grün, 429 bestanden, 24 übersprungen (13 Skriptprüfungen der Draufsicht, weil der Container kein Node hat; 11 Tests mit Nachbarordnern, die im Container fehlen, wie in der CI). Der feste Hash der beiden Referenzszenen stimmt unter Linux (nur Ganzzahlen im Szenenbau). Kein Fehler, nichts am Code geändert; die Textänderungen unten kamen nach dem Linux-Lauf und berühren nur Texte (Windows danach: 453 bestanden).
* `requirements_check.py --pip`, `text_lint.py --demos`, `readme_links.py`: ohne Befund; `readme_test_counts.py check`: keine Nennung einer Gesamtzahl in der README, nichts zu prüfen.
* Befunde der Textprüfung (nur neue Texte; A = falsche oder unbelegte Sachaussage, B = irreführend oder ohne Beleg, C = Schönheit): keine A-Befunde. B behoben: die Aussage „farbblind-taugliche Palette“ war nicht belegt (Farbwahrnehmung nicht simuliert) und steht nun als „Palette nach Okabe und Ito, ergänzt aus Tol, nicht auf Farbenblindheit geprüft; die Nummer steht zusätzlich im Paket, sobald es groß genug ist“ (README, Kommentar in der HTML-Seite, HTML-Kommentar). B behoben: (a) README sagte „Unter der Seitenleiste und über den Reitern“, die Draufsicht steht im Hauptbereich über den Reitern; (b) die Zähler „davon verspätet“ und „verspätet im System jetzt“ zählen die Marke aus dem Protokoll des ganzen Laufs, nicht den Zustand im gezeigten Tick: die Legende sagt es nun ausdrücklich; (c) Docstring „rund 0,1 s“ in `app.py` ohne Zahl; (d) Tippfehler „der Abschnitts“ in der Testtabelle der README. Geprüft ohne Befund: keine verbotenen Wörter der Projektregeln (Wortlisten des Tests `test_claims.py`), „bewiesen/kippt“ in den neuen Texten, keine lokalen Pfade oder Benutzernamen in den neuen Dateien (nur die Standard-Fußzeile mit dem Namen des Portfolios), keine Aussage, die aus der Animation abgeleitet wird (die Texte sagen: ein einzelner Lauf, rechnet nichts). Barrierefreiheit (Lesen des Codes, kein Screenreader- oder Farbtest): Beschriftung zusätzlich zur Farbe (Nummer im Paket, Rand, Kreuz, Schraffur), Tastatur (Leertaste, Pfeile, Pos1, Ende, Plus, Minus; alle Bedienelemente erreichbar, sichtbarer Fokus), Reduce-Motion (kein Gleiten, Tempo 2), Hell und Dunkel mit eigener Palette, Absatz für Screenreader (Stand wird nicht laufend angesagt, `aria-live="off"`). 
* **Offen (B/C):** (1) Die Marke „verspätet“ nutzt Wissen aus der Zukunft des Laufs (Protokoll des ganzen Laufs); die Legende und die README sagen das, die Kachelbeschriftungen selbst nicht (C, durch die Legende gedeckt). (2) Palette und Touch wie oben (C). (3) Das Verdikt unter der Animation gilt der vorgerechneten Messreihe, nicht dem gezeigten Lauf; Überschrift und README sagen es.
* Nicht getan: Commit, Push, Deploy.
