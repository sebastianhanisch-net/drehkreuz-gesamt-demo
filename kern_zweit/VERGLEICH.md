# Vergleich Kern gegen blinde Zweitumsetzung (2026-12-08)

Verglichen: `kern_abgleich_erwartet.json` (Kern, `dkg_*.py`) gegen `zweit_ergebnis.json` (nur aus `KERN.md` gebaut, ohne Einsicht in `dkg_*.py`, Tests und Erwartungsdatei).
Ergebnis: **240 von 240 Konfigurationen identisch** in allen Feldern (n, assign, erste, zaehler und alle sechs SHA-256-Hashes der Zeitstempel-Felder), 0 Abweichungen.
Die Zweitumsetzung nannte 18 Lücken in `KERN.md` (`LUECKEN.md`); keine davon führte zu einer Abweichung. Vergleich durch den Aufrufer, nicht durch den Bau-Helfer.
Grenze: gleiche Konfigurationsmenge wie beim Kern-Abgleich (Zufalls-Seeds 7000 bis 7239); die Zweitumsetzung deckt die Konfigurationen der Datei ab, nicht jeden Parameterpunkt der App.
