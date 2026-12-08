"""Konstanten des Hub-Modells (ausgedachtes Modell, keine Branchendaten): Ringgeometrie, Zufallszwecke, feste Einstellungen S1 bis S6, Raster, Zufalls-Seeds.

Das Modell ist das von `lagersimulation-planung\\vormessung\\v2\\HYPOTHESEN.md` Abschnitt 0; die Beschreibung des Baus steht in KERN.md."""

# ---- Ring und Rutschen --------------------------------------------------------------------------------------------------------------------
L_RING = 60                    # Plätze (Trays) auf dem Ring; Tray j steht im Tick t am Ort (j + t) mod L
N_RUTSCHEN = 12                # Rutschen an den Orten 5 c + 2
N_ZIELE = 36                   # Ziele, je Rutsche drei
ZIELE_JE_RUTSCHE = 3
ZAEHLGRENZE_G = 3              # Zählgrenze der Regel G (LPT mit höchstens drei Zielen je Rutsche)
UNENDLICH = 10 ** 9            # „q unendlich“: Rutschenbegrenzung aus
K_MAX = 12                     # mehr Eingabestellen als Rutschen gibt es nicht (Orte wären nicht verschieden)

# ---- Standardeinstellung ------------------------------------------------------------------------------------------------------------------
P_FENSTER = 20000              # Anlieferfenster in Ticks
R_MITTEL = 24                  # mittlere Räumzeit in Ticks
K_STANDARD, G_STANDARD, S_STANDARD = 4, 4, 0.5
Q_WERTE = (1, 2, 4, UNENDLICH)
SPITZE_STANDARD = (0.5, 0.2)   # (phi, w)
DELTA_STANDARD = 400
GEWICHT_EINS = 10 ** 9         # Zielgewicht des Ziels 0: ganzzahlig, gerundet auf 1e-9 des Gewichts 1

# ---- Zufallszwecke (je Zufalls-Seed und Nummer ein eigener Strom) -------------------------------------------------------------------------
ZWECK_ANKUNFT, ZWECK_ZIEL, ZWECK_RAEUM, ZWECK_ZUORDNUNG, ZWECK_ANZAHL = 1, 2, 3, 4, 5   # 5 ist reserviert (Poisson-Zahl; der Bau benutzt feste Paketzahlen)

# ---- Frist --------------------------------------------------------------------------------------------------------------------------------
KAPPE_NACH_P = 80000           # Läufe „bis zur Leerung“ enden spätestens bei P + KAPPE_NACH_P (kein Lauf bleibt offen, Plan 8, Randfälle)

# ---- Feste Einstellungen S1 bis S6 (rho_avg, phi, w, delta) -------------------------------------------------------------------------------
FEST = {
    "S1": (0.60, 0.5, 0.2, 400),
    "S2": (0.70, 0.5, 0.2, 400),
    "S3": (0.80, 0.5, 0.2, 400),
    "S4": (0.70, 0.3, 0.3, 400),
    "S5": (0.70, 0.5, 0.2, 1000),
    "S6": (0.70, 0.6, 0.1, 400),
}

# ---- Raster -------------------------------------------------------------------------------------------------------------------------------
RHO_RASTER = tuple(round(0.50 + 0.05 * i, 2) for i in range(10))          # 0,50 bis 0,95
RHO_RASTER_BREIT = RHO_RASTER + (1.05, 1.15)
DELTAS = (0, 100, 200, 400, 700, 1000, 1500)
TAUS = (150, 300, 600, 1200, 2400, 4800, 9600, 19200)
SCHIEFEN = (0.0, 0.3, 0.6, 0.9, 1.2)                                       # s-Werte der Abgleich- und Abschaltprüfung

# ---- Zufalls-Seeds ------------------------------------------------------------------------------------------------------------------------
BAU_SEEDS = tuple(range(11400, 11500))     # 100 frische Zufalls-Seeds für R, B, N2, N4, N5 (in dieser Demo vorgerechnet, Bauabschnitt S2)
VORPROBE_SEEDS = tuple(range(4001, 4041))  # nur Vorproben des Kerns (BAU_HYPOTHESEN.md, K9 und K10), keine README-Zahlen

# ---- Signifikanz --------------------------------------------------------------------------------------------------------------------------
SIG_PP = 1.0                   # |W| mindestens 1 Pp ...
SIG_SE = 2.0                   # ... und mindestens 2 Standardfehler
BODEN_PROZENT = 2.0            # Strukturzelle: beide Einzelverluste mindestens 2 %
LAMBDA_SCHWELLE = 0.5          # Überdeckungsanteil: oberhalb Minimum-nah, unterhalb Summe-nah (mit 2 Standardfehlern Abstand)
