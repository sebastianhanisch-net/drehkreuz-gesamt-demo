"""Kennzahlen, Statistik und Verdikte (reine Funktionen). Die App ruft `getattr(st, art)(text)` und rechnet nichts selbst; jede Zahl in den Texten kommt aus diesen Funktionen.

W = V_SZ - V_S - V_Z + V_G (Verspätungsanteile in Pp aller Pakete, gepaart je Zufalls-Seed): positiv heißt, der gemeinsame Verlust ist größer als die Summe der Einzelverluste.
Signifikant heißt |W| >= 1 Pp und |W| >= 2 Standardfehler. Der Überdeckungsanteil lambda = -W_X / min(L_E, L_Z) ist 0 bei Addition und 1 bei Minimum-Struktur."""

import math
import statistics

import dkg_constants as C

# ---- Zählungen und Kennzahlen eines Laufs ----------------------------------------------------------------------------------------------------


def spaet_sammel(res: dict, frist: int) -> int:
    """Zahl der Pakete, die bis einschließlich Tick `frist` nicht fertig verladen sind (offene Räumung zählt als verspätet)."""
    return sum(1 for v in res["loaded"] if v < 0 or v > frist)


def spaet_paket(res: dict, tau: int) -> int:
    """Zahl der Pakete mit Durchlaufzeit (Ankunft bis Verladung) größer als tau oder noch nicht verladen."""
    return sum(1 for a, v in zip(res["arr"], res["loaded"]) if v < 0 or v - a > tau)


def anteil_pp(zahl: int, n: int) -> float:
    return 0.0 if n == 0 else 100.0 * zahl / n


def durchsatz(res: dict, warm: int, ende: int) -> float:
    """Räumungen je Tick im Messfenster (warm <= t < ende); `res` muss mit denselben warm und ende gelaufen sein."""
    return res["fenster"] / float(ende - warm)


def verlust_prozent(x_ref: float, x: float) -> float:
    """Verlust an Durchsatz in Prozent der Referenz."""
    return 100.0 * (x_ref - x) / x_ref


# ---- Statistik ----------------------------------------------------------------------------------------------------------------------------


def mittel_se(werte) -> tuple[float, float]:
    """Mittel und Standardfehler s / sqrt(n) (Stichprobenabweichung mit n - 1); bei n = 1 ist der Standardfehler nan. Summen mit fsum (reihenfolgeunabhängig)."""
    x = [float(v) for v in werte]
    n = len(x)
    if n == 0:
        return float("nan"), float("nan")
    m = math.fsum(x) / n
    if n < 2:
        return m, float("nan")
    var = math.fsum((v - m) * (v - m) for v in x) / (n - 1)       # Produkt statt `** 2`: pow aus der C-Bibliothek weicht zwischen Windows und Linux im letzten Bit ab
    return m, math.sqrt(var / n)


def signifikant(w: float, se: float) -> bool:
    """|W| >= 1 Pp und |W| >= 2 Standardfehler; ohne Standardfehler (nan) nie."""
    if not math.isfinite(se) or not math.isfinite(w):
        return False
    return abs(w) >= C.SIG_PP and abs(w) >= C.SIG_SE * se


def klasse_w(w: float, se: float) -> int:
    """+1 signifikant positiv, -1 signifikant negativ, 0 nicht signifikant."""
    if not signifikant(w, se):
        return 0
    return 1 if w > 0 else -1


def spearman(x, y) -> float:
    """Rangkorrelation nach Spearman (mittlere Ränge bei Gleichstand), reine Python-Rechnung."""
    def raenge(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for m in range(i, j + 1):
                r[order[m]] = (i + j) / 2.0 + 1.0
            i = j + 1
        return r
    rx, ry = raenge(list(x)), raenge(list(y))
    mx, my = math.fsum(rx) / len(rx), math.fsum(ry) / len(ry)
    sxy = math.fsum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = math.fsum((a - mx) * (a - mx) for a in rx)
    syy = math.fsum((b - my) * (b - my) for b in ry)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else float("nan")


def gipfel(xs, ws):
    """(x, W) der Stelle mit dem größten W; bei Gleichstand die kleinste Stelle."""
    i = max(range(len(ws)), key=lambda i: (ws[i], -i))
    return xs[i], ws[i]


# ---- Texte ----------------------------------------------------------------------------------------------------------------------------


def zahl(x: float, stellen: int = 1, vorzeichen: bool = False) -> str:
    """Dezimalkomma und echtes Minuszeichen."""
    s = ("{:+.%df}" if vorzeichen else "{:.%df}") % stellen
    return s.format(x).replace(".", ",").replace("-", "−")


def verdikt_w(w: float, se: float, n: int, bezug: str = "G", einstellung: str = "", einzelverluste=None) -> tuple[str, str]:
    """Verdikt über die Wechselwirkung W als (Art, Text); Art ist eine Streamlit-Funktion (warning, info).

    Fälle: signifikant positiv (größer als die Summe), signifikant negativ (kleiner), nicht signifikant („im Rauschen“), nicht bewertbar (n < 2: kein Standardfehler).
    `einzelverluste` = (V_S, V_Z) in Pp: sind beide unter 1 Pp, weist der Text auf den Bodeneffekt hin (nichts geht verloren, also keine Wechselwirkung)."""
    wo = ("Bei %s " % einstellung) if einstellung else ""
    kopf = "%sW = %s Pp (SE %s; %d Zufalls-Seeds; Bezug %s)" % (wo, zahl(w, 1, True), zahl(se, 1), n, bezug) if math.isfinite(se) else \
        "%sW = %s Pp (%d Zufalls-Seed, Bezug %s)" % (wo, zahl(w, 1, True), n, bezug)
    if not math.isfinite(se):
        return "warning", "%s: ohne mindestens zwei Zufalls-Seeds gibt es keinen Standardfehler, W lässt sich nicht beurteilen." % kopf
    if signifikant(w, se):
        if w > 0:
            return "warning", ("%s: der gemeinsame Verspätungsanteil ist **größer** als die Summe der Einzelverluste; signifikant (mindestens 1 Pp und 2 SE). "
                               "Zähleinheit: Pp aller Pakete." % kopf)
        return "info", ("%s: der gemeinsame Verspätungsanteil ist **kleiner** als die Summe der Einzelverluste; signifikant (mindestens 1 Pp und 2 SE). "
                        "Zähleinheit: Pp aller Pakete." % kopf)
    text = "%s: im Rauschen, kein signifikanter Unterschied zur Summe der Einzelverluste (nötig sind mindestens 1 Pp und 2 SE)." % kopf
    if einzelverluste is not None and max(abs(einzelverluste[0]), abs(einzelverluste[1])) < C.SIG_PP:
        text += (" Es geht kaum etwas verloren (V_S %s Pp, V_Z %s Pp): hier gibt es keine Wechselwirkung, weil nichts zu überlagern ist, nicht weil die Verluste "
                 "sich addieren." % (zahl(einzelverluste[0], 1, True), zahl(einzelverluste[1], 1, True)))
    return "info", text


def zaehlung(paare, einheit: str = "Einstellungen") -> dict:
    """Zählung über Paare (W, SE): signifikant positiv, signifikant negativ, nicht signifikant, nicht bewertbar (SE nan). Ergebnis mit Zahlen und Text."""
    pos = neg = ns = nb = 0
    for w, se in paare:
        if not math.isfinite(se) or not math.isfinite(w):
            nb += 1
        elif signifikant(w, se):
            if w > 0:
                pos += 1
            else:
                neg += 1
        else:
            ns += 1
    m = pos + neg + ns + nb
    text = "%d von %d %s signifikant positiv, %d signifikant negativ, %d nicht signifikant" % (pos, m, einheit, neg, ns)
    if nb:
        text += ", %d nicht bewertbar" % nb
    return {"pos": pos, "neg": neg, "ns": ns, "nb": nb, "m": m, "text": text}


def ueberdeckung(w_x, l_e, l_z, se=0) -> dict:
    """Überdeckungsanteil lambda = -W_X / min(L_E, L_Z) (alle Größen in Pp; Brüche sind erlaubt) und seine Klasse.

    Boden: der kleinere Einzelverlust liegt unter 2 %, dann sagt W_X nichts (keine Strukturzelle). Sonst Minimum-nah, wenn lambda - 2 SE > 0,5;
    Summe-nah, wenn lambda + 2 SE < 0,5; sonst offen. 0 = additiv (L_EZ = L_E + L_Z), 1 = Minimum-Struktur (L_EZ = max(L_E, L_Z))."""
    kleiner = min(l_e, l_z)
    if kleiner < C.BODEN_PROZENT:
        return {"lam": None, "klasse": "Boden", "struktur": False, "text": "Boden: ein Einzelverlust liegt unter 2 %, W_X sagt hier nichts"}
    lam = -w_x / kleiner
    if lam - 2 * se > C.LAMBDA_SCHWELLE:        # Brüche und Gleitkommazahlen lassen sich exakt vergleichen
        klasse = "Minimum-nah"
    elif lam + 2 * se < C.LAMBDA_SCHWELLE:
        klasse = "Summe-nah"
    else:
        klasse = "offen"
    wert = float(lam)
    return {"lam": lam, "klasse": klasse, "struktur": True,
            "text": "λ = %s (0 additiv, 1 Minimum): %s" % (zahl(wert, 2), klasse)}


def ueberdeckung_zaehlung(ergebnisse) -> dict:
    """Zählung über Ergebnisse von `ueberdeckung`: Strukturzellen, Klassen, Median von lambda."""
    struktur = [e for e in ergebnisse if e["struktur"]]
    klassen = {k: sum(1 for e in struktur if e["klasse"] == k) for k in ("Minimum-nah", "Summe-nah", "offen")}
    lams = [float(e["lam"]) for e in struktur]
    med = statistics.median(lams) if lams else float("nan")
    text = "%d Strukturzellen von %d Zellen; λ im Median %s; Minimum-nah %d, Summe-nah %d, offen %d" % (
        len(struktur), len(ergebnisse), zahl(med, 2), klassen["Minimum-nah"], klassen["Summe-nah"], klassen["offen"])
    return {"struktur": len(struktur), "m": len(ergebnisse), "klassen": klassen, "median": med, "text": text}


# ---- Texte der Reiter: reine Funktionen über vorgerechneten Zellen (S3) -----------------------------------------------------------------------
# Jede Zahl in diesen Texten kommt aus den übergebenen Zellen (data\*.json); der Wortlaut hält sich an das, was gemessen ist: verfehlte oder widerlegte Punkte heißen „nicht bestätigt“.


def q_text(q) -> str:
    return "unendlich" if q >= C.UNENDLICH else str(q)


def einstellung_text(rho: float, q, regel: str, delta: int) -> str:
    return "ρ %s, q %s, Zuordnung %s, δ %d" % (zahl(rho, 2), q_text(q), regel, delta)


def satz_haelften(w_h1: float, w_h2: float, n: int) -> str:
    """Stichprobenabhängigkeit der Höhe: W aus der ersten und der zweiten Hälfte der Zufalls-Seeds."""
    return ("Dieselbe Einstellung mit der ersten und der zweiten Hälfte der Zufalls-Seeds (je %d): W = %s und %s Pp. Die Höhe von W schwankt mit der Stichprobe; "
            "Aussagen nennen darum die Zahl der Zufalls-Seeds." % (n // 2, zahl(w_h1, 1, True), zahl(w_h2, 1, True)))


def verdikt_verlauf(rhos, ws, ses, q, bezug: str = "G", regel: str = "Z", delta: int = 400) -> tuple[str, str]:
    """Verdikt über W(ρ) bei festem q, Zuordnung und Bezug: Zählung, größter Wert (Gipfel im Innern oder am Rand des Rasters) und Lage des Vorzeichenwechsels."""
    rhos = list(rhos)
    paare = list(zip(ws, ses))
    z = zaehlung(paare, "ρ-Punkten")
    xg, wg = gipfel(rhos, ws)
    ig = rhos.index(xg)
    kl = [klasse_w(w, s) for w, s in paare]
    wechsel = next(((rhos[i - 1], rhos[i]) for i in range(1, len(kl)) if kl[i] == -1 and 1 in kl[:i]), None)
    text = "Bei q %s, Zuordnung %s gegen Bezug %s, δ %d: %s." % (q_text(q), regel, bezug, delta, z["text"])
    if ig in (0, len(rhos) - 1):
        text += (" Größtes W: %s Pp (SE %s) bei ρ %s, am Rand des Rasters ρ %s bis %s: kein Gipfel im Innern." % (
            zahl(wg, 1, True), zahl(ses[ig], 1), zahl(xg, 2), zahl(rhos[0], 2), zahl(rhos[-1], 2)))
    else:
        text += " Größtes W: %s Pp (SE %s) bei ρ %s (Gipfel im Innern des Rasters ρ %s bis %s)." % (
            zahl(wg, 1, True), zahl(ses[ig], 1), zahl(xg, 2), zahl(rhos[0], 2), zahl(rhos[-1], 2))
    if wechsel:
        text += (" Das Vorzeichen wechselt zwischen ρ %s und ρ %s: danach ist der gemeinsame Verspätungsanteil signifikant kleiner als die Summe der Einzelverluste." % (
            zahl(wechsel[0], 2), zahl(wechsel[1], 2)))
    elif -1 in kl:
        text += " W ist signifikant negativ, ohne dass davor ein signifikant positiver Punkt liegt."
    else:
        text += " W ist in keinem Punkt des Rasters signifikant negativ."
    return "info", text + " Zähleinheit: Auslastung ρ, W in Pp aller Pakete."


def _bereich(werte, stellen: int = 1, vorzeichen: bool = True) -> str:
    lo, hi = min(werte), max(werte)
    return zahl(lo, stellen, vorzeichen) if lo == hi else "%s bis %s" % (zahl(lo, stellen, vorzeichen), zahl(hi, stellen, vorzeichen))


def verdikt_spielraum(name: str, taus, ws, ses, vss, w_sammel: float, se_sammel: float, regel: str = "Z") -> tuple[str, str]:
    """Verdikt über W(τ) einer festen Einstellung: bei welchem Spielraum W negativ, positiv oder null ist und wie groß der Spitzenverlust V_S dort ist."""
    kl = [klasse_w(w, s) for w, s in zip(ws, ses)]
    neg = [i for i, k in enumerate(kl) if k == -1]
    pos = [i for i, k in enumerate(kl) if k == 1]
    teile = []
    if neg:
        teile.append("bei Spielraum τ = %s Ticks ist W signifikant negativ (%s Pp; die Spitze allein macht dort %s Pp der Pakete verspätet)" % (
            ", ".join(str(taus[i]) for i in neg), _bereich([ws[i] for i in neg]), _bereich([vss[i] for i in neg], 1, False)))
    if pos:
        ig = max(pos, key=lambda i: (ws[i], -i))
        teile.append("bei τ = %s Ticks signifikant positiv (größtes W %s Pp bei τ %d, dort macht die Spitze allein %s Pp der Pakete verspätet)" % (
            ", ".join(str(taus[i]) for i in pos), zahl(ws[ig], 1, True), taus[ig], zahl(vss[ig], 1)))
    if not neg and not pos:
        teile.append("bei keinem Spielraum des Rasters ist W signifikant")
    kopf = "Einstellung %s, Zuordnung %s gegen Bezug G, q 2: " % (name, regel)
    ende = " Bei τ = %d Ticks ist W %s Pp." % (taus[-1], zahl(ws[-1], 2, True))
    sammel = " Die Sammelfrist (D = P + δ) gibt W = %s Pp (SE %s)." % (zahl(w_sammel, 1, True), zahl(se_sammel, 1))
    return "info", kopf + "; ".join(teile) + "." + ende + sammel + " Zähleinheit: Spielraum in Ticks, W in Pp aller Pakete."


def verdikt_fluid(a11: dict, q1: dict | None = None, q2: dict | None = None, m: int = 35) -> tuple[str, str]:
    """Verdikt über die Fluid-Rechnung ohne Ring gegen die Simulation (Aussage A11, q unendlich, `m` Einstellungen) und, wenn angegeben, gegen q 2 und q 1.
    `q1`, `q2`: {"sim_neg": signifikant negative Zellen der Simulation, "fluid_neg": davon mit negativem Fluid-Wert, "m": Zellen}."""
    treffer = int(round(a11["klassentreffer"] * m))
    text = ("Die Fluid-Rechnung ohne Ring trifft die Simulation ohne Rutschenbegrenzung (q unendlich; %d Einstellungen) in der Klasse (positiv, null, negativ) in %d von %d, "
            "während die häufigste Klasse der Simulation %s der Einstellungen ausmacht; mittlerer Abstand %s Pp gegen %s Pp der besten konstanten Vorhersage; "
            "Gipfel in %d von 5 Varianten; Rangkorrelation %s." % (
                m, treffer, m, "%d %%" % round(100 * a11["haeufigste_klasse"]), zahl(a11["mae"], 2), zahl(a11["mae_konstant"], 2), a11["gipfel_treffer"],
                zahl(a11["spearman"], 2, True)))
    text += (" Bei q 2 liegt das Fluid unter der Simulation in %d von %d signifikant positiven Einstellungen (Median Simulation geteilt durch Fluid %s): "
             "die Höhe erklärt es dort nicht." % (a11["q2_fluid_kleiner"], a11["q2_signifikant_positiv"], zahl(a11["q2_median_sim_durch_fluid"], 1)))
    for q, d in ((2, q2), (1, q1)):
        if d is not None:
            text += " Signifikant negatives W der Simulation bei q %d: in %d von %d Einstellungen, das Fluid sagt davon in %d ein negatives W voraus." % (
                q, d["sim_neg"], d["m"], d["fluid_neg"])
    text += " Das ist eine Deutung, kein Beweis: Die Rezirkulation (endliches q) ist nicht als Ursache nachgewiesen."
    return "info", text


def verdikt_ueberdeckung(a10: dict) -> tuple[str, str]:
    """Verdikt über das Durchsatzmaß in Überlast (Aussage A10): Zählung der Strukturzellen und Überdeckungsanteil; „Minimum-Struktur“ nur, wenn die Schwelle erreicht ist (hier nicht)."""
    k = a10["klassen"]
    text = ("Beim Durchsatzmaß in Überlast (ρ_nom 1,2; %d verschiedene Einstellungen) sind %d Strukturzellen (beide Einzelverluste mindestens 2 %%), %d Einstellungen sind Boden. "
            "W_X ist in %d von %d Strukturzellen negativ (%d signifikant, %d signifikant positiv). Der Überdeckungsanteil λ liegt im Median bei %s (0 additiv, 1 Minimum): "
            "Minimum-nah %d, Summe-nah %d, offen %d. Die Verluste addieren sich also nicht, werden aber nur teilweise überdeckt." % (
                a10["von_einstellungen"], a10["n_struktur"], a10["boden"], a10["negativ"], a10["n_struktur"], a10["sig_negativ"], a10["sig_positiv"],
                zahl(a10["lam_median"], 2), k["Minimum-nah"], k["Summe-nah"], k["offen"]))
    if a10["teile"]["n1a_verfehlt"]:
        text += (" „Minimum-Struktur“ ist nicht bestätigt: Minimum-nah in %d %% der Strukturzellen (Schwelle 70 %%), λ im Median %s (Schwelle 0,75)." % (
            round(100 * a10["n1a_minimum_nah_anteil"]), zahl(a10["lam_median"], 2)))
    return "info", text + " Anderes Maß und andere Last als in den Reitern 1 bis 3: kein Vergleich der Größen."


def _w(m: dict, schluessel: str, stellen: int = 1) -> str:
    return zahl(m[schluessel], stellen, True)


def messung_text(nr: str, m: dict) -> str:
    """Eine Zeile „Messung im Bau“ je Aussage A1 bis A17 aus den gespeicherten Zählungen (`bestaetigung_aussagen.json`)."""
    if nr == "A1":
        w = ", ".join("%s %s" % (zahl(float(r), 2), zahl(v, 1, True)) for r, v in m["W"].items())
        return "%s (q 2, Z gegen G, δ 400); W je ρ: %s." % (m["zaehlung"]["text"], w)
    if nr == "A2":
        teile = []
        for q in ("1", "2", "4", "inf"):
            e = m["q=" + q]
            teile.append("q %s: Gipfel ρ %s, %s (SE %s)%s" % ("unendlich" if q == "inf" else q, zahl(e["gipfel_rho"], 2), zahl(e["W_max"], 1, True), zahl(e["se"], 1),
                                                          "" if e["urteil"] == "bestätigt" else ", %d Schritte außerhalb des erwarteten Bandes: widerlegt" % e["schritte_ausserhalb"]))
        return "; ".join(teile) + "."
    if nr == "A3":
        return "ρ 0,50: W = %s Pp in q 1, 2, 4, unendlich, nicht signifikant (%d von 4)." % (", ".join(zahl(m["W"][q], 2, True) for q in ("1", "2", "4", "inf")), m["nicht_signifikant"])
    if nr == "A4":
        return ("q 1: signifikant negativ bei ρ 0,90 und 0,95 (%d von 2 Punkten); q 2: bei ρ 1,05 oder 1,15 in %d von 5 Varianten; q unendlich: signifikant negativ in %d von 35 Einstellungen." % (
            m["q1_negativ"], m["q2_varianten_mit_negativ"], m["qinf_signifikant_negativ_von_35"]))
    if nr == "A5":
        return ("Gipfel bei δ 400: ρ %s (%s); bei δ 1500: ρ %s (%s); W bei ρ 0,75: %s (δ 400) gegen %s (δ 1500, SE %s)." % (
            zahl(m["gipfel_delta400"][0], 2), zahl(m["gipfel_delta400"][1], 1, True), zahl(m["gipfel_delta1500"][0], 2), zahl(m["gipfel_delta1500"][1], 1, True),
            _w(m, "W_rho075_delta400"), _w(m, "W_rho075_delta1500"), zahl(m["se_rho075_delta1500"], 2)))
    if nr == "A6":
        return "W_max(q 2) ÷ W_max(q unendlich) = %s ÷ %s = %s." % (zahl(m["W_max_q2"], 2), zahl(m["W_max_qinf"], 2), zahl(m["verhaeltnis"], 2))
    if nr == "A7":
        return "%s; W: %s." % (m["zaehlung"]["text"], ", ".join("%s %s" % (s, zahl(w, 2, True)) for s, w in m["W"].items()))
    if nr == "A8":
        return "Spearman von W je Zufalls-Seed mit m_Z/m_G (Korrelation, keine Ursache): %s." % ", ".join("%s %s" % (s, zahl(r, 2, True)) for s, r in m["spearman"].items())
    if nr == "A9":
        vs = [e["V_S_dort"] for e in m["je_einstellung"].values()]
        return ("τ = 19200 (Nullkontrolle, kein Befund): W = 0 in %d von 6; Vorzeichenwechsel im τ-Raster in %d von 6 (S3, S6); größtes W bei V_S zwischen %s und %s Pp in %d von 6." % (
            m["n_tau19200_null"], m["n_vorzeichenwechsel"], zahl(min(vs), 1), zahl(max(vs), 1), m["n_uebergang"]))
    if nr == "A10":
        return "%s; W_X negativ in %d von %d (%d signifikant, %d positiv); Minimum-nah %d %%." % (
            m["text"], m["negativ"], m["n_struktur"], m["sig_negativ"], m["sig_positiv"], round(100 * m["n1a_minimum_nah_anteil"]))
    if nr == "A11":
        return "Klassentreffer %d von 35 (häufigste Klasse %d %%), mittlerer Abstand %s Pp, Gipfel %d von 5, Spearman %s; q 2: Fluid kleiner in %d von %d." % (
            round(m["klassentreffer"] * 35), round(100 * m["haeufigste_klasse"]), zahl(m["mae"], 2), m["gipfel_treffer"], zahl(m["spearman"], 2, True),
            m["q2_fluid_kleiner"], m["q2_signifikant_positiv"])
    if nr == "A12":
        return "W = +%s Pp (N 40), %s Pp (N 60); λ = %s, %s, %s; Bezug: W gegen G %s, gegen L %s Pp (Brüche, exakt)." % (
            m["W_N40_Pp"], m["W_N60_Pp"].replace("-", "−"), m["lambda"]["additiv"], m["lambda"]["minimum"], m["lambda"]["gedacht"], m["W_gegen_G"], m["W_gegen_L"])
    if nr == "A13":
        a, k, z = m["abweichungen"], m["konfigurationen"], m["zellen"]
        arten = ("T", "Pr", "V", "S", "Z")
        n = m["negativ"]
        return ("Abweichungen %s in T, Pr, V, S, Z (Konfigurationen %s; Zellen %s); Negativkontrollen: q %d/%d, Spitze %d/%d, Zuordnung %d/%d." % (
            ", ".join(str(a[x]) for x in arten), ", ".join(str(k[x]) for x in arten), ", ".join(str(z[x]) for x in arten),
            n["q"][0], n["q"][1], n["spitze"][0], n["spitze"][1], n["zuordnung"][0], n["zuordnung"][1]))
    if nr == "A14":
        e = m["erfuellt"]
        return "R2 erfüllt (signifikant positive Rasterpunkte q 1: %d, q 2: %d, q 4: %d); verfehlt: %s." % (
            m["R2_je_q"]["1"], m["R2_je_q"]["2"], m["R2_je_q"]["4"], ", ".join(k for k in ("R3", "R5", "B2", "N1-a", "N5-b") if not e[k]))
    if nr == "A17":
        return ("ρ 0,90: W gegen G %s, gegen L %s (Differenz %s); Gipfel gegen G bei ρ %s (%s), gegen L bei ρ %s (%s); V_S(L) nicht größer als V_S(G) in %d von 10; "
                "Klassen gleich in %d von 10; Identität bis %s." % (
                    _w(m, "W_rho090_G"), _w(m, "W_rho090_L"), _w(m, "differenz"), zahl(m["gipfel_G"][0], 2), zahl(m["gipfel_G"][1], 1, True),
                    zahl(m["gipfel_L"][0], 2), zahl(m["gipfel_L"][1], 1, True), m["V_S_L_nicht_groesser"], m["klassen_gleich"], ("%.1e" % m["identitaet_max"]).replace(".", ",")))
    return "keine Messung im Bau (Zitat mit Fundstelle und dem Satz „Modelle verschieden“ in der README)" if nr in ("A15", "A16") else ""


def nicht_vorgerechnet_text(q, bezug: str, regel: str) -> str:
    """Hinweis, wenn eine Kombination der Regler nicht in den Raster-Dateien steht (statt etwas anderes zu zeigen)."""
    return ("Diese Kombination (q %s, Zuordnung %s, Bezug %s) ist nicht vorgerechnet. Vorgerechnet sind: Zuordnung Z gegen Bezug G bei jedem q; Zuordnung K nur bei q 2 (Bezug G); "
            "Bezug L nur bei q 2 und unendlich (Zuordnung Z). Bitte eine dieser Kombinationen wählen." % (q_text(q), regel, bezug))


def verdikt_hand(n: int, v_s: float, v_z: float, v_sz: float) -> tuple[str, str]:
    """Verdikt über das Handbeispiel Teil A (zwei Rutschen, Brüche; alle Größen in Pp, V_S, V_Z, V_SZ relativ zu V_G): Reserve (W positiv), Sättigung (W negativ) oder keine Verspätung."""
    w = v_sz - v_s - v_z
    kopf = "Bei %d Paketen: V_S = %s, V_Z = %s, V_SZ = %s Pp, also W = %s Pp." % (n, zahl(v_s, 2), zahl(v_z, 2), zahl(v_sz, 2), zahl(w, 2, True))
    if abs(w) < 1e-9 and abs(v_sz) < 1e-9:
        return "info", kopf + " Es kommt keine Verspätung vor: die Reserve reicht auch für beide Ursachen zugleich."
    if w > 1e-9:
        aufgefangen = " Jede Ursache für sich wird noch ganz aufgefangen, beide zusammen nicht;" if max(abs(v_s), abs(v_z)) < 1e-9 else ""
        return "warning", kopf + " Reserve:" + aufgefangen + " gemeinsam fehlen mehr Pakete als die Summe der Einzelverluste."
    if w < -1e-9:
        return "info", kopf + (" Sättigung: die Rutsche mit den meisten Paketen ist durch die Zuordnung allein schon überlastet, die Spitze fügt dort weniger hinzu, als sie für sich allein "
                               "verursacht; gemeinsam fehlen weniger Pakete als die Summe der Einzelverluste.")
    return "info", kopf + " Die Verluste addieren sich hier exakt."


def urteile_zaehlung(aussagen: dict) -> dict:
    """Zahl der Aussagen je Urteil: bestätigt, verschoben, widerlegt, nicht gemessen."""
    z = {u: sum(1 for e in aussagen.values() if e["urteil"] == u) for u in ("bestätigt", "verschoben", "widerlegt", "nicht gemessen")}
    z["text"] = "%d bestätigt, %d verschoben, %d widerlegt, %d nicht gemessen" % (z["bestätigt"], z["verschoben"], z["widerlegt"], z["nicht gemessen"])
    return z


def a2_zusatz(plateau: tuple[float, float], gipfel_l: tuple[float, float]) -> str:
    """Zusatz zu A2 (q unendlich, Bezug G): Lage des größten Werts nicht von den Nachbarn unterscheidbar; Gipfel bei Bezug L. `plateau` = (kleinstes, größtes) W bei ρ 0,80 bis 0,95;
    `gipfel_l` = (ρ, W) des größten Werts bei Bezug L im Raster bis ρ 1,15."""
    return (" Die Lage dieses größten Werts ist von seinen Nachbarn nicht unterscheidbar (ρ 0,80 bis 0,95: %s bis %s Pp, Unterschiede höchstens etwa 1 SE); nach der vorab festgelegten Regel "
            "(größter Wert des Rasters) gilt A2 für q unendlich trotzdem als widerlegt. Bei Bezug L liegt der größte Wert bei q unendlich im Raster bis ρ 1,15 bei ρ %s (%s Pp)." % (
                zahl(plateau[0], 2, True), zahl(plateau[1], 2, True), zahl(gipfel_l[0], 2), zahl(gipfel_l[1], 2, True)))


def nicht_bestaetigt(aussagen: dict, w_qinf_rand: float, rho_qinf_rand: float, plateau=None, gipfel_l=None) -> list[tuple[str, str]]:
    """Was in den Messreihen des Baus nicht bestätigt wurde: (Kürzel, Satz) aus den Zählungen von A2, A5, A10, A14, A17 (`w_qinf_rand`: W bei q unendlich am Rand ρ `rho_qinf_rand`;
    `plateau` und `gipfel_l` (beide angegeben) hängen den Zusatz `a2_zusatz` an A2 an)."""
    a2, a5, a10, a14, a17 = (aussagen[k]["messung"] for k in ("A2", "A5", "A10", "A14", "A17"))
    qi = a2["q=inf"]
    out = [("A2, nur q unendlich", "Erwartet war bei q unendlich ein Gipfel von W bei ρ 0,70 bis 0,85. Gemessen: Der größte Wert im Raster ρ 0,50 bis 0,95 liegt bei ρ %s (%s Pp, zwei Schritte rechts vom "
                                   "erwarteten Band); W steigt weiter bis %s Pp bei ρ %s. Bei q unendlich gibt es bei Bezug G keinen Gipfel im Innern des Rasters." % (
                zahl(qi["gipfel_rho"], 2), zahl(qi["W_max"], 2, True), zahl(w_qinf_rand, 2, True), zahl(rho_qinf_rand, 2)))]
    if plateau is not None and gipfel_l is not None:
        out[0] = (out[0][0], out[0][1] + a2_zusatz(plateau, gipfel_l))
    r3 = a14["R3_je_q"]
    out.append(("R3, Decke im Raster bis ρ 0,95", "Erwartet war ein signifikant negatives W bei ρ ab 0,85 für mindestens zwei der drei q 1, 2, 4. Gemessen nur bei q 1 (ρ %s); bei q 2 und q 4 liegt der Wechsel "
                                                   "jenseits von ρ 0,95." % " und ".join(zahl(r, 2) for r in r3["1"])))
    out.append(("R5, Fristreserve", "Erwartet war W nicht signifikant bei ρ 0,75, q 2, δ 1500. Gemessen: W = %s Pp (SE %s), signifikant positiv; die Fristreserve verschiebt den Gipfel nach rechts "
                                    "(ρ %s bei δ 400, ρ %s bei δ 1500), sie beseitigt W nicht." % (
                zahl(a5["W_rho075_delta1500"], 2, True), zahl(a5["se_rho075_delta1500"], 2), zahl(a5["gipfel_delta400"][0], 2), zahl(a5["gipfel_delta1500"][0], 2))))
    b2 = a14["B2_klassen_tau600"]
    pos = [s for s, k in b2.items() if k == 1]
    out.append(("B2, paketbezogene Frist τ 600", "Erwartet war in mindestens 4 von 6 Einstellungen kein signifikant positives W. Gemessen: signifikant positiv in %d von 6 (%s), signifikant negativ in %s, "
                                                 "nicht signifikant in %s." % (len(pos), ", ".join(pos), ", ".join(s for s, k in b2.items() if k == -1) or "keiner",
                                                                               ", ".join(s for s, k in b2.items() if k == 0) or "keiner")))
    out.append(("N1-a, Minimum-Struktur", "Erwartet war „Minimum-nah“ in mindestens 70 %% der Strukturzellen und ein λ-Median von mindestens 0,75. Gemessen: %d von %d (%d %%) und %s." % (
        a10["klassen"]["Minimum-nah"], a10["n_struktur"], round(100 * a10["n1a_minimum_nah_anteil"]), zahl(a10["lam_median"], 2))))
    out.append(("N5-b, Bezug und Gipfel", "Erwartet war, dass der Gipfel von W bei beiden Bezügen höchstens 0,05 auseinander liegt. Gemessen (q 2): gegen G bei ρ %s, gegen L bei ρ %s, Abstand %s; "
                                          "die Klassen (positiv, null, negativ) sind in %d von 10 Punkten gleich." % (
                zahl(a17["gipfel_G"][0], 2), zahl(a17["gipfel_L"][0], 2), zahl(a17["gipfel_abstand"], 2), a17["klassen_gleich"])))
    return out
