# Addieren sich Spitze und Zuordnung am Ringsorter? Eine Wechselwirkung im ausgedachten Hub-Modell – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-drehkreuz-gesamt-demo.streamlit.app/)**

**Stand:** gebaut und unter Windows geprüft (2026-12-08); unter Linux (Docker, Python 3.12, 2026-12-08) laufen die Tests grün, und die Messreihen sind dort mit `--check` bitgleich neu erzeugbar. Die Adresse oben gilt nach dem Deploy; das Repository ist `github.com/sebastianhanisch-net/drehkreuz-gesamt-demo`. Noch nicht gelaufen: `/demo-check`
und eine Prüfung der Aussagen durch einen Menschen.

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`): Gesamtstück der Linie zum Paket-Hub. Die Nachbarstücke der Linie sind noch nicht veröffentlicht, darum steht hier kein Link auf sie.

**Ausgedachtes Modell, keine Branchendaten, Parameter selbst gesetzt, nicht an eine reale Anlage angebunden.** Alle Werte (Ring, Rutschen, Ziele, Räumzeit, Spitze, Frist) sind angenommen; nichts davon ist an einer Anlage gemessen. Die Zahlen zeigen, wie sich dieses Modell verhält.
Eine Aussage der Planung ist **widerlegt** (A2, nur für q unendlich), fünf weitere Teilerwartungen sind verfehlt (Abschnitt „Nicht bestätigt“); sie stehen hier und auf der Seite so, nicht umgedeutet.

## Warum dieses Problem

Ein Ringsorter verteilt Pakete auf Rutschen. Zwei Dinge verspäten Pakete jedes für sich: eine **Spitze** (viele Pakete kommen in einem kurzen Fenster an) und eine **schlechte Zuordnung** der Ziele zu den Rutschen (eine Rutsche bekommt zu viel Last).
Wenn man beide getrennt misst und die Einzelverluste summiert, stimmt die Rechnung nur, wenn sich die Verluste addieren. Die Kernfrage der Demo: **Ist der Verspätungsanteil bei Spitze und schlechter Zuordnung zugleich die Summe der Einzelverluste, und wovon hängt die Abweichung W ab?**
Gemessen wird in Prozentpunkten (Pp) aller Pakete; jede W-Zahl nennt ihren **Bezug** (G oder L, siehe unten) und die Zahl der Zufalls-Seeds.

## Modell

* **Ring:** 60 Plätze, 12 Rutschen mit je einem Räumer, Räumzeit geometrisch verteilt mit Mittel 24 Ticks, 36 Ziele, 4 Eingabestellen. Ist eine Rutsche voll (Platz q einschließlich des Pakets in Räumung), fährt das Paket eine Runde weiter (Verpasser); „q unendlich“ schaltet diese Begrenzung aus.
* **Vier Zellen:** gleichmäßige Ankünfte oder Spitze (Anteil φ der Pakete in einem Fenster der Breite w) mal gute oder schlechte Zuordnung. V_S, V_Z, V_SZ sind die Verspätungsanteile über dem Grundverlust V_G; **W = V_SZ − V_S − V_Z**. W ist **signifikant**, wenn |W| mindestens 1 Pp und mindestens 2 Standardfehler (SE) beträgt.
* **Zuordnungen:** G (Zählgrenze 3 Ziele je Rutsche, die Last wird möglichst gleichmäßig verteilt), L (LPT ohne Zählgrenze), K (klumpend, extrem), Z (zufällig, die „schlechte“ Zuordnung), P. **Bezug G oder L:** gegen welche gute Zuordnung die Einzelverluste gemessen werden. Der Bezug ändert nur V_S und V_G; es gilt W_L − W_G = V_S(G) − V_S(L) (Test).
* **Frist:** Sammelfrist D = P + δ mit Anlieferfenster P = 20000 Ticks, oder paketbezogener Spielraum τ (Verladung minus Ankunft größer als τ heißt verspätet).
* **Messreihen:** vorgerechnet mit dem Kern dieser Demo, Zufalls-Seeds 11400 bis 11499 (100 Zufalls-Seeds; die Fluid-Gegenprobe nimmt die ersten 20). Die App rechnet im Lauf nur das Handbeispiel (Brüche, exakt) und die einzelnen Läufe der Draufsicht (ein Zufalls-Seed, siehe dort); alle anderen Zahlen sind gespeichert (`data\*.json`) und mit `tools\dkg_make_raster.py`, `dkg_make_min.py` und `dkg_make_bestaetigung.py` (je `--check`) bitgleich neu erzeugbar.
* Der Kern ist in `KERN.md` ohne Bezug auf den Code beschrieben; eine nur nach diesem Text geschriebene schlichte Umsetzung gibt auf 120 Konfigurationen dieselben Zahlen (Test).
* Die Formeln stehen im Expander „📐 Mathematische Formulierung“ der Seite.

## Draufsicht

Im Hauptbereich über den Reitern zeigt die Seite eine **Draufsicht mit Animation**: einen Ausschnitt von 300 Ticks eines einzelnen Laufs, abgespielt als Protokoll. Der Kern bleibt unverändert (`dkg_szene.py` liest nur das Protokoll des Laufs, Prüfsummen der Kerndateien im Test).

* **Zwei Ringe nebeneinander** mit gemeinsamem Abspielregler; beide bekommen dieselben Ziele, dieselben Räumzeitfolgen und dieselbe Paketzahl (gepaarte Zufallsströme), bei gleicher Ankunftsart auch dieselben Ankünfte. Die Auswahl „Vergleich“ legt fest, was verglichen wird: „Beide mit Spitze: gute gegen schlechte Zuordnung“, „Gute Zuordnung: gleichmäßige Ankunft gegen Spitze“, „Schlechte Zuordnung: gleichmäßige Ankunft gegen Spitze“, „Gleichmäßig mit guter gegen Spitze mit schlechter Zuordnung“ oder „Ein Ring: Spitze mit schlechter Zuordnung“. ρ, q, die beiden Zuordnungen und δ kommen aus der Seitenleiste.
* **Lauf:** ein Zufalls-Seed aus den ersten zehn der Messreihen (Zufalls-Seeds 11400 bis 11409), eine der Spitzenformen S1 bis S6 und die Frist (Sammelfrist oder paketbezogener Spielraum τ). Der Ausschnitt liegt um den Beginn oder das Ende der Spitze, um die erste Ankunft, die ihre Frist verfehlt, oder um die Ticks bis zur Sammelfrist.
* **Zu sehen:** Ring mit Plätzen, Eingabestellen und Rutschen mit ihren Füllständen; jedes Paket in der Farbe seiner Zielrutsche; ein Paket mit gestricheltem Rand und „!“ verfehlt seine Frist. Eine Zeitleiste zeigt den ganzen Lauf mit Ankünften, Warteschlange, Spitzenfenster, Frist und der Lage des Ausschnitts. Zähler (angekommen, verspätet, aufgegeben, abgenommen, Verpasser, verladen, volle Rutschen) gelten **nur für den Ausschnitt**; „verspätet im System jetzt“ ist ein Bestand, keine Summe.
* **Was die Draufsicht nicht ist:** Die Draufsicht zeigt einen einzelnen Lauf (ein Zufalls-Seed), keine Mittelwerte; sie rechnet nichts, sie spielt das Protokoll ab. W und die Verdikte stammen aus den vorgerechneten 100 Zufalls-Seeds; aus der Animation folgt keine neue Aussage. Das Verdikt unter der Animation ist das der vorgerechneten Messreihe zur gewählten Zelle (nur für die Spitzenform des Rasters und die Sammelfrist), nicht das dieses Laufs.
* **Technik:** eine selbständige HTML-Seite (`dkg_draufsicht.html`, kein Aufruf nach außen, Zeichnung auf einer Canvas), über `st.iframe` eingebettet (dafür steht in `requirements.txt` eine Streamlit-Version, die diese Funktion hat). Die Auswertung der Szene steht in einem eigenen Block der Seite und wird in den Tests mit Node gegen die Zahlen der Szene geprüft; ohne Node wird dieser Test übersprungen.

## Begriffe

Kurz erklärt, was in den Tabellen vorkommt (Definitionen aus `KERN.md` und der Planung):

* **ρ (Auslastung):** Auslastung der heißesten Rutsche bei Zuordnung G mit Zählgrenze 3; sie legt die Paketzahl fest.
* **φ, w, P:** φ ist der Anteil der Pakete im Spitzenfenster, w die Breite dieses Fensters als Anteil von P (Anlieferfenster, 20000 Ticks); das Fenster liegt in der Mitte des Anlieferfensters. Standard φ 0,5, w 0,2.
* **Zuordnung P:** wie K (Lasten wie K), die Gruppen von je drei Zielen liegen aber verstreut über den Ring; kommt nur in der Abschaltprüfung und in Tests vor. Der Buchstabe P hat damit zwei Bedeutungen (Anlieferfenster, Zuordnung).
* **S1 bis S6** (feste Einstellungen, q 2, Zuordnung Z gegen Bezug G; ρ, φ, w, δ): S1 (0,60; 0,5; 0,2; 400), S2 (0,70; 0,5; 0,2; 400), S3 (0,80; 0,5; 0,2; 400), S4 (0,70; 0,3; 0,3; 400), S5 (0,70; 0,5; 0,2; 1000), S6 (0,70; 0,6; 0,1; 400).
* **V1 bis V5** (Varianten der Fluid-Gegenprobe; φ, w, δ, s): V1 (0,5; 0,2; 400; 0,5), V2 (0,3; 0,3; 400; 0,5), V3 (0,6; 0,1; 0; 0,5), V4 (0,5; 0,2; 1000; 0,5), V5 (0,5; 0,2; 400; 0,8). s ist die Schiefe der Zielgewichte (Zipf, 0 = alle gleich).
* **m_Z/m_G:** größte Rutschenlast bei Zuordnung Z geteilt durch die größte bei G, je Zufalls-Seed.
* **Strukturzelle, Boden, λ (Durchsatzmaß in Überlast):** L_E und L_Z sind die Einzelverluste an Durchsatz (Faktor E: Eingabe verengt, Faktor Z: Zuordnung Z), W_X die Wechselwirkung des Durchsatzes. Eine Einstellung ist eine Strukturzelle, wenn beide Einzelverluste mindestens 2 % betragen, sonst Boden (dort sagt W_X nichts). λ = −W_X ÷ min(L_E, L_Z): 0 heißt additiv, 1 Minimum-Struktur (der gemeinsame Verlust ist so groß wie der größere Einzelverlust); „Minimum-nah“ gilt bei λ − 2 SE über 0,5, „Summe-nah“ bei λ + 2 SE unter 0,5, sonst „offen“.
* **Strukturlesart** (Planung): die vorab festgeschriebene Lesart „Minimum-Struktur gibt negatives W, Reserve mit Schwelle positives, Einzelverlust an der Decke negatives“. **Reserve:** der Teil der Last, den die Frist (Sammelfrist δ oder Spielraum τ) noch auffängt, so dass jeder Einzelverlust klein bleibt, beide zusammen aber nicht. **Decke:** hohe Auslastung oder sehr kleiner Spielraum, wo W signifikant negativ ist (Sättigung).
* **Deutung mit Prüfmarke** (Planung): eine Erklärung, die als Deutung gekennzeichnet ist und für die nur eine eng begrenzte Prüfung vorliegt (hier die Rezirkulation als Ursache des Vorzeichenwechsels); kein Beweis.

## Methodik

Vor dem ersten Messlauf wurden 17 Aussagen A1 bis A17 mit Schwellen festgeschrieben (`BAU_HYPOTHESEN.md`, unverändert; Prüfsumme im Test). Die Messreihen wurden danach gerechnet; die Urteile (bestätigt, verschoben, widerlegt, nicht gemessen) zählen die reinen Funktionen aus `dkg_evaluation.py`, nicht die Seite.
Die Zahlen der Planungs-Vormessung gelten nur als Erwartung; in dieser README und auf der Seite steht nur, was auf den Zufalls-Seeds 11400 bis 11499 gemessen wurde.

## Befunde (gemessen, keine Behauptungen)

Von 17 Aussagen: **14 bestätigt, 0 verschoben, 1 widerlegt, 2 nicht gemessen** (A15 und A16 sind Zitate ohne Messung). Drei der 14 (A10, A14, A17) zählen nur deshalb als bestätigt, weil eine vorab erwartete Verfehlung eingetreten ist (A10: N1-a; A14: R3, R5, B2, N1-a, N5-b; A17: N5-b): die Erwartung lautete „verfehlt“, siehe „Nicht bestätigt“. Die Zählung folgt aus der vorab festgelegten Zählregel und ist kein Gütemaß: fünf Teilerwartungen der Strukturlesart (R3, R5, B2, N1-a, N5-b) wurden verfehlt. Alle Zahlen sind W in Pp aller Pakete, Zuordnung Z gegen Bezug G, q 2, Sammelfrist δ 400, 100 Zufalls-Seeds, wenn nichts anderes steht.

| Frage | Befund (Voraussetzung) |
|---|---|
| Addieren sich die Verluste? | **Nein, bei mittlerer Auslastung ist der gemeinsame Verlust größer.** ρ 0,80, 5302 Pakete je Lauf: V_S +1,51, V_Z +1,05, V_SZ +9,72, W = +7,16 Pp (SE 0,49), signifikant positiv (A1) |
| Wo ist die Wechselwirkung am größten? | q 1: bei ρ 0,70, +6,27 (SE 0,44); q 2: bei ρ 0,80, +7,16; q 4: bei ρ 0,85, +7,25 (SE 0,48). Bei q unendlich liegt der größte Wert im Raster ρ 0,50 bis 0,95 am Rand (ρ 0,95, +1,47, SE 0,12), nicht im Innern (A2, nicht bestätigt). Der Gipfel ist hier der größte Wert des Rasters; er ist von seiner Nachbarschaft nicht unterscheidbar, wo der Nachbarwert höchstens etwa 1 SE darunter liegt: q 1 (ρ 0,75: +6,23), q 2 (ρ 0,85: +6,92), q unendlich (ρ 0,80 bis 0,95: +1,36 bis +1,47). Bei Bezug L liegt der größte Wert bei q unendlich im Raster bis ρ 1,15 bei ρ 1,05 (+3,74) |
| Sinkt W bei hoher Auslastung unter null? | Bei endlichem q ja: q 2 +1,91 bei ρ 0,95, −3,50 bei ρ 1,05 und −4,07 bei ρ 1,15; q 1 −2,22 bei ρ 0,90 und −3,66 bei ρ 0,95. Bei q unendlich in 0 von 35 Einstellungen signifikant negativ, W bleibt bis ρ 1,15 positiv (+1,66) (A4) |
| Bei kleiner Auslastung? | ρ 0,50: W = +0,01 in allen vier q, nicht signifikant (A3). Das ist der Boden: es geht kaum etwas verloren, das heißt nicht, dass sich die Verluste addieren |
| Wie groß ist die Rutschenbegrenzung? | W_max(q 2) ÷ W_max(q unendlich) = 7,16 ÷ 1,47 = 4,87 (A6; der Nenner ist der Randwert, kein Gipfel) |
| Hängt W am Bezug? | Ja. ρ 0,90, q 2: gegen G +4,76, gegen L +13,25 (Differenz +8,49); Gipfel gegen G bei ρ 0,80, gegen L bei ρ 0,90 (A17) |
| Hängt W an der Zuordnung? | Ja. K bei q 2, Bezug G: ρ 0,65 +14,88 (Z: +1,35), ρ 0,90 −2,74, ρ 0,95 −7,59 |
| Hilft eine längere Sammelfrist? | Sie verschiebt den Gipfel, sie beseitigt W nicht: Gipfel bei δ 400 bei ρ 0,80 (+7,16), bei δ 1500 bei ρ 0,90 (+6,86); bei ρ 0,75 +5,19 gegen +2,61 (SE 0,43) (A5) |
| Wie viel Spielraum hat die Frist? | Sechs feste Einstellungen S1 bis S6: signifikant positiv in 4 von 6 (S2 +2,95, S3 +7,16, S5 +1,83, S6 +7,06), keine negativ; S1 +0,48 und S4 +0,51 im Boden (A7). Mit paketbezogener Frist: bei τ 19200 ist W = 0 in 6 von 6 (Nullkontrolle: ein so großer Spielraum macht die Frist unwirksam, kein Befund); S3 und S6 wechseln das Vorzeichen im τ-Raster (S3 −11,84 bei τ 150, +16,00 bei τ 4800) (A9) |
| Mit welchen Läufen hängt es zusammen? | Rangkorrelation (Spearman) von W je Zufalls-Seed mit dem Verhältnis m_Z/m_G (größte Rutschenlast bei Z gegen die bei G): S2 +0,84, S3 +0,83, S6 +0,85 (A8); eine Korrelation, keine Ursache: beide hängen an der Last der Rutschen |
| Reicht eine Fluid-Rechnung ohne Ring? | Je 20 Zufalls-Seeds (11400 bis 11419) und 35 Einstellungen (Varianten V1 bis V5 × sieben Auslastungen ρ 0,55 bis 1,15, siehe „Begriffe“). Bei q unendlich: Klasse (positiv, null, negativ) getroffen in 34 von 35 Einstellungen, mittlerer Abstand 0,15 Pp, Spearman +0,97; bei q 2 ist das Fluid kleiner als die Simulation in 15 von 15 signifikant positiven Einstellungen; Rang und Höhe trifft das Fluid bei endlichem q nicht (A11) |
| Wie funktioniert der Mechanismus im kleinsten Fall? | Handbeispiel mit zwei Rutschen, Brüche, exakt: W = +10 Pp bei N 40 (Reserve), −35/3 Pp bei N 60 (Sättigung) (A12) |
| Gilt das auch beim Durchsatz in Überlast? | 27 von 51 Einstellungen sind Strukturzellen (24 im Boden); W_X ist in 27 von 27 negativ, in 25 signifikant. Der Überdeckungsanteil λ liegt im Median bei 0,64; 17 Zellen sind Minimum-nah, 10 Summe-nah (A10) |

Die Befunde gelten für dieses Modell mit den genannten Einstellungen (Spitze φ 0,5 mit w 0,2 im Raster); sie sagen nichts über einen wirklichen Hub.

## Nicht bestätigt

Erwartung vorab festgeschrieben, in der Messung verfehlt; die Aussagen stehen so auch auf der Seite. Dass R3, R5, B2, N1-a und N5-b verfehlt würden, war nach der Vormessung der Planung vorab ebenfalls erwartet (Aussage A14): sie sind hier aufgeführt, weil die Erwartung der Planung nicht eintrat.

* **A2, nur q unendlich (widerlegt):** Erwartet war bei q unendlich ein Gipfel von W bei ρ 0,70 bis 0,85. Gemessen: der größte Wert im Raster ρ 0,50 bis 0,95 liegt bei ρ 0,95 (+1,47 Pp, zwei Schritte rechts vom erwarteten Band); W steigt weiter bis +1,66 Pp bei ρ 1,15. Bei q unendlich gibt es bei Bezug G keinen Gipfel im Innern des Rasters. Die Lage dieses größten Werts ist von seinen Nachbarn nicht unterscheidbar (ρ 0,80 bis 0,95: +1,36 bis +1,47 Pp, Unterschiede höchstens etwa 1 SE); nach der vorab festgelegten Regel (größter Wert des Rasters) gilt A2 für q unendlich trotzdem als widerlegt. Bei Bezug L liegt der größte Wert bei q unendlich im Raster bis ρ 1,15 bei ρ 1,05 (+3,74 Pp).
* **R3, Decke im Raster bis ρ 0,95:** Erwartet war ein signifikant negatives W bei ρ ab 0,85 für mindestens zwei der drei q 1, 2, 4. Gemessen nur bei q 1 (ρ 0,90 und 0,95); bei q 2 und q 4 liegt der Wechsel jenseits von ρ 0,95.
* **R5, Fristreserve:** Erwartet war W nicht signifikant bei ρ 0,75, q 2, δ 1500. Gemessen: W = +2,61 Pp (SE 0,43), signifikant positiv; die Fristreserve verschiebt den Gipfel nach rechts (ρ 0,80 bei δ 400, ρ 0,90 bei δ 1500), sie beseitigt W nicht.
* **B2, paketbezogene Frist τ 600:** Erwartet war in mindestens 4 von 6 Einstellungen kein signifikant positives W. Gemessen: signifikant positiv in 4 von 6 (S1, S2, S4, S5), signifikant negativ in S3, nicht signifikant in S6.
* **N1-a, Minimum-Struktur:** Erwartet war „Minimum-nah“ in mindestens 70 % der Strukturzellen und ein λ-Median von mindestens 0,75. Gemessen: 17 von 27 (63 %) und 0,64.
* **N5-b, Bezug und Gipfel:** Erwartet war, dass der Gipfel von W bei beiden Bezügen höchstens 0,05 auseinander liegt. Gemessen (q 2): gegen G bei ρ 0,80, gegen L bei ρ 0,90, Abstand 0,10; die Klassen (positiv, null, negativ) sind in 10 von 10 Punkten gleich.
* **Urteil über die Strukturlesart** („Minimum-Struktur gibt negatives W, Reserve mit Schwelle positives, Einzelverlust an der Decke negatives“): **teils**. Die Reserve ist gestützt, die Decke nur bei endlichem q und kleinem Spielraum, die Minimum-Struktur nur teilweise (A14: R2 erfüllt; R3, R5, B2, N1-a, N5-b verfehlt).
* **Zuordnungen K und L sind nur teilweise vorgerechnet:** K nur bei q 2 und Bezug G, Bezug L nur bei q 2 und q unendlich; andere Zellen zeigt die Seite als „nicht vorgerechnet“.
* **Regel Z gegen ein Nachbarstück:** Die Zuordnungstabellen G, K, L und P sind gegen die Planungs-Vormessung bitgleich (Test `test_vormessung_gleich.py`; er überspringt sich, wenn die Planungsdateien fehlen, also in der CI und in diesem Repository allein; geprüft nur lokal, 2026-12-08); Z benutzt hier andere Zufallsströme und unterscheidet sich Seed für Seed, nur die Struktur (drei Ziele je Rutsche) ist gleich. Der Abgleich der Tabellen mit einem noch unveröffentlichten Nachbarstück der Linie wurde außerhalb dieses Repos geprüft und steht in keinem Test; Z-Zahlen dieser Demo dürfen nicht mit dem Nachbarstück verglichen werden.
* **Die Rezirkulation** (endliches q) als Ursache des Vorzeichenwechsels ist eine Deutung, kein Beweis (geprüft ist nur: das Fluid ohne Rezirkulation trifft bei q unendlich Klasse, Gipfel und Rang, bei q 2 nicht die Höhe).

## Abschaltprüfung

Der Kern wurde in fünf Prüfarten (T, Pr, V, S, Z; Tabelle) gegen eine andere Rechnung oder gegen sich selbst verglichen, und zwar für vier Bausteine: den Ring-Ablauf (T, Pr), die Rutschenbegrenzung q (V, Negativkontrolle), die Spitze (S) und die Zuordnung (Z). Fristen, Statistik, Verdikte und Fluid-Rechnung sind nicht einzeln abgeschaltet worden (sie haben eigene Tests). Die Prüfung umfasst 40 Schalterstellungen (Spitze an oder aus, Regel G, K, Z, P, q 1, 2, 3, 4, unendlich), je 6 Konfigurationen.

| Prüfart | Konfigurationen | Zellen von 40 | Abweichungen |
|---|---|---|---|
| T: zweite Umsetzung auf dem Takt (SimPy) | 240 | 40 | 0 |
| Pr: Protokollprüfer aus Zeitstempeln | 240 | 40 | 0 |
| V: Lindley-Vorgänger (nur q unendlich) | 48 | 8 | 0 |
| S: Spitze aus oder an (Selbstvergleich) | 240 | 40 | 0 |
| Z: Stromtrennung der Zuordnung (Selbstvergleich) | 240 | 40 | 0 |

Negativkontrollen (der Baustein wird absichtlich verändert und muss auffallen): q endlich gegen den q-blinden Vorgänger weicht in 189 von 192 Konfigurationen ab; 2 der 192 Konfigurationen haben keinen Verpasser, dort kann q nichts ändern, Spitze an gegen aus in 114 von 120, andere Zuordnung in 240 von 240.
S und Z sind Selbstvergleiche (derselbe Kern mit der Spitze bzw. der Zuordnung gewechselt); streng gegen eine unabhängige Rechnung gemessen sind T, Pr und V, und V nur bei q unendlich.

## Befunde und Korrekturen gegenüber der Vormessung

Die Planungs-Vormessung dient nur als Erwartung. Verschoben haben sich, ohne dass ein Urteil kippte: die Höhe von W (Gipfel bei q 2 hier +7,16, bei q 4 +7,25, bei q 1 +6,27; die Vormessung war höher), der Boden bei ρ 0,60 (hier +0,48 und nicht signifikant) und die Klassenzählung beim Durchsatzmaß (27 Strukturzellen, λ-Median 0,64). Ein Urteil gekippt hat die Gestalt von W bei q unendlich (hier monoton steigend, nicht mit Gipfel): A2 ist dort widerlegt.
**Plan falsch:** Die Paketzahl bei ρ 0,75 ist 4971 (je Lauf, Raster R) und nicht, wie geplant, etwa 1500; die Laufzeit blieb trotzdem unter der Grenze. Die Gegenprobe „Spitze aus“ ist nicht dieselbe Prüfung wie in der Vormessung: φ = 0 heißt „keine Spitze“, w hat dann keine Wirkung.

## Ehrliche Grenzen

* Die Höhe von W hängt an der Stichprobe der Zufalls-Seeds (die Hälften der 100 Zufalls-Seeds geben bei ρ 0,80 +6,99 und +7,34), am Bezug der Zuordnung und am Spielraum der Frist; das Vorzeichen an Auslastung, Rutschenplatz, Spielraum und Maß.
* Bodeneffekt: bei ρ 0,50 und in den festen Einstellungen S1 und S4 liegt schon der gemeinsame Verlust V_SZ unter 1 Pp, und W ist nicht signifikant. Das ist keine Aussage über Addition. Sind V_S und V_Z einzeln unter 1 Pp, kann W trotzdem signifikant sein (S2, S5, S6).
* Die Spitzenform im Raster ist φ 0,5 mit w 0,2; andere Formen nur in S4 und S6 und in den Varianten V2 und V3 der Fluid-Gegenprobe. Die Rutschen haben alle dieselbe Räumzeit.
* Zahlen aus anderen Modellen (dem Lager der Planung, `kai-gesamt-demo`) stehen hier nicht; **Modelle verschieden**, die Größen sind nicht vergleichbar. Ein Vergleich mit dem Vorzeichen in einem anderen Modell ist keine Aussage über einen Hub.
* Das Durchsatzmaß in Überlast (Faktoren E und Z, ρ_nom 1,2) unterscheidet sich vom Verspätungsanteil in Maß und Last zugleich.

## Quellenstufen

Die Demo benutzt keine Quelle der Stufe V (selbst geprüft). Zur Zuordnung von Zielen zu Rutschen und zur Wechselwirkung mit der Zahl der Eingabestellen: Fedtke und Boysen (2017, Transportation Science 51(1)); das ist die **Behauptung des Quellenberichts (Stufe K)**, die Zahlen wurden nicht gelesen und nicht übernommen.
Andere Quellen sind nicht benutzt; die Modelle und Zahlen sind ausgedacht.

## Zahl und Test

„Geprüft“ heißt: die Zahl steht in `data\*.json` (oder folgt daraus), und der Test rechnet sie mit den reinen Funktionen aus `dkg_evaluation.py` neu und findet sie in dieser README.

| Zahl oder Aussage | Test |
|---|---|
| Jede Zahl dieser README steht in `data\*.json`, in den Texten der Seite oder in den Konstanten des Kerns | `test_readme_zahlen_stehen_in_den_messreihen` |
| Befunde A1 bis A17 und ihre Urteile; 14, 0, 1, 2 | `test_readme_befunde_gleich_den_messreihen`, `test_urteile_gezaehlt` |
| Nicht bestätigt: A2 (q unendlich), R3, R5, B2, N1-a, N5-b | `test_readme_nicht_bestaetigt_gleich_der_seite` |
| Abschaltprüfung: 240/40, 240/40, 48/8, 240/40, 240/40; 189/192, 114/120, 240/240 | `test_readme_abschaltpruefung_gleich_den_messreihen` |
| Handbeispiel +10 Pp (N 40), −35/3 Pp (N 60) | `test_handwerte.py`, `test_app.py` |
| Bezug: W_L − W_G = V_S(G) − V_S(L) | `test_bezug.py` |
| Gegenprobe: ohne Spitze (φ = 0) ist W exakt 0 | `test_gegenprobe_ohne_spitze_ist_w_null` |
| Bei paketbezogener Frist wirkt δ nicht (S5 gleich S2) | `test_s5_gleich_s2_bei_paketbezogener_frist` |
| Zitate: Fundstelle Fedtke und Boysen, Stufe K, „Modelle verschieden“ | `test_zitate_haben_fundstelle_und_modelle_verschieden` |
| Grenze der Z-Tabelle gegen das Nachbarstück steht in README und Seite | `test_readme_nennt_die_kante_zum_nachbarstueck` |
| Keine verbotenen Wörter, echte Umlaute, „Zufalls-Seed“ | `test_keine_verbotenen_woerter`, `test_echte_umlaute_in_texten`, `test_zufalls_seed_schreibweise` |
| Bedeutung der Zählung (A10, A14, A17 bestätigen vorab erwartete Verfehlungen) und die Begriffsliste | `test_readme_sagt_was_die_zaehlung_bestaetigt_bedeutet`, `test_readme_begriffe_gleich_den_konstanten` |
| Gipfel von W nicht von der Nachbarschaft unterscheidbar (q 1, q 2, q unendlich; Bezug L bei q unendlich) | `test_readme_a2_gipfel_nicht_von_der_nachbarschaft_unterscheidbar` |
| A11: 20 Zufalls-Seeds, 35 Einstellungen | `test_readme_a11_nennt_seeds_und_einstellungen` |
| Draufsicht: jedes Paket genau einmal, Ort gleich (Platz + t) mod L, Füllstand höchstens q, Zähler gleich Prüfer, Verspätung gleich der Frist-Definition des Kerns, gepaarte Ströme | `tests/test_szene.py` |
| Draufsicht: Seite selbständig und ohne Aufruf nach außen, Zeichnung gegen die Szene mit Node geprüft | `tests/test_draufsicht.py` |
| Draufsicht: Zahlen und Aussagen des Abschnitts „Draufsicht“ | `test_die_zahlen_des_readme_abschnitts_draufsicht_sind_die_konstanten` |
| Diese Tabelle nennt nur vorhandene Tests | `test_tabelle_nennt_nur_vorhandene_tests` |
| Die Messreihen sind bitgleich neu erzeugbar (`--check`, 13 Teile) | Messung dieser README (`tools\dkg_make_*.py --check`), nicht im Test; der Test rechnet Stichproben neu (`test_vorgerechnet.py`) |

## Verifikation

* **Kern gegen andere Rechnungen:** zweite Umsetzung auf dem Takt, Lindley-Vorgänger, Protokollprüfer (Abschnitt „Abschaltprüfung“), Fluid-Rechnung in Brüchen gegen Gleitkomma, Überdeckungsanteil gegen Mengenzählung (`tests/test_oracle_*.py`).
* **Kernbeschreibung:** `KERN.md` und der Abgleich `tools/kern_abgleich.py` (240 Konfigurationen, Prüfsummen in `tests/kern_pruefsummen.json`); der Kern bindet SimPy nicht ein (`test_kern_ohne_simpy.py`).
* **Aussagen:** Urteilsfunktionen mit beiden Seiten jeder Schwelle (`test_verdikte.py`); Zählung aus den Messreihen neu gerechnet (`test_vorgerechnet.py`).
* **Presets:** 8 Beispiele, jeder Wert im Reglerbereich, jede gewählte Zelle vorgerechnet (`tests/test_presets.py`).
* **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler am Minimum und Maximum, jede Stellung der Auswahlen, Adresszeile), Layout (Schnellstart oben in der Seitenleiste, fester Kopf, aktives Preset hervorgehoben), Footer.

## Tests

Die Tests laufen mit `pytest tests/`. Einzelne Gesamtzahlen stehen nicht in dieser README, damit sie nicht veralten; `tools/readme_test_counts.py` im Website-Repo prüft Zahlen, wo sie genannt werden.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Seitenleiste, vier Reiter, Bestätigungsblock, Nicht bestätigt, Mathematik |
| `dkg_algorithm.py`, `dkg_scenario.py`, `dkg_rng.py` | Kern: Ring-Simulator, Konfiguration und Zuordnungen, Zufallsströme (SplitMix64) |
| `dkg_experiment.py`, `dkg_evaluation.py`, `dkg_fluid.py` | Vier-Zellen-Rechnung, Kennzahlen und Urteilsfunktionen, Fluid-Rechnung in Brüchen |
| `dkg_pruefer.py`, `dkg_vorgaenger.py`, `dkg_ring_takt.py`, `dkg_takt.py`, `dkg_abschaltung.py` | Protokollprüfer, Lindley-Vorgänger, zweite Umsetzung auf dem Takt, Abschaltprüfung (nur Tests) |
| `dkg_constants.py` | feste Annahmen, Raster, Farben (Teil des Kerns, Prüfsumme) |
| `dkg_daten.py` | Zugriff auf die Messreihen in `data\` |
| `dkg_presets.py` | Regler, Permalink, 8 Beispiele (Schnellstart in der Seitenleiste), Auswahlen der Draufsicht |
| `dkg_szene.py` | Draufsicht: macht aus dem Protokoll eines Laufs eine Szene (nur Lesen, der Kern bleibt unverändert) |
| `dkg_draufsicht.html` | Draufsicht: selbständige Seite mit Animation (Canvas, ohne Aufruf nach außen) |
| `dkg_visualization.py`, `dkg_layout.py` | Plotly-Abbildungen (Achsen gesperrt), fester Kopf |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden |
| `data/` | vorgerechnete Messreihen (Raster, Fluid-Gegenprobe, Durchsatzmaß, feste Einstellungen, Aussagen) |
| `tools/` | Vorrechnen (`dkg_vorrechnen.py` als gemeinsame Bibliothek, `dkg_make_*.py` zum Rechnen und mit `--check`), Abgleich des Kerns (`kern_abgleich.py`) |
| `kern_zweit/` | zweite Umsetzung des Kerns nur aus `KERN.md` (blind geschrieben) mit `LUECKEN.md` (Lücken der Beschreibung) und `VERGLEICH.md` |
| `kern_abgleich_konfigs.json`, `kern_abgleich_erwartet.json` | 240 Konfigurationen des Abgleichs und ihre Prüfsummen (`tools/kern_abgleich.py`) |
| `KERN.md`, `BAU_HYPOTHESEN.md`, `BAUSTAND.md` | Beschreibung des Kerns, festgeschriebene Hypothesen, Baustand |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit-Bibliotheken, Laufzeit plus pytest |
| `tests/` | Orakel, Abschaltprüfung, Messreihen, Urteile, Aussagen, Presets, Layout, AppTest, Footer, Importe, Draufsicht (`test_szene.py`, `test_draufsicht.py` mit `draufsicht_pruefen.js`) |

## Bewusst nicht enthalten

Überlaufrutsche, Rundenobergrenze, gemischte Räumzeiten je Rutsche, gestaffelte Fristen je Tor, Besetzungsregeln, ein Optimum der Eingabestellen und Daten einer realen Anlage. Ein Zufalls-Seed-Regler fehlt, weil die Messreihen vorgerechnet sind; die Seite rechnet nur das Handbeispiel und die einzelnen Läufe der Draufsicht.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Die Prüfung der Zeichnung der Draufsicht braucht Node (`node` im Pfad); ohne Node wird sie übersprungen.

Gebaut mit Streamlit und Plotly; SimPy dient nur der zweiten Umsetzung des Rings in den Tests und der Abschaltprüfung.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
