"""Bestätigung auf frischen Zufalls-Seeds 11400 bis 11499: Fest-Einstellungen S1 bis S6 (B), Spielraum der Frist (N4) und die Zählung der Aussagen A1 bis A17.

    <test-venv>\\python.exe -X utf8 -B tools\\dkg_make_bestaetigung.py [--teil NAME ...] [--check] [--procs 2] [--list]

Teile (Dateien `data\\bestaetigung_<Teil>.json`):
  b_n4      S1 bis S6 (Auslastung, Spitze, δ nach `dkg_constants.FEST`), q 2, k 4, 100 Zufalls-Seeds, Läufe bis zur Leerung, je Seed sechs Läufe (gleichmäßig und Spitze, je mit G, Z, K):
            W bei Sammelfrist D = P + δ (B) und bei paketbezogener Frist (Durchlaufzeit > τ, τ aus C.TAUS; N4), Dosis je Zufalls-Seed (W gegen m_Z/m_G).
  aussagen  die Aussagen A1 bis A17 aus den gespeicherten Dateien (data\\raster_*.json, data\\min_*.json, data\\bestaetigung_b_n4.json) mit den reinen Funktionen aus
            dkg_evaluation (zaehlung, klasse_w, gipfel, spearman, ueberdeckung, verdikt_w); A12 (Brüche) und A13 (Abschaltprüfung) werden dabei live gerechnet.
Reihenfolge: erst dkg_make_raster.py, dkg_make_min.py (alle Teile, auch `zusammen`), dann b_n4, dann aussagen.

Urteile (Regeln aus BAU_HYPOTHESEN.md, Abschnitt 1): bestätigt = Klasse und Zahl im Band; verschoben = Klasse stimmt, Zahl außerhalb des Bandes; widerlegt = Klasse schlägt um.
Wo die Datei ein Band offen lässt, steht die Auslegung im Feld `auslegung` der Aussage."""

import sys
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dkg_vorrechnen as V  # noqa: E402

import dkg_abschaltung as AB  # noqa: E402
import dkg_algorithm as A  # noqa: E402
import dkg_constants as C  # noqa: E402
import dkg_evaluation as EV  # noqa: E402
import dkg_experiment as X  # noqa: E402
import dkg_fluid as FL  # noqa: E402
import dkg_scenario as S  # noqa: E402

BEST, VERSCH, WIDER = "bestätigt", "verschoben", "widerlegt"
I400 = C.DELTAS.index(400)
I1500 = C.DELTAS.index(1500)
RHO_BASIS = C.RHO_RASTER                          # 0,50 bis 0,95
NAMEN = tuple(C.FEST)
QS = (1, 2, 4, C.UNENDLICH)


# ---- B und N4: Läufe -------------------------------------------------------------------------------------------------------------------------


def perzentil(werte, p: float) -> float:
    """p-Quantil mit linearer Interpolation (wie numpy.percentile) auf einer Liste, rein in Python."""
    s = sorted(werte)
    pos = p * (len(s) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def b_aufgabe(arg):
    """(Name S1..S6, Zufalls-Seed): je Zelle (F oder S mit G, Z, K) die Zahl verspäteter Pakete [Sammelfrist, τ-Werte ...]; n; alle Läufe leer; Durchlaufzeit-Kennzahlen (Spitze, G)."""
    name, seed = arg
    rho, phi, wd, delta = C.FEST[name]
    konfig = S.Konfig(rho=rho, q=2, k=C.K_STANDARD, g=C.G_STANDARD, r=C.R_MITTEL, art="geo", s=C.S_STANDARD, regel="G", phi=phi, w=wd, ende=None)
    n = S.paketzahl_von(konfig)
    basis = replace(konfig, n=n, rho=None)
    out = {"n": n, "leer": True}
    gew = S.gewichte(C.S_STANDARD)
    for regel in ("G", "Z", "K"):
        for spitze in (False, True):
            res = A.simuliere(replace(basis, regel=regel, phi=phi if spitze else 0.0), seed)
            out["leer"] = out["leer"] and bool(res["leer"])
            out[("S|" if spitze else "F|") + regel] = [EV.spaet_sammel(res, basis.p + delta)] + [EV.spaet_paket(res, t) for t in C.TAUS]
            if spitze and regel == "G":
                dl = [v - a for a, v in zip(res["arr"], res["loaded"]) if v >= 0]
                out["dl_max"] = max(dl)
                out["dl_q95"] = perzentil(dl, 0.95)
    mg = max(S.last_je_rutsche(S.zuordnung("G", gew), gew))
    mz = max(S.last_je_rutsche(S.zuordnung("Z", gew, seed), gew))
    out["mz_mg"] = mz / mg
    return out


def b_teil(procs: int) -> dict:
    aufgaben = [(name, sd) for name in NAMEN for sd in V.SEEDS]
    erg = V.parallel(b_aufgabe, aufgaben, procs)
    n = len(V.SEEDS)
    out = {"_meta": {"teil": "B und N4", "zufalls_seeds": [V.SEEDS[0], V.SEEDS[-1]], "n_seeds": n, "q": 2, "taus": list(C.TAUS), "k": C.K_STANDARD, "g": C.G_STANDARD,
                     "r": C.R_MITTEL, "s": C.S_STANDARD, "fest": {k: list(v) for k, v in C.FEST.items()}, "kappe_nach_p": C.KAPPE_NACH_P}}
    for i, name in enumerate(NAMEN):
        zs = erg[i * n:(i + 1) * n]
        eintrag = {"n": zs[0]["n"], "nicht_leer": sum(1 for z in zs if not z["leer"]),
                   "dl_max_mittel": EV.mittel_se([z["dl_max"] for z in zs])[0], "dl_q95_mittel": EV.mittel_se([z["dl_q95"] for z in zs])[0],
                   "mz_mg": [z["mz_mg"] for z in zs]}
        for regel in ("Z", "K"):
            je_seed = [X.w_je_frist({"n": z["n"], **{k: z[k] for k in ("F|G", "S|G", "F|" + regel, "S|" + regel)}}, "G", regel) for z in zs]
            eintrag["sammel_" + regel] = V.zelle_statistik([ze[0] for ze in je_seed])
            eintrag["tau_" + regel] = {str(t): V.zelle_statistik([ze[1 + j] for ze in je_seed]) for j, t in enumerate(C.TAUS)}
            if regel == "Z":
                eintrag["W_je_seed_sammel_Z"] = [ze[0]["W"] for ze in je_seed]
        out[name] = eintrag
    return out


# ---- Aussagen --------------------------------------------------------------------------------------------------------------------------------


def lade_alles() -> dict:
    R, N2 = {}, {}
    for teil in ("r_q1", "r_q2", "r_q4", "r_qinf"):
        R.update({k: v for k, v in V.lade("raster_" + teil).items() if not k.startswith("_")})
    for q in ("qinf", "q2", "q1"):
        N2[q] = {k: v for k, v in V.lade("raster_n2_" + q).items() if not k.startswith("_")}
    return {"R": R, "N2": N2, "B": {k: v for k, v in V.lade("bestaetigung_b_n4").items() if not k.startswith("_")}, "M": V.lade("min_zusammen"),
            "Mz": {k: v for name in ("m1", "m2", "m3") for k, v in V.lade("min_" + name).items() if k.startswith("einstellung=")}}


def zr(D, q, rho, kombi="GZ"):
    return D["R"]["q=%s|rho=%.2f|%s" % (V.QNAME[q], rho, kombi)]


def wse(D, q, rho, kombi="GZ", j=I400):
    z = zr(D, q, rho, kombi)
    return z["W"][j], z["se_W"][j]


def w_reihe(D, q, kombi="GZ", j=I400, rhos=RHO_BASIS):
    return [zr(D, q, r, kombi)["W"][j] for r in rhos]


def gipfel_q(D, q, kombi="GZ", j=I400):
    return EV.gipfel(list(RHO_BASIS), w_reihe(D, q, kombi, j))


def aussage(nr, erwartung, urteil, messung, auslegung=""):
    return {"nr": nr, "erwartung": erwartung, "urteil": urteil, "messung": messung, "auslegung": auslegung}


def a1(D):
    rhos = [r for r in RHO_BASIS if r >= 0.60]
    paare = [wse(D, 2, r) for r in rhos]
    z = EV.zaehlung(paare, "ρ-Punkte")
    u = BEST if z["pos"] >= 7 else (VERSCH if z["pos"] >= 5 else WIDER)
    art, text = EV.verdikt_w(*wse(D, 2, 0.80), n=len(V.SEEDS), bezug="G", einstellung="ρ 0,80, q 2, δ 400")
    return aussage("A1", "W signifikant positiv in mindestens 7 von 8 Rasterpunkten ρ 0,60 bis 0,95 (q 2, δ 400)", u,
                   {"zaehlung": z, "W": {"%.2f" % r: p[0] for r, p in zip(rhos, paare)}, "verdikt_beispiel": [art, text]})


BAENDER_A2 = {1: ((0.65, 0.75), (5.0, 12.0)), 2: ((0.75, 0.85), (5.5, 11.5)), 4: ((0.80, 0.90), (6.0, 12.0)), C.UNENDLICH: ((0.70, 0.85), (1.0, 3.5))}


def a2(D):
    je, urteile = {}, []
    for q, ((r_lo, r_hi), (h_lo, h_hi)) in BAENDER_A2.items():
        rho, w = gipfel_q(D, q)
        schritte = 0 if r_lo - 1e-9 <= rho <= r_hi + 1e-9 else int(round(((r_lo - rho) if rho < r_lo else (rho - r_hi)) / 0.05))
        hoehe_ok = h_lo <= w <= h_hi
        u = (BEST if hoehe_ok else VERSCH) if schritte == 0 else (VERSCH if schritte == 1 else WIDER)
        urteile.append(u)
        z = zr(D, q, rho)
        je["q=%s" % V.QNAME[q]] = {"gipfel_rho": rho, "W_max": w, "se": z["se_W"][I400], "W_h1": z["W_h1"][I400], "W_h2": z["W_h2"][I400], "band_rho": [r_lo, r_hi],
                                   "band_W": [h_lo, h_hi], "schritte_ausserhalb": schritte, "hoehe_im_band": hoehe_ok, "urteil": u}
    u = WIDER if WIDER in urteile else (BEST if all(x == BEST for x in urteile) else VERSCH)
    return aussage("A2", "Gipfel von W je q in einem ρ-Band mit W_max im Band (q 1: 0,65 bis 0,75 / +5 bis +12; q 2: 0,75 bis 0,85 / +5,5 bis +11,5; q 4: 0,80 bis 0,90 / +6 bis +12; q ∞: 0,70 bis 0,85 / +1 bis +3,5)",
                   u, je, "Gesamturteil: widerlegt, wenn ein q um zwei Schritte oder mehr abweicht; bestätigt, wenn alle vier bestätigt; sonst verschoben. Gipfel über ρ 0,50 bis 0,95, δ 400, Z gegen G")


def a3(D):
    kl = {V.QNAME[q]: zr(D, q, 0.50)["klasse"][I400] for q in QS}
    n = sum(1 for v in kl.values() if v == 0)
    return aussage("A3", "bei ρ 0,50 ist W für q 1, 2, 4, ∞ nicht signifikant (4 von 4)", BEST if n == 4 else (VERSCH if n == 3 else WIDER),
                   {"klasse": kl, "nicht_signifikant": n, "W": {V.QNAME[q]: wse(D, q, 0.50)[0] for q in QS}})


def a4(D):
    q1 = [zr(D, 1, r)["klasse"][I400] for r in (0.90, 0.95)]
    n1 = sum(1 for k in q1 if k == -1)
    varianten = {}
    for v in FL_VARIANTEN:
        varianten[v] = {"%.2f" % r: D["N2"]["q2"]["%s|rho=%.2f" % (v, r)]["klasse"] for r in (1.05, 1.15)}
    n2 = sum(1 for v in varianten.values() if -1 in v.values())
    neg_inf = sum(1 for z in D["N2"]["qinf"].values() if z["klasse"] == -1)
    u1 = BEST if n1 == 2 else (VERSCH if n1 == 1 else WIDER)
    u2 = BEST if n2 >= 4 else (VERSCH if n2 == 3 else WIDER)
    u3 = BEST if neg_inf <= 2 else (VERSCH if neg_inf <= 5 else WIDER)
    us = (u1, u2, u3)
    u = WIDER if WIDER in us else (BEST if all(x == BEST for x in us) else VERSCH)
    zusatz = {"R_q2_rho105": zr(D, 2, 1.05)["klasse"][I400], "R_q2_rho115": zr(D, 2, 1.15)["klasse"][I400],
              "R_qinf_signifikant_negativ_in_rho_1_05_oder_1_15": sum(1 for r in (1.05, 1.15) if zr(D, C.UNENDLICH, r)["klasse"][I400] == -1)}
    return aussage("A4", "q 1: W signifikant negativ bei ρ 0,90 und 0,95; q 2: bei ρ 1,05 oder 1,15 signifikant negativ in mindestens 4 von 5 Varianten; q ∞: höchstens 2 von 35 signifikant negativ", u,
                   {"q1_klassen_0_90_0_95": q1, "q1_negativ": n1, "q2_varianten_klassen": varianten, "q2_varianten_mit_negativ": n2, "qinf_signifikant_negativ_von_35": neg_inf,
                    "teilurteile": {"q1": u1, "q2": u2, "qinf": u3}, "zusatz_nicht_vorab": zusatz},
                   "q 1: 0 von 2 Punkten gilt als widerlegt; q 2: 3 von 5 knapp, höchstens 2 widerlegt; q ∞: 3 bis 5 knapp, über 5 widerlegt")


FL_VARIANTEN = ("V1", "V2", "V3", "V4", "V5")


def a5(D):
    g400 = gipfel_q(D, 2, "GZ", I400)
    g1500 = gipfel_q(D, 2, "GZ", I1500)
    i075 = RHO_BASIS.index(0.75)
    w400, w1500 = w_reihe(D, 2, "GZ", I400)[i075], w_reihe(D, 2, "GZ", I1500)[i075]
    verschiebung = g1500[0] - g400[0] >= 0.05 - 1e-9
    kleiner = w1500 < w400
    u = BEST if (verschiebung and kleiner) else (VERSCH if verschiebung else WIDER)
    return aussage("A5", "Gipfel-ρ bei δ 1 500 mindestens 0,05 über dem bei δ 400; W bei ρ 0,75 und δ 1 500 kleiner als bei δ 400", u,
                   {"gipfel_delta400": list(g400), "gipfel_delta1500": list(g1500), "W_rho075_delta400": w400, "W_rho075_delta1500": w1500,
                    "se_rho075_delta1500": zr(D, 2, 0.75)["se_W"][I1500]},
                   "Gipfel bleibt oder wandert nach links: widerlegt; nur die Verschiebung: verschoben")


def a6(D):
    w2 = gipfel_q(D, 2)[1]
    wi = gipfel_q(D, C.UNENDLICH)[1]
    verh = w2 / wi if wi > 0 else None
    u = WIDER if verh is None else (BEST if 3 <= verh <= 7 else (VERSCH if 2 <= verh < 3 or 7 < verh <= 10 else WIDER))
    return aussage("A6", "W_max(q 2) ÷ W_max(q ∞) zwischen 3 und 7", u, {"W_max_q2": w2, "W_max_qinf": wi, "verhaeltnis": verh})


def a7(D):
    paare = [(D["B"][n]["sammel_Z"]["W"], D["B"][n]["sammel_Z"]["se_W"]) for n in NAMEN]
    z = EV.zaehlung(paare, "Einstellungen")
    u = WIDER if z["neg"] > 0 else (BEST if z["pos"] >= 4 else (VERSCH if z["pos"] == 3 else WIDER))
    return aussage("A7", "Sammelfrist, S1 bis S6, q 2, Z: mindestens 4 von 6 signifikant positiv, keine negativ", u,
                   {"zaehlung": z, "W": {n: D["B"][n]["sammel_Z"]["W"] for n in NAMEN}, "se": {n: D["B"][n]["sammel_Z"]["se_W"] for n in NAMEN},
                    "klasse": {n: D["B"][n]["sammel_Z"]["klasse"] for n in NAMEN}}, "Schwelle 4 von 6: ein Kippen auf 3 gilt als verschoben, eine negative Zelle oder höchstens 2 als widerlegt")


def a8(D):
    rs = {n: EV.spearman(D["B"][n]["W_je_seed_sammel_Z"], D["B"][n]["mz_mg"]) for n in ("S2", "S3", "S6")}
    n40 = sum(1 for v in rs.values() if v >= 0.40)
    u = BEST if n40 == 3 else (VERSCH if n40 == 2 else WIDER)
    return aussage("A8", "Spearman von W je Zufalls-Seed mit m_Z/m_G in S2, S3, S6 jeweils mindestens 0,40", u,
                   {"spearman": rs, "mz_mg_min_max": {n: [min(D["B"][n]["mz_mg"]), max(D["B"][n]["mz_mg"])] for n in rs}})


def a9(D):
    je = {}
    n_null, n_wechsel, n_uebergang = 0, 0, 0
    for n in NAMEN:
        t = D["B"][n]["tau_Z"]
        w192 = t["19200"]["W"]
        pos = [tau for tau in C.TAUS if t[str(tau)]["klasse"] == 1]
        neg = [tau for tau in C.TAUS if t[str(tau)]["klasse"] == -1]
        tmax = max(C.TAUS, key=lambda tau: (t[str(tau)]["W"], -tau))
        vs = t[str(tmax)]["V_S"]
        je[n] = {"W_tau19200": w192, "signifikant_positiv_bei": pos, "signifikant_negativ_bei": neg, "tau_groesstes_W": tmax, "W_groesstes": t[str(tmax)]["W"], "V_S_dort": vs}
        n_null += abs(w192) < 0.05
        n_wechsel += bool(pos and neg)
        n_uebergang += 5.0 <= vs <= 60.0
    teil = {"i_null": n_null == 6, "ii_wechsel": n_wechsel >= 2, "iii_uebergang": n_uebergang >= 5}
    if n_null < 6:
        u = WIDER
    elif all(teil.values()):
        u = BEST
    else:
        knapp = (n_wechsel == 1 or n_wechsel >= 2) and (n_uebergang == 4 or n_uebergang >= 5)
        u = VERSCH if knapp else WIDER
    return aussage("A9", "τ = 19 200: |W| < 0,05 in 6 von 6; Vorzeichenwechsel im τ-Raster in mindestens 2 von 6; größtes W bei V_S zwischen 5 und 60 % in mindestens 5 von 6", u,
                   {"je_einstellung": je, "n_tau19200_null": n_null, "n_vorzeichenwechsel": n_wechsel, "n_uebergang": n_uebergang, "teile": teil},
                   "knapp verfehlt heißt: Vorzeichenwechsel in 1 von 6, Übergang in 4 von 6; τ 19 200 mit |W| ≥ 0,05 ist widerlegt")


def a10(D):
    m = D["M"]
    n = m["w_x"]["n_struktur"]
    neg_anteil = m["w_x"]["negativ"] / n
    sig_neg = m["w_x"]["sig_negativ"] / n
    sig_pos = m["w_x"]["sig_positiv"] / n
    med = m["zaehlung"]["lam_median"]
    mini = m["zaehlung"]["klassen"]["Minimum-nah"] / n
    n1a = mini >= 0.7 and med >= 0.75
    teile = {"negativ_mind_90": neg_anteil >= 0.9, "sig_negativ_mind_70": sig_neg >= 0.7, "sig_positiv_hoechstens_10": sig_pos <= 0.1, "lam_median_im_band": 0.40 <= med <= 0.75, "n1a_verfehlt": not n1a}
    if n1a or sig_pos > 0.1:
        u = WIDER
    elif all(teile.values()):
        u = BEST
    else:
        u = VERSCH
    return aussage("A10", "Überlast, 51 Einstellungen: W_X in mindestens 90 % der Strukturzellen negativ, signifikant negativ in mindestens 70 %, signifikant positiv in höchstens 10 %, λ-Median 0,40 bis 0,75, N1-a verfehlt",
                   u, {"n_struktur": n, "von_einstellungen": m["zaehlung"]["m"], "negativ": m["w_x"]["negativ"], "sig_negativ": m["w_x"]["sig_negativ"], "sig_positiv": m["w_x"]["sig_positiv"],
                       "lam_median": med, "klassen": m["zaehlung"]["klassen"], "text": m["zaehlung"]["text"], "n1a_minimum_nah_anteil": mini, "teile": teile,
                       "kontrolle_add": m["kontrolle_add"], "kontrolle_min": m["kontrolle_min"], "m2": m["m2"], "boden": m["boden"]},
                   "jede andere verfehlte Schwelle (nicht N1-a erfüllt, nicht signifikant positiv über 10 %) gilt als verschoben")


def a11(D):
    zellen = [(v, "%.2f" % r) for v in FL_VARIANTEN for r in FL_RHOS]
    qi = D["N2"]["qinf"]
    ks = {z: qi["%s|rho=%s" % z]["klasse"] for z in zellen}
    wsim = [qi["%s|rho=%s" % z]["W"] for z in zellen]
    wfl = [qi["%s|rho=%s" % z]["W_fluid"] for z in zellen]
    kf = {z: (1 if f >= 1.0 else (-1 if f <= -1.0 else 0)) for z, f in zip(zellen, wfl)}
    haeufig = max(sum(1 for z in zellen if ks[z] == k) for k in (1, 0, -1)) / len(zellen)
    treffer = sum(1 for z in zellen if ks[z] == kf[z]) / len(zellen)
    teil = {}
    teil["a_klasse"] = None if haeufig > 0.70 else (treffer >= 0.8 and treffer - haeufig >= 0.15)
    mae = sum(abs(a - b) for a, b in zip(wsim, wfl)) / len(zellen)
    mw = sum(wsim) / len(zellen)
    mae_k = sum(abs(a - mw) for a in wsim) / len(zellen)
    teil["b_pegel"] = mae <= 0.5 and mae <= 0.5 * mae_k
    gip = {}
    for v in FL_VARIANTEN:
        gs = max(FL_RHOS, key=lambda r: qi["%s|rho=%.2f" % (v, r)]["W"])
        gf = max(FL_RHOS, key=lambda r: qi["%s|rho=%.2f" % (v, r)]["W_fluid"])
        gip[v] = [gs, gf]
    treff_g = sum(1 for gs, gf in gip.values() if abs(gs - gf) <= 0.10 + 1e-9)
    teil["c_gipfel"] = treff_g >= 4
    rs = EV.spearman(wfl, wsim)
    teil["d_rang"] = rs >= 0.80
    q2 = D["N2"]["q2"]
    pos2 = [z for z in zellen if q2["%s|rho=%s" % z]["klasse"] == 1]
    kl = sum(1 for z in pos2 if q2["%s|rho=%s" % z]["W_fluid"] < q2["%s|rho=%s" % z]["W"])
    teil["e_q2"] = bool(pos2) and kl / len(pos2) >= 0.8
    verh = sorted(q2["%s|rho=%s" % z]["W"] / q2["%s|rho=%s" % z]["W_fluid"] for z in pos2 if q2["%s|rho=%s" % z]["W_fluid"] > 0.05)
    median_verh = (verh[len(verh) // 2] if len(verh) % 2 else (verh[len(verh) // 2 - 1] + verh[len(verh) // 2]) / 2) if verh else None
    verfehlt = sum(1 for x in teil.values() if x is not True)
    u = BEST if verfehlt == 0 else (VERSCH if verfehlt == 1 else WIDER)
    return aussage("A11", "Fluid ohne Ring gegen Simulation bei q ∞ (35 Einstellungen, 20 Zufalls-Seeds): Klassentreffer ≥ 80 % und ≥ 15 Prozentpunkte über der häufigsten Klasse; mittlerer Abstand ≤ 0,5 Pp und ≤ die Hälfte der konstanten Vorhersage; Gipfel in ≥ 4 von 5; Spearman ≥ 0,80; bei q 2 W_fluid < W_sim in ≥ 80 % der signifikant positiven",
                   u, {"klassentreffer": treffer, "haeufigste_klasse": haeufig, "klassen_sim": {str(k): sum(1 for z in zellen if ks[z] == k) for k in (1, 0, -1)},
                       "klassen_fluid": {str(k): sum(1 for z in zellen if kf[z] == k) for k in (1, 0, -1)}, "mae": mae, "mae_konstant": mae_k, "gipfel": gip, "gipfel_treffer": treff_g,
                       "spearman": rs, "q2_signifikant_positiv": len(pos2), "q2_fluid_kleiner": kl, "q2_median_sim_durch_fluid": median_verh, "teile": {k: v for k, v in teil.items()}},
                   "nicht bewertbar (häufigste Klasse über 70 %) zählt als verfehlt; ein verfehlter Teil: verschoben, zwei oder mehr: widerlegt")


FL_RHOS = (0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15)


def a12(D):
    # Teil A: zwei Rutschen, P = 100, Rate 1/4, Frist 120, Spitze: halbe Pakete in [40, 60); Anteile G (1/2, 1/2), Z (3/4, 1/4)
    gl = (Fraction(1, 2), Fraction(1, 2))
    zu = (Fraction(3, 4), Fraction(1, 4))
    w40 = FL.w_bruch(40, gl, zu, 100, 40, 60, Fraction(1, 2), Fraction(1, 4), 120)[0]
    w60 = FL.w_bruch(60, gl, zu, 100, 40, 60, Fraction(1, 2), Fraction(1, 4), 120)[0]
    # Teil C: Überdeckungsanteil aus Durchsatz 100, 92, 95
    lam = {}
    for name, x_ez in (("additiv", 87), ("minimum", 92), ("gedacht", 89)):
        l_e, l_z, l_ez = Fraction(100 - 92), Fraction(100 - 95), Fraction(100 - x_ez)
        lam[name] = EV.ueberdeckung(l_ez - l_e - l_z, l_e, l_z)["lam"]
    # Bezug: F|G 2, S|G 10, F|Z 6, S|Z 20, F|L 1, S|L 5 (Pp)
    w_g = (20 - 2) - (10 - 2) - (6 - 2)
    w_l = (20 - 1) - (5 - 1) - (6 - 1)
    ok = (w40 * 100 == 10 and w60 * 100 == Fraction(-35, 3) and lam["additiv"] == 0 and lam["minimum"] == 1 and lam["gedacht"] == Fraction(2, 5) and (w_g, w_l) == (6, 10))
    return aussage("A12", "Handbeispiel exakt: W = +10 Pp (N 40), −35/3 Pp (N 60); λ = 0, 1, 2/5; Bezug 6 und 10", BEST if ok else WIDER,
                   {"W_N40_Pp": str(w40 * 100), "W_N60_Pp": str(w60 * 100), "lambda": {k: str(v) for k, v in lam.items()}, "W_gegen_G": w_g, "W_gegen_L": w_l})


def a13(D):
    r = AB.abschaltpruefung()
    abw = sum(r["abweichungen"].values())
    neg = r["negativ"]
    quoten = {k: v[0] / v[1] for k, v in neg.items()}
    ok = abw == 0 and all(q >= 0.5 for q in quoten.values())
    return aussage("A13", "0 Abweichungen in allen fünf Prüfarten über 40 Schalterstellungen (V: 8 Zellen); Negativkontrollen schlagen in mindestens 50 % aus", BEST if ok else WIDER,
                   {"konfigurationen": r["konfigurationen"], "zellen": r["zellen"], "abweichungen": r["abweichungen"], "negativ": neg, "negativ_quoten": quoten, "details": r["details"],
                    "gesamt_konfigurationen": r["gesamt_konfigurationen"]})


def n5_groessen(D):
    """Größen des Bezug-Vergleichs bei q 2 (N5): Klassen gleich, Gipfel, V_S, Identität."""
    gleich = sum(1 for r in RHO_BASIS if zr(D, 2, r, "GZ")["klasse"][I400] == zr(D, 2, r, "LZ")["klasse"][I400])
    gg = gipfel_q(D, 2, "GZ")
    gl = gipfel_q(D, 2, "LZ")
    vs_ok = sum(1 for r in RHO_BASIS if zr(D, 2, r, "LZ")["V_S"][I400] <= zr(D, 2, r, "GZ")["V_S"][I400])
    ident = max(zr(D, q, r, "LZ")["identitaet_max"] for q in (2, C.UNENDLICH) for r in RHO_BASIS)
    return {"klassen_gleich": gleich, "gipfel_G": list(gg), "gipfel_L": list(gl), "gipfel_abstand": gl[0] - gg[0], "n5b_erfuellt": gleich >= 8 and abs(gl[0] - gg[0]) <= 0.05 + 1e-9,
            "V_S_L_nicht_groesser": vs_ok, "identitaet_max": ident}


def a17(D):
    g = n5_groessen(D)
    w_l, _ = wse(D, 2, 0.90, "LZ")
    w_g, _ = wse(D, 2, 0.90, "GZ")
    diff = w_l - w_g
    ident_ok = g["identitaet_max"] <= 1e-9
    if not ident_ok:
        u = WIDER
    elif diff >= 4 and g["V_S_L_nicht_groesser"] >= 8 and g["gipfel_abstand"] >= -1e-9:
        abstand = g["gipfel_abstand"]
        u = BEST if (abstand >= 0.10 - 1e-9 and not g["n5b_erfuellt"]) else VERSCH
    else:
        u = WIDER
    return aussage("A17", "Bezug G gegen L (q 2, Z): W bei ρ 0,90 gegen L um mindestens 4 Pp größer; Gipfel gegen L bei ρ ≥ dem gegen G (Erwartung Abstand 0,10, N5-b verfehlt); V_S(L) ≤ V_S(G) in ≥ 8 von 10; Identität bis 1e-9", u,
                   {"W_rho090_G": w_g, "W_rho090_L": w_l, "differenz": diff, **g, "n5_q_inf": {"gipfel_G": list(gipfel_q(D, C.UNENDLICH, "GZ")), "gipfel_L": list(gipfel_q(D, C.UNENDLICH, "LZ"))}},
                   "Gipfelabstand nur 0,05 oder N5-b erfüllt: verschoben; Gipfel links vom Bezug G, Differenz unter 4 Pp oder V_S(L) größer als V_S(G) in mehr als 2 Punkten: widerlegt; Identität verletzt: Fehler im Kern")


def a14(D):
    r2 = {q: sum(1 for r in RHO_BASIS if zr(D, q, r)["klasse"][I400] == 1) for q in (1, 2, 4)}
    r2_ok = all(v >= 2 for v in r2.values())
    r3 = {q: [r for r in RHO_BASIS if r >= 0.85 and zr(D, q, r)["klasse"][I400] == -1] for q in (1, 2, 4)}
    r3_ok = sum(1 for v in r3.values() if v) >= 2
    sigpos = any(zr(D, 2, 0.75)["klasse"][C.DELTAS.index(d)] == 1 for d in C.DELTAS if d <= 400)
    kl1500 = zr(D, 2, 0.75)["klasse"][I1500]
    r5_ok = sigpos and kl1500 == 0
    b2 = {n: D["B"][n]["tau_Z"]["600"]["klasse"] for n in NAMEN}
    b2_ok = sum(1 for k in b2.values() if k != 1) >= 4
    m = D["M"]
    n1a_ok = m["zaehlung"]["klassen"]["Minimum-nah"] / m["w_x"]["n_struktur"] >= 0.7 and m["zaehlung"]["lam_median"] >= 0.75
    n5b_ok = n5_groessen(D)["n5b_erfuellt"]
    erfuellt = {"R2": r2_ok, "R3": r3_ok, "R5": r5_ok, "B2": b2_ok, "N1-a": n1a_ok, "N5-b": n5b_ok}
    erwartet = {"R2": True, "R3": False, "R5": False, "B2": False, "N1-a": False, "N5-b": False}
    u = WIDER if not r2_ok else (BEST if erfuellt == erwartet else VERSCH)
    abw = [k for k in erfuellt if erfuellt[k] != erwartet[k]]
    return aussage("A14", "Strukturlesart bleibt „teils“: R2 erfüllt; R3, R5, B2, N1-a, N5-b verfehlt", u,
                   {"erfuellt": erfuellt, "abweichend_von_der_erwartung": abw, "R2_je_q": r2, "R3_je_q": {V.QNAME[q]: v for q, v in r3.items()}, "R5_klasse_delta1500": kl1500, "B2_klassen_tau600": b2},
                   "R3 wird im Raster ρ ≤ 0,95 gewertet (wie in der Vormessung); eine erfüllte Erwartung „verfehlt“ ergibt verschoben (Urteil bleibt „teils“), R2 verfehlt ergibt widerlegt")


def aussagen_teil(procs: int = 1) -> dict:
    D = lade_alles()
    out = {"_meta": {"teil": "Aussagen A1 bis A17", "zufalls_seeds": [V.SEEDS[0], V.SEEDS[-1]], "hypothesen_datei": "BAU_HYPOTHESEN.md", "urteile": [BEST, VERSCH, WIDER]}}
    for f in (a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, a12, a13, a14, a17):
        a = f(D)
        out[a["nr"]] = a
    out["A15"] = aussage("A15", "Zitate Lager V1 und Terminal: keine Messung im Bau; Fundstelle und „Modelle verschieden“ stehen in den Texten", "nicht gemessen", {}, "Test auf Fundstelle in S3")
    out["A16"] = aussage("A16", "Zitat Fedtke/Boysen 2017: keine Messung im Bau; Stufe K, Behauptung des Quellenberichts", "nicht gemessen", {}, "Test auf Fundstelle in S3")
    return out


def teile() -> dict:
    return {"b_n4": b_teil, "aussagen": aussagen_teil}


if __name__ == "__main__":
    sys.exit(V.cli("Bestätigung B, N4 und Aussagen A1 bis A17 (Dateien data/bestaetigung_<Teil>.json)", teile(), "bestaetigung_"))
