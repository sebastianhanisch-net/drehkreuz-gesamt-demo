"""Addieren sich Spitze und Zuordnung am Ringsorter? - interaktive Demo (Fall-Demo mit vier Reitern)
Sebastian Hanisch - Operations Research und Machine Learning

Ausgedachtes Hub-Modell (keine Branchendaten). Die Messreihen sind vorgerechnet (`data\\*.json`, Zufalls-Seeds 11400 bis 11499, Werkzeuge in `tools\\`); die App liest sie und rechnet im Lauf
nur das Handbeispiel Teil A (Brüche, Millisekunden) und die einzelnen Läufe der Draufsicht (ein Zufalls-Seed, `dkg_szene.py`). Verdikte kommen aus den reinen Funktionen in `dkg_evaluation.py`.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

from fractions import Fraction

import streamlit as st

import dkg_constants as C
import dkg_daten as DA
import dkg_evaluation as EV
import dkg_fluid as FL
import dkg_layout as LAY
import dkg_presets as P
import dkg_szene as SZ
import dkg_visualization as VIS

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Addieren sich Spitze und Zuordnung am Ringsorter? – Sebastian Hanisch", layout="wide")

P.load_permalink_settings()
P.init_session_state_defaults()

REGEL_NAME = {"Z": "Z: zufällige Zuordnung", "K": "K: klumpend (die schweren Ziele auf einer Rutsche)"}
BEZUG_NAME = {"G": "G: LPT mit Zählgrenze 3", "L": "L: LPT ohne Zählgrenze"}
S_NAMEN = {s: "%s: ρ %s, φ %s, w %s, δ %d" % (s, EV.zahl(v[0], 2), EV.zahl(v[1], 1), EV.zahl(v[2], 1), v[3]) for s, v in C.FEST.items()}


def variante_name(v: str) -> str:
    m = DA.n2_meta(v)
    return "%s: φ %s, w %s, δ %d, s %s" % (v, EV.zahl(m["phi"], 1), EV.zahl(m["w"], 1), m["delta"], EV.zahl(m["s"], 1))


def zeige(art_text) -> None:
    """Verdikt aus den reinen Funktionen: (Art, Text) → st.warning / st.info."""
    art, text = art_text
    getattr(st, art)(text)


def pp(x: float, stellen: int = 2, vorzeichen: bool = False) -> str:
    return EV.zahl(x, stellen, vorzeichen)


def bruch_text(x: Fraction) -> str:
    return str(x.numerator) if x.denominator == 1 else EV.zahl(float(x), 2)


# ---- Seitenleiste -------------------------------------------------------------------------------------------------------------------------------

with st.sidebar:
    P.sidebar_presets()
    st.header("⚙️ Reiter 1 und 2: Spitze und Zuordnung")
    st.caption("Die Messreihen sind vorgerechnet (100 Zufalls-Seeds); die Regler wählen eine Zelle, es gibt keinen Zufalls-Seed-Regler.")
    st.select_slider("Auslastung ρ", options=C.RHO_RASTER_BREIT, key="rho", format_func=lambda r: EV.zahl(r, 2),
                     help="Mittlere Auslastung der heißesten Rutsche bei Zuordnung G (Zählgrenze 3). Sie legt die Paketzahl fest.")
    st.select_slider("Rutschenplatz q", options=P.Q_AUSWAHL, key="q", format_func=EV.q_text,
                     help="Plätze je Rutsche, das Paket in Räumung eingeschlossen. Ist die Rutsche voll, fährt das Paket eine Runde weiter (Verpasser). „Unendlich“ schaltet die Rutschenbegrenzung aus.")
    st.radio("Schlechte Zuordnung", P.REGELN, key="regel", format_func=REGEL_NAME.get,
             help="K ist nur bei q 2 und Bezug G vorgerechnet; sonst steht im Reiter „nicht vorgerechnet“.")
    st.radio("Bezug der Zuordnung", P.BEZUEGE, key="bezug", format_func=BEZUG_NAME.get,
             help="Gegen welche Zuordnung die Einzelverluste gemessen werden. Bezug L ist nur bei q 2 und unendlich (Zuordnung Z) vorgerechnet.")
    st.select_slider("Sammelfrist δ (Ticks)", options=C.DELTAS, key="delta",
                     help="Frist D = P + δ mit dem Anlieferfenster P = %d Ticks." % C.P_FENSTER)
    st.header("⚙️ Reiter 3: Spielraum")
    st.selectbox("Feste Einstellung", list(C.FEST), key="einst", format_func=S_NAMEN.get,
                 help="Die sechs festen Einstellungen S1 bis S6 (q 2, Zuordnung nach dem Regler oben). Spitzenform φ: Anteil der Pakete im Fenster, w: Breite des Fensters.")
    st.header("⚙️ Reiter 4: Warum?")
    st.selectbox("Variante der Fluid-Gegenprobe", P.VARIANTEN, key="variante", format_func=variante_name,
                 help="Fünf Einstellungen der Spitzenform, der Frist und der Schiefe s der Zielgewichte.")
    st.slider("Pakete N im Handbeispiel (zwei Rutschen)", P.HAND_N[0], P.HAND_N[1], step=P.HAND_N[2], key="hand_n")

rho, q, regel, bezug, delta = (st.session_state[k] for k in ("rho", "q", "regel", "bezug", "delta"))
einst, variante, hand_n = st.session_state["einst"], st.session_state["variante"], st.session_state["hand_n"]
P.sync_query_params({k: st.session_state[k] for k in P.SETTING_SPECS})

AG = DA.aussagen()

# ---- Kopf und Einleitung --------------------------------------------------------------------------------------------------------------------------

st.html(LAY.kopf_css(LAY.dunkles_design()))
with st.container(key="kopf"):
    st.title("Addieren sich Spitze und Zuordnung am Ringsorter?")
st.markdown(
    "**Ausgedachtes Modell, keine Branchendaten, Parameter selbst gesetzt, nicht an eine reale Anlage angebunden.** Ein Ringsorter verteilt Pakete auf %d Rutschen. Eine **Spitze** (Anlieferwelle) und eine **schlechte Zuordnung** der "
    "Ziele zu den Rutschen verspäten jede für sich einen Teil der Pakete. Die Frage: Ist der Verspätungsanteil bei beiden zugleich die **Summe** der Einzelverluste, und wovon hängt die "
    "Abweichung **W** ab? Jede W-Zahl nennt ihren **Bezug** (G oder L) und die Zahl der Zufalls-Seeds. Unten: die Annahmen, die Kernfragen mit Antwort, vier Reiter, der Block "
    "„Bestätigung auf frischen Zufalls-Seeds“, was nicht bestätigt wurde, und der Expander „📐 Mathematische Formulierung“." % C.N_RUTSCHEN)

with st.expander("So ist das Modell gebaut (Annahmen)", expanded=True):
    st.markdown(
        "* **Ring:** %d Plätze, %d Rutschen mit je einem Räumer (Kapazität q einschließlich des Pakets in Räumung), Räumzeit geometrisch verteilt mit Mittel %d Ticks. %d Eingabestellen "
        "mit Mindestabstand %d Ticks speisen den Ring aus einer gemeinsamen Warteschlange. Ist die Rutsche voll, fährt das Paket eine Runde weiter (Verpasser).\n"
        "* **Ziele:** %d Ziele mit Zipf-Gewichten 1/(d+1)^s (Schiefe s = %s), je Rutsche drei Ziele. **Zuordnung** Ziel → Rutsche: **G** (LPT, höchstens 3 Ziele je Rutsche), **L** (LPT ohne Zählgrenze), "
        "**Z** (zufällige Permutation), **K** (klumpend: die schweren Ziele auf einer Rutsche).\n"
        "* **Spitze:** der Anteil φ der Pakete trifft gleichverteilt in einem Fenster der Breite w ein, die übrigen gleichmäßig über das Anlieferfenster von P = %d Ticks "
        "(Standard φ %s, w %s).\n"
        "* **Frist:** Sammelfrist D = P + δ oder paketbezogen (Spielraum τ zwischen Ankunft und Verladung). Verspätet ist ein Paket, das nach der Frist verladen wird.\n"
        "* **Bezug:** W = V_SZ − V_S − V_Z. V_S, V_Z und V_SZ werden gegen die gleichmäßige Ankunft mit dem **Bezug** G oder L gemessen; die Höhe von W hängt am Bezug (Reiter 2).\n"
        "* **Nicht im Modell:** Überlaufrutsche, Rundenobergrenze, gemischte Räumzeiten je Rutsche, gestaffelte Fristen je Tor, Daten einer realen Anlage. Aussagen gelten für dieses Modell, "
        "nicht für einen Hub."
        % (C.L_RING, C.N_RUTSCHEN, C.R_MITTEL, C.K_STANDARD, C.G_STANDARD, C.N_ZIELE, EV.zahl(C.S_STANDARD, 1), C.P_FENSTER,
           EV.zahl(C.SPITZE_STANDARD[0], 1), EV.zahl(C.SPITZE_STANDARD[1], 1)))

# ---- Kernfragen (Referenzfall ρ 0,80, q 2, Z gegen G, δ 400: unabhängig von den Reglern) -----------------------------------------------------

REF = DA.r_punkt(2, 0.80, "G", "Z", C.DELTA_STANDARD)
st.subheader("Kernfragen")
st.markdown("**1. Addieren sich Spitze und Zuordnung?** Antwort für den Referenzfall (die Reiter zeigen jeden anderen Fall):")
zeige(EV.verdikt_w(REF["W"], REF["se_W"], REF["n_seeds"], "G", EV.einstellung_text(0.80, 2, "Z", C.DELTA_STANDARD), (REF["V_S"], REF["V_Z"])))
st.caption(EV.satz_haelften(REF["W_h1"], REF["W_h2"], REF["n_seeds"]))
st.markdown("**2. Wovon hängt die Abweichung ab?** Vom Rutschenplatz, von der Auslastung und vom Bezug (Zuordnung Z, Sammelfrist δ %d):" % C.DELTA_STANDARD)
_v2 = DA.verlauf(2, "G", "Z", C.DELTA_STANDARD)
_vi = DA.verlauf(C.UNENDLICH, "G", "Z", C.DELTA_STANDARD)
_xg, _wg = EV.gipfel(C.RHO_RASTER_BREIT, [p["W"] for p in _v2])
_pi_rand = _vi[-1]
_p105 = _v2[C.RHO_RASTER_BREIT.index(1.05)]
_pl = DA.r_punkt(2, 0.90, "L", "Z", C.DELTA_STANDARD)
_pg = DA.r_punkt(2, 0.90, "G", "Z", C.DELTA_STANDARD)
c1, c2, c3, c4 = st.columns(4)
c1.metric("q 2: größtes W", "%s Pp" % pp(_wg, 1, True), help="Gipfel bei ρ %s (Bezug G, Z, δ %d, %d Zufalls-Seeds)." % (pp(_xg), C.DELTA_STANDARD, REF["n_seeds"]))
c2.metric("q unendlich: W bei ρ %s" % pp(_pi_rand["rho"]), "%s Pp" % pp(_pi_rand["W"], 1, True), help="Ohne Rutschenbegrenzung steigt W bis zum Rand des Rasters, ohne Gipfel im Innern.")
c3.metric("q 2: W bei ρ 1,05", "%s Pp" % pp(_p105["W"], 1, True), help="Bei hoher Auslastung und endlichem q ist W signifikant negativ (Bezug G).")
c4.metric("Bezug L statt G, ρ 0,90", "%s statt %s Pp" % (pp(_pl["W"], 1, True), pp(_pg["W"], 1, True)), help="q 2, Zuordnung Z, δ %d: der Bezug ändert Höhe und Lage von W." % C.DELTA_STANDARD)
st.markdown("**3. Wie sicher ist das?** Die Messreihen wurden auf frischen Zufalls-Seeds neu gerechnet und gegen vorab festgeschriebene Erwartungen gezählt:")
_uz = EV.urteile_zaehlung(AG)
st.info("Von %d Aussagen: %s. Drei der bestätigten (A10, A14, A17) zählen nur deshalb als bestätigt, weil eine vorab erwartete Verfehlung eingetreten ist (N1-a; R3, R5, B2, N1-a, N5-b; N5-b). **Nicht bestätigt** ist vor allem, dass q unendlich einen Gipfel im Innern hat (Aussage A2, widerlegt); dazu sind fünf Teilerwartungen verfehlt (R3, R5, B2, N1-a, N5-b). Näheres im Block „Bestätigung auf frischen Zufalls-Seeds“ und unter „Nicht bestätigt und Grenzen“."
        % (len(AG), _uz["text"]))

# ---- Draufsicht -----------------------------------------------------------------------------------------------------------------------------------


@st.cache_data(show_spinner=False)
def _szenen(rho, q, zellen, phi, w, zufalls_seed, frist, wahl):
    """Läufe und Szenen der Draufsicht (je Ring ein Bruchteil einer Sekunde): die Szene bildet nur das Protokoll der Läufe ab, sie rechnet nichts Neues."""
    return SZ.szenen_live(rho, q, list(zellen), phi, w, zufalls_seed, frist, wahl, P.AUSSCHNITT_DAUER, P.AUSSCHNITT_VORLAUF)


def ring_titel(buchstabe: str, art: str, mit_spitze: bool) -> str:
    return "%s, Zuordnung %s (%s)" % ("Spitze" if mit_spitze else "gleichmäßige Ankunft", buchstabe, "gut, Bezug" if art == "bezug" else "schlecht")


st.markdown("## 🗺️ Draufsicht")
profile = P.spitzenprofile()
st.caption(
    "Zwei Ringe nebeneinander mit gemeinsamem Abspielregler. Beide bekommen dieselben Ziele, dieselben Räumzeitfolgen und dieselbe Paketzahl (gepaarte Zufallsströme); bei gleicher Ankunftsart sind auch "
    "die Ankünfte gleich. ρ, q, die beiden Zuordnungen und die Sammelfrist δ kommen aus der Seitenleiste.")
_c1, _c2, _c3 = st.columns(3)
with _c1:
    dv_vergleich = st.selectbox("Vergleich", list(P.VERGLEICHE), key="dv_vergleich", format_func=lambda k: P.VERGLEICHE[k][0])
    dv_seed = st.selectbox("Zufalls-Seed des Laufs", P.SEEDS_DRAUFSICHT, key="dv_seed", help="Die Draufsicht zeigt einen einzelnen Lauf, keine Messreihe; die Zufalls-Seeds sind die ersten der Messreihen.")
with _c2:
    dv_profil = st.selectbox("Spitzenform", list(profile), key="dv_profil",
                             format_func=lambda pw: "%s: φ %s, w %s" % (", ".join(profile[pw]), EV.zahl(pw[0], 1), EV.zahl(pw[1], 1)),
                             help="Anteil φ der Pakete im Spitzenfenster der Breite w (Anteil von P). Die erste Form ist die des Rasters der Reiter 1 und 2.")
    dv_ausschnitt = st.selectbox("Ausschnitt um", list(P.AUSSCHNITT_NAMEN), key="dv_ausschnitt", format_func=P.AUSSCHNITT_NAMEN.get,
                                 help="%d Ticks des Laufs; die Zeitleiste zeigt, wo sie liegen." % P.AUSSCHNITT_DAUER)
with _c3:
    dv_frist_art = st.radio("Frist", P.FRISTEN, key="dv_frist")
    if dv_frist_art == P.FRISTEN[1]:
        dv_tau = st.select_slider("Spielraum τ (Ticks)", options=C.TAUS, value=P.TAU_STANDARD, key="dv_tau")
dv_frist = ("s", delta) if dv_frist_art == P.FRISTEN[0] else ("t", dv_tau)
dv_zellen = tuple(((bezug if art == "bezug" else regel), mit) for art, mit in P.VERGLEICHE[dv_vergleich][1])
dv_titel = [ring_titel(b_, art_, mit_) for b_, (art_, mit_) in zip((z[0] for z in dv_zellen), P.VERGLEICHE[dv_vergleich][1])]
with st.spinner("Rechne die Läufe für die Draufsicht ..."):
    dv = _szenen(rho, q, dv_zellen, dv_profil[0], dv_profil[1], dv_seed, dv_frist, dv_ausschnitt)
_sz0 = dv["szenen"][0]
_a, _b = _sz0["zeit"]["spitze"]
if dv["wahl"] != dv_ausschnitt:
    st.info("In keinem der gezeigten Läufe verfehlt ein Paket seine Frist; der Ausschnitt liegt deshalb am Ende der Spitze." if dv_ausschnitt == "spaet" else
            "Die paketbezogene Frist hat keinen Zeitpunkt für alle Pakete; der Ausschnitt liegt deshalb am Ende der Spitze.")
st.caption(
    "Gezeigt wird ein einzelner Lauf (Zufalls-Seed %d, ρ %s, q %s, %d Pakete je Ring): die Ticks %d bis %d (%d Ticks, Ausschnitt um: %s). Das Spitzenfenster liegt bei den Ticks %d bis %d (φ %s, w %s). "
    "Die Farbe eines Pakets ist seine Zielrutsche; bei zwei verschiedenen Zuordnungen hat dasselbe Ziel in beiden Ringen verschiedene Rutschen und Farben. Ein Paket mit gestricheltem Rand "
    "verfehlt seine Frist (nicht verladen oder nach der Frist verladen; das steht im Protokoll des ganzen Laufs, im Ausschnitt ist die Frist meist noch nicht erreicht)."
    % (dv_seed, EV.zahl(rho, 2), EV.q_text(q), _sz0["kopf"]["n"], _sz0["von"], _sz0["bis"] - 1, P.AUSSCHNITT_DAUER, P.AUSSCHNITT_NAMEN[dv["wahl"]], _a, _b,
       EV.zahl(dv_profil[0], 1), EV.zahl(dv_profil[1], 1)))
st.caption(
    "Die Draufsicht zeigt einen einzelnen Lauf (ein Zufalls-Seed), keine Mittelwerte; sie rechnet nichts, sie spielt das Protokoll ab; Zähler gelten nur für diesen Ausschnitt. "
    "W und die Verdikte stammen aus den vorgerechneten %d Zufalls-Seeds." % len(C.BAU_SEEDS))
st.iframe(SZ.seite([(t_, s_) for t_, s_ in zip(dv_titel, dv["szenen"])], LAY.dunkles_design()), height="content")
st.caption("Im ganzen Lauf (nicht nur im Ausschnitt) verfehlen ihre Frist: " + "; ".join(
    "%s: %d von %d Paketen" % (t_, sum(s_["zeit"]["spaet"]), s_["kopf"]["n"]) for t_, s_ in zip(dv_titel, dv["szenen"])) + ". Das ist dieser eine Lauf, kein Mittel.")
_pw = DA.r_punkt(q, rho, bezug, regel, delta)
if dv_profil == list(profile)[0] and dv_frist[0] == "s" and _pw is not None:
    st.markdown("**Verdikt der vorgerechneten Messreihe zu dieser Auswahl** (Zuordnung %s gegen Bezug %s, Spitzenform des Rasters, nicht dieser Lauf):" % (regel, bezug))
    zeige(EV.verdikt_w(_pw["W"], _pw["se_W"], _pw["n_seeds"], bezug, EV.einstellung_text(rho, q, regel, delta), (_pw["V_S"], _pw["V_Z"])))
else:
    st.caption("Zu dieser Auswahl gibt es hier kein vorgerechnetes W (vorgerechnet ist die Spitzenform des Rasters mit Sammelfrist und den Zellen aus Reiter 1; für die festen Einstellungen S1 bis S6 steht W in Reiter 3).")

# ---- Reiter ---------------------------------------------------------------------------------------------------------------------------------------

tab1, tab2, tab3, tab4 = st.tabs(["1 Addieren sich Spitze und Zuordnung?", "2 Wo liegt die Reserve?", "3 Wie viel Spielraum hat die Frist?", "4 Warum?"])

# ---- E1 -----------------------------------------------------------------------------------------------------------------------------------------------
with tab1:
    st.subheader("🔬 Addieren sich Spitze und Zuordnung?")
    st.markdown("Gewählte Zelle (Seitenleiste): **%s, Bezug %s**." % (EV.einstellung_text(rho, q, regel, delta), bezug))
    p = DA.r_punkt(q, rho, bezug, regel, delta)
    if p is None:
        st.info(EV.nicht_vorgerechnet_text(q, bezug, regel))
    else:
        links, rechts = st.columns([1, 1])
        with links:
            st.markdown("**Die vier Zellen** (Verspätungsanteil in Pp aller Pakete, Mittel über %d Zufalls-Seeds, %d Pakete je Lauf):" % (p["n_seeds"], p["n"]))
            zeilen = [
                ("V_G", "gleichmäßig, Zuordnung %s (Grundverlust)" % bezug, p["V_G"], p["se_V_G"]),
                ("V_S", "Spitze allein, Zuordnung %s" % bezug, p["V_S"], p["se_V_S"]),
                ("V_Z", "Zuordnung %s allein, gleichmäßig" % regel, p["V_Z"], p["se_V_Z"]),
                ("V_SZ", "Spitze und Zuordnung %s zugleich" % regel, p["V_SZ"], p["se_V_SZ"]),
                ("V_S + V_Z", "Summe der Einzelverluste", p["V_S"] + p["V_Z"], None),
                ("W", "V_SZ − V_S − V_Z (Bezug %s)" % bezug, p["W"], p["se_W"]),
            ]
            st.dataframe([{"Größe": g, "Zelle": z, "Pp aller Pakete": pp(w, 2, g != "V_G"), "SE": "" if s is None else pp(s, 2)} for g, z, w, s in zeilen], hide_index=True, width="stretch")
            st.metric("W (Pp aller Pakete, Bezug %s)" % bezug, pp(p["W"], 2, True), help="Positiv: der gemeinsame Verlust ist größer als die Summe der Einzelverluste.")
        with rechts:
            st.plotly_chart(VIS.fig_summe_gegen_gemeinsam(p), width="stretch", key="abb_e1_summe")
        zeige(EV.verdikt_w(p["W"], p["se_W"], p["n_seeds"], bezug, EV.einstellung_text(rho, q, regel, delta), (p["V_S"], p["V_Z"])))
        st.caption(EV.satz_haelften(p["W_h1"], p["W_h2"], p["n_seeds"]))
        andere = []
        for qq in P.Q_AUSWAHL:
            pq = DA.r_punkt(qq, rho, bezug, regel, delta)
            andere.append({"q": EV.q_text(qq), "W (Pp)": "nicht vorgerechnet" if pq is None else pp(pq["W"], 2, True), "SE": "" if pq is None else pp(pq["se_W"], 2),
                           "Urteil": "" if pq is None else {1: "signifikant positiv", -1: "signifikant negativ", 0: "nicht signifikant"}[pq["klasse"]]})
        with st.expander("Dieselbe Auslastung bei anderem q (Zuordnung %s, Bezug %s, δ %d)" % (regel, bezug, delta)):
            st.dataframe(andere, hide_index=True, width="stretch")
    st.caption("**Falle: Bodeneffekt, Zähleinheit Pp aller Pakete.** Bei kleiner Auslastung (ρ 0,50) und in Reiter 3 in den Einstellungen S1 und S4 liegt schon der gemeinsame Verlust V_SZ unter 1 Pp, und W ist nicht signifikant: "
               "dort gibt es keine messbare Wechselwirkung, weil kaum etwas verloren geht, nicht weil sich die Verluste addieren. Sind V_S und V_Z einzeln unter 1 Pp, kann W trotzdem signifikant sein (S2, S5, S6). "
               "Gegenprobe: ohne Spitze (φ = 0) ist W exakt 0 (Test).")

# ---- E2 -----------------------------------------------------------------------------------------------------------------------------------------------
with tab2:
    st.subheader("🔬 Wo liegt die Reserve?")
    st.markdown("Gewählt: **q %s, Zuordnung %s gegen Bezug %s, Sammelfrist δ %d.**" % (EV.q_text(q), regel, bezug, delta))
    v = DA.verlauf(q, bezug, regel, delta)
    if v is None:
        st.info(EV.nicht_vorgerechnet_text(q, bezug, regel))
    else:
        ws, ses = [e["W"] for e in v], [e["se_W"] for e in v]
        vergleich = None
        if q != C.UNENDLICH and DA.vorgerechnet(C.UNENDLICH, bezug, regel):
            vi = DA.verlauf(C.UNENDLICH, bezug, regel, delta)
            vergleich = ("q unendlich (Rutschenbegrenzung aus)", [e["W"] for e in vi], [e["se_W"] for e in vi])
        xg, _ = EV.gipfel(C.RHO_RASTER_BREIT, ws)
        st.plotly_chart(VIS.fig_verlauf(C.RHO_RASTER_BREIT, ws, ses, "q %s" % EV.q_text(q), vergleich, xg), width="stretch", key="abb_e2_verlauf")
        zeige(EV.verdikt_verlauf(C.RHO_RASTER_BREIT, ws, ses, q, bezug, regel, delta))
        st.caption("Das Raster hat zwischen ρ 0,95 und 1,05 einen größeren Schritt (0,10) als sonst (0,05); ein Vorzeichenwechsel dort lässt sich nur auf dieses Intervall eingrenzen. "
                   "Am größten Wert: %s" % EV.satz_haelften(v[C.RHO_RASTER_BREIT.index(xg)]["W_h1"], v[C.RHO_RASTER_BREIT.index(xg)]["W_h2"], v[0]["n_seeds"]))

    st.markdown("**Der Gipfel wandert mit q** (Zuordnung Z gegen Bezug G, δ %d; Gipfel über das Raster ρ 0,50 bis 0,95 wie in der Aussage A2):" % delta)
    zeilen = []
    for qq in P.Q_AUSWAHL:
        vq = DA.verlauf(qq, "G", "Z", delta)
        raster = C.RHO_RASTER
        wq = [vq[C.RHO_RASTER_BREIT.index(r)] for r in raster]
        xq, _ = EV.gipfel(raster, [e["W"] for e in wq])
        e = vq[C.RHO_RASTER_BREIT.index(xq)]
        zeilen.append({"q": EV.q_text(qq), "Gipfel bei ρ": pp(xq), "W am Gipfel (Pp)": pp(e["W"], 2, True), "SE": pp(e["se_W"], 2),
                       "W bei ρ 1,05": pp(vq[C.RHO_RASTER_BREIT.index(1.05)]["W"], 2, True), "W bei ρ 1,15": pp(vq[C.RHO_RASTER_BREIT.index(1.15)]["W"], 2, True)})
    st.dataframe(zeilen, hide_index=True, width="stretch")
    st.caption("Der „Gipfel“ ist der größte Wert des Rasters. Liegt der Nachbarwert höchstens etwa 1 SE darunter, ist die Lage des Gipfels von der Nachbarschaft nicht unterscheidbar (Beispiele: q 1 bei ρ 0,70 und 0,75, q unendlich bei ρ 0,80 bis 0,95).")
    st.markdown("**Die Fristreserve δ beseitigt W nicht, sie verschiebt den Gipfel** (q 2, Zuordnung Z gegen Bezug G):")
    zeilen = []
    for d_ in C.DELTAS:
        vd = DA.verlauf(2, "G", "Z", d_)
        wd = [vd[C.RHO_RASTER_BREIT.index(r)] for r in C.RHO_RASTER]
        xd, _ = EV.gipfel(C.RHO_RASTER, [e["W"] for e in wd])
        e = vd[C.RHO_RASTER_BREIT.index(xd)]
        zeilen.append({"δ": d_, "Gipfel bei ρ": pp(xd), "W am Gipfel (Pp)": pp(e["W"], 2, True), "W bei ρ 0,75 (Pp)": pp(vd[C.RHO_RASTER_BREIT.index(0.75)]["W"], 2, True)})
    st.dataframe(zeilen, hide_index=True, width="stretch")
    st.markdown("**Der Bezug der Zuordnung ändert Höhe und Lage von W** (q 2, Zuordnung Z, δ %d). Die Identität W_L − W_G = V_S(G) − V_S(L) gilt je Zufalls-Seed, also auch im Mittel:" % delta)
    zeilen = []
    for r in C.RHO_RASTER:
        pg, pl = DA.r_punkt(2, r, "G", "Z", delta), DA.r_punkt(2, r, "L", "Z", delta)
        zeilen.append({"ρ": pp(r), "W gegen G": pp(pg["W"], 2, True), "W gegen L": pp(pl["W"], 2, True), "W_L − W_G": pp(pl["W"] - pg["W"], 2, True),
                       "V_S(G) − V_S(L)": pp(pg["V_S"] - pl["V_S"], 2, True)})
    st.dataframe(zeilen, hide_index=True, width="stretch")
    st.caption("**Falle: Wechselwirkung nur mit Auslastungsangabe, Zähleinheit ρ.** „Gemeinsam schlimmer als die Summe“ gilt in diesem Modell nur in einem Band der Auslastung; darüber kehrt sich das Vorzeichen um, "
               "und der Gipfel wandert mit q, δ und Bezug. Der Vorzeichenwechsel braucht endliches q (bei q unendlich ist W in keiner der 35 Einstellungen von Reiter 4 signifikant negativ); "
               "dass die Rezirkulation die Ursache ist, ist eine Deutung, nicht bewiesen.")

# ---- E3 -----------------------------------------------------------------------------------------------------------------------------------------------
with tab3:
    st.subheader("🔬 Wie viel Spielraum hat die Frist?")
    schluessel = "tau_Z" if regel == "Z" else "tau_K"
    sammel_schluessel = "sammel_Z" if regel == "Z" else "sammel_K"
    kurven = {}
    for s in C.FEST:
        e_ = DA.einstellung(s)[schluessel]
        kurven[s] = ([e_[str(t)]["W"] for t in C.TAUS], [e_[str(t)]["se_W"] for t in C.TAUS])
    e = DA.einstellung(einst)
    ws, ses = kurven[einst]
    vss = [e[schluessel][str(t)]["V_S"] for t in C.TAUS]
    st.markdown("Gewählt: **%s**, q 2, Zuordnung %s gegen Bezug G, %d Zufalls-Seeds." % (S_NAMEN[einst], regel, e[sammel_schluessel]["n_seeds"]))
    st.plotly_chart(VIS.fig_spielraum(C.TAUS, kurven, einst, vss), width="stretch", key="abb_e3_tau")
    zeige(EV.verdikt_spielraum(einst, C.TAUS, ws, ses, vss, e[sammel_schluessel]["W"], e[sammel_schluessel]["se_W"], regel))
    paare = [(w, s_) for name in C.FEST for w, s_ in zip(*kurven[name])]
    st.info("Über alle sechs Einstellungen und acht Spielräume: %s." % EV.zaehlung(paare, "Zellen")["text"])
    tabelle = []
    for s in C.FEST:
        ek = DA.einstellung(s)
        zeile = {"Einstellung": s, "Sammelfrist D = P + δ": "%s (SE %s)" % (pp(ek[sammel_schluessel]["W"], 2, True), pp(ek[sammel_schluessel]["se_W"], 2))}
        for t, w_, s_ in zip(C.TAUS, *kurven[s]):
            zeile["τ %d" % t] = pp(w_, 1, True) + ("" if EV.signifikant(w_, s_) else " (n. s.)")
        tabelle.append(zeile)
    st.markdown("**W (Pp aller Pakete) je Einstellung und Spielraum τ**; „n. s.“ heißt nicht signifikant (unter 1 Pp oder unter 2 SE):")
    st.dataframe(tabelle, hide_index=True, width="stretch")
    st.caption("**Falle: Die Wirkung hängt am Spielraum, nicht an der „Definition“ der Frist. Zähleinheit: Pakete (Pp) gegen Spielraum (Ticks).** Wo die Spitze allein schon den größten Teil der Pakete verspätet "
               "(kleiner Spielraum, hohe Auslastung), ist W klein oder negativ; am größten ist es dort, wo die Spitze allein einen mittleren Anteil verspätet (hinterlegtes Fenster 5 bis 60 Pp in der unteren Abbildung); "
               "ab einem Spielraum, der größer ist als jede Durchlaufzeit, ist W null. Bei paketbezogener Frist wirkt δ nicht: S5 gibt dieselben Werte wie S2.")

# ---- E4 -----------------------------------------------------------------------------------------------------------------------------------------------
with tab4:
    st.subheader("🔬 Warum? Was erklärt die Wechselwirkung?")
    st.markdown("**a) Handbeispiel Teil A: der Mechanismus in zwei Rutschen** (live gerechnet mit Brüchen, exakt). Zwei Rutschen A und B, Sammelfenster P = 100, Rate 1/4 je Tick, Frist 120. "
                "Zuordnung G: Anteile 1/2 und 1/2; Z: 3/4 und 1/4. Spitze: die Hälfte der Pakete im Fenster [40, 60), der Rest gleichmäßig.")

    def hand(n):
        return FL.w_bruch(n, (Fraction(1, 2), Fraction(1, 2)), (Fraction(3, 4), Fraction(1, 4)), 100, 40, 60, Fraction(1, 2), Fraction(1, 4), 120)

    w_, v_, je_ = hand(hand_n)
    zellen_name = {"G": ("gleichmäßig", "1/2 : 1/2"), "S": ("mit Spitze", "1/2 : 1/2"), "Z": ("gleichmäßig", "3/4 : 1/4"), "SZ": ("mit Spitze", "3/4 : 1/4")}
    st.dataframe([{"Zelle": k, "Ankünfte": zellen_name[k][0], "Anteile A : B": zellen_name[k][1], "verspätet A": bruch_text(je_[k][0]), "verspätet B": bruch_text(je_[k][1]),
                   "Verspätungsanteil (Pp)": pp(float(v_[k] * 100), 2)} for k in ("G", "S", "Z", "SZ")], hide_index=True, width="stretch")
    zeige(EV.verdikt_hand(hand_n, float((v_["S"] - v_["G"]) * 100), float((v_["Z"] - v_["G"]) * 100), float((v_["SZ"] - v_["G"]) * 100)))
    ns = list(range(P.HAND_N[0], P.HAND_N[1] + 1, P.HAND_N[2]))
    st.plotly_chart(VIS.fig_hand(ns, [float(hand(n)[0] * 100) for n in ns], hand_n), width="stretch", key="abb_e4_hand")
    st.caption("Das Handbeispiel zeigt den Mechanismus (Reserve, dann Sättigung) in zwei Rutschen, nicht die Vorhersage der Simulation.")

    st.markdown("**b) Fluid-Rechnung ohne Ring gegen die Simulation** (vorgerechnet, 20 Zufalls-Seeds je Einstellung, %s)." % variante_name(variante))
    rhos = DA.N2_RHOS
    zeilen, sim, sim_se, flu, q2w, q2se, q1w, q1se = [], [], [], [], [], [], [], []
    for r in rhos:
        pi, p2, p1 = DA.n2_punkt(C.UNENDLICH, variante, r), DA.n2_punkt(2, variante, r), DA.n2_punkt(1, variante, r)
        for liste, wert in ((sim, pi["W"]), (sim_se, pi["se_W"]), (flu, pi["W_fluid"]), (q2w, p2["W"]), (q2se, p2["se_W"]), (q1w, p1["W"]), (q1se, p1["se_W"])):
            liste.append(wert)
        zeilen.append({"ρ": pp(r), "Simulation q unendlich": "%s (SE %s)" % (pp(pi["W"], 2, True), pp(pi["se_W"], 2)), "Fluid": pp(pi["W_fluid"], 2, True),
                       "Simulation q 2": "%s (SE %s)" % (pp(p2["W"], 2, True), pp(p2["se_W"], 2)), "Simulation q 1": "%s (SE %s)" % (pp(p1["W"], 2, True), pp(p1["se_W"], 2))})
    st.plotly_chart(VIS.fig_fluid(rhos, sim, sim_se, flu, q2w, q2se), width="stretch", key="abb_e4_fluid")
    st.dataframe(zeilen, hide_index=True, width="stretch")
    zeige(EV.verdikt_fluid(AG["A11"]["messung"], DA.n2_negativ(1), DA.n2_negativ(2)))

    st.markdown("**c) Kasten „anderes Maß“: Durchsatz in Überlast.** Statt des Verspätungsanteils der Durchsatz (Räumungen je Tick) bei ρ_nom 1,2; Faktoren: Eingabe verengt (E) und Zuordnung Z. "
                "Maß und Last unterscheiden sich damit von den Reitern 1 bis 3 zugleich.")
    zellen = [z for z in DA.min_zellen() if z["klasse"] != "Boden"]
    st.plotly_chart(VIS.fig_lambda([z["lam"] for z in zellen], [z["klasse"] for z in zellen]), width="stretch", key="abb_e4_lambda")
    zeige(EV.verdikt_ueberdeckung(AG["A10"]["messung"]))
    st.caption("**Falle: Erklären ist nicht Nachweisen, Zähleinheit Pp und Strukturzellen.** Das Fluid kennt keine Rezirkulation; der Abstand zur Simulation bei q 2 ist beobachtet, nicht als Rezirkulation bewiesen. "
               "In den Einstellungen mit einem Einzelverlust unter 2 Pp (Boden) sagt W_X nichts; sie zählen nicht als Bestätigung.")

# ---- Bestätigung auf frischen Zufalls-Seeds -------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("✅ Bestätigung auf frischen Zufalls-Seeds")
st.markdown(
    "Die Messreihen der Reiter 1 bis 4 wurden mit dem Kern dieser Demo auf den Zufalls-Seeds **%d bis %d** neu gerechnet (100 Zufalls-Seeds; Fluid-Gegenprobe 20; ausgenommen das Handbeispiel in Brüchen und die Abschaltprüfung mit eigenen Konfigurationen) "
    "und gegen Erwartungen gezählt, die vor dem ersten Messlauf festgeschrieben wurden (`BAU_HYPOTHESEN.md`). Die Messung steht in `data\\*.json` und lässt sich mit `tools\\dkg_make_*.py --check` neu rechnen. Ergebnis: **%s.** "
    "Drei der bestätigten Aussagen (A10, A14, A17) zählen nur deshalb als bestätigt, weil eine vorab erwartete Verfehlung eingetreten ist (A10: N1-a; A14: R3, R5, B2, N1-a, N5-b; A17: N5-b)."
    % (C.BAU_SEEDS[0], C.BAU_SEEDS[-1], _uz["text"]))
st.dataframe([{"Nr.": nr, "Erwartung (vorab festgeschrieben)": e["erwartung"], "Urteil": e["urteil"], "Messung im Bau": EV.messung_text(nr, e["messung"])}
              for nr, e in sorted(AG.items(), key=lambda kv: int(kv[0][1:]))], hide_index=True, width="stretch")
a13 = AG["A13"]["messung"]
with st.expander("Abschaltprüfung: fünf Prüfarten (Ring, Rutschenbegrenzung q, Spitze, Zuordnung), je gezählt"):
    arten = {"T": "zweite Umsetzung des Rings auf dem kopierten Takt (SimPy)", "Pr": "Protokollprüfer aus den Zeitstempeln (Bilanz, Platzgrenze, Little)",
             "V": "Lindley-Vorgänger (nur q unendlich)", "S": "Spitze aus gegen kein Profil (Selbstvergleich)", "Z": "Zuordnung ändert nur die Rutsche je Ziel (Selbstvergleich)"}
    st.dataframe([{"Prüfart": k, "Was verglichen wird": arten[k], "Konfigurationen": a13["konfigurationen"][k], "Zellen von 40": a13["zellen"][k], "Abweichungen": a13["abweichungen"][k]}
                  for k in arten], hide_index=True, width="stretch")
    n_ = a13["negativ"]
    st.caption("Negativkontrollen (der Baustein, der ausgeschaltet wurde, muss einen Unterschied machen): q endlich gegen den q-blinden Vorgänger in %d von %d Konfigurationen, Spitze an gegen aus in %d von %d, "
               "andere Zuordnung in %d von %d. Streng gegen eine unabhängige Rechnung gemessen sind T, Pr und V (V nur bei q unendlich); S und Z sind Selbstvergleiche im selben Code."
               % (n_["q"][0], n_["q"][1], n_["spitze"][0], n_["spitze"][1], n_["zuordnung"][0], n_["zuordnung"][1]))

# ---- Nicht bestätigt und Grenzen ------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Nicht bestätigt und Grenzen")
st.markdown("**Nicht bestätigt** (die Erwartung wurde vorab festgeschrieben und in der Messung verfehlt; dass R3, R5, B2, N1-a und N5-b verfehlt würden, war nach der Vormessung der Planung vorab ebenfalls erwartet, Aussage A14):")
_rand = DA.r_punkt(C.UNENDLICH, C.RHO_RASTER_BREIT[-1], "G", "Z", C.DELTA_STANDARD)
_plateau = [DA.r_punkt(C.UNENDLICH, r, "G", "Z", C.DELTA_STANDARD)["W"] for r in C.RHO_RASTER if r >= 0.80]
_gl = EV.gipfel(C.RHO_RASTER_BREIT, [p["W"] for p in DA.verlauf(C.UNENDLICH, "L", "Z", C.DELTA_STANDARD)])
for kuerzel, satz in EV.nicht_bestaetigt(AG, _rand["W"], _rand["rho"], (min(_plateau), max(_plateau)), _gl):
    st.markdown("* **%s:** %s" % (kuerzel, satz))
st.markdown("**Urteil über die Strukturlesart** („Minimum-Struktur gibt negatives W, Reserve mit Schwelle positives, Einzelverlust an der Decke negatives“): **teils**. Die Reserve ist gestützt (Reiter 1, 2 und 4), "
            "die Decke nur bei endlichem q und kleinem Spielraum (Reiter 2 und 3), die Minimum-Struktur nur teilweise (Reiter 4).")
st.markdown(
    "**Grenzen:**\n"
    "* Die Höhe von W hängt an der Stichprobe der Zufalls-Seeds, am Bezug der Zuordnung und am Spielraum der Frist; das Vorzeichen an Auslastung, Rutschenplatz, Spielraum und Maß. Ein Vergleich mit dem Vorzeichen in einem anderen Modell ist keine Aussage über einen Hub.\n"
    "* Vorgerechnet sind nicht alle Kombinationen: Zuordnung K nur bei q 2 (Bezug G), Bezug L nur bei q 2 und unendlich (Zuordnung Z); die Spitzenform im Raster ist φ 0,5 mit w 0,2, andere Formen nur in den Einstellungen S4 und S6 (Reiter 3) und in den Varianten V2 und V3 der Fluid-Gegenprobe (Reiter 4).\n"
    "* Die Zuordnungstabellen G, K, L und P sind gegen die Planungs-Vormessung bitgleich geprüft (nur lokal mit den Planungsdateien; der Test überspringt sich ohne sie, also in der CI); die Regel Z benutzt hier andere Zufallsströme (SplitMix64) und unterscheidet sich Seed für Seed von der Vormessung, nur die Struktur (drei Ziele je Rutsche) ist gleich.\n"
    "* Die Rezirkulation (endliches q) als Ursache des Vorzeichenwechsels ist eine Deutung, kein Beweis (geprüft ist nur: das Fluid ohne Rezirkulation trifft bei q unendlich Klasse, Gipfel und Rang, bei q 2 nicht die Höhe).\n"
    "* Zahlen aus anderen Modellen (Lager, Terminal in `kai-gesamt-demo`) stehen nicht hier; die Modelle sind verschieden, die Größen sind nicht vergleichbar. Zur Zuordnung von Zielen zu Rutschen und zur "
    "Wechselwirkung mit den Eingabestellen: Fedtke und Boysen (2017, Transportation Science 51(1)); das ist die Behauptung des Quellenberichts (Stufe K), die Zahlen wurden nicht gelesen.\n"
    "* Bewusst nicht enthalten: Überlaufrutsche, Rundenobergrenze, gemischte Räumzeiten je Rutsche, gestaffelte Fristen je Tor, Besetzungsregeln, ein Optimum der Eingabestellen, Daten einer realen Anlage.")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        "**Lesehilfe.** Gegeben ist ein Lauf des Ringsorters mit N Paketen je Zufalls-Seed; gesucht ist, ob der Verspätungsanteil bei Spitze **und** Zuordnung zugleich die Summe der beiden "
        "Einzelverluste ist. Das hier ist eine Skizze der Kennzahlen und der Fluid-Rechnung, kein vollständiges Modell; der Ring-Simulator steht in `KERN.md`.\n\n"
        "| Symbol | Bedeutung |\n|---|---|\n"
        "| N | Zahl der Pakete eines Laufs (in allen vier Zellen gleich) |\n"
        "| c_X | Zahl der verspäteten Pakete in Zelle X (G, S, Z, SZ; Spitze S, schlechte Zuordnung Z) |\n"
        "| V_S, V_Z, V_SZ | Verspätungsanteil über dem Grundverlust V_G, in Pp aller Pakete |\n"
        "| W | Wechselwirkung; positiv heißt: gemeinsam größer als die Summe |\n"
        "| P, δ, τ | Anlieferfenster, Sammelfrist D = P + δ, Spielraum τ der paketbezogenen Frist (Ticks) |\n"
        "| L_E, L_Z, W_X, λ | Einzelverluste und Wechselwirkung des Durchsatzes (Faktoren E und Z), Überdeckungsanteil |\n"
        "| N_c, F, μ, T | Pakete der Rutsche c, Verteilungsfunktion der Ankünfte, Räumrate 1/r, Frist abzüglich der Laufzeit 30 zur Rutsche |")
    st.markdown("Verspätungsanteile und Wechselwirkung (je Zufalls-Seed, dann Mittel und Standardfehler SE = s/√n über die Zufalls-Seeds):")
    st.latex(r"V_X = \frac{100}{N}\,(c_X - c_G), \qquad W = V_{SZ} - V_S - V_Z = \frac{100}{N}\,(c_{SZ} - c_S - c_Z + c_G)")
    st.markdown("Signifikant heißt $|W| \\geq 1$ Pp und $|W| \\geq 2\\,\\mathrm{SE}$. Verspätet ist ein Paket bei der Sammelfrist, wenn es nach $D = P + \\delta$ verladen wird, bei der paketbezogenen Frist, wenn "
                "Verladung minus Ankunft größer als $\\tau$ ist. Der Bezug ändert nur $V_S$ und $V_G$:")
    st.latex(r"W_L - W_G = V_S(G) - V_S(L)")
    st.markdown("Fluid-Rechnung ohne Ring (Handbeispiel und Gegenprobe), je Rutsche c:")
    st.latex(r"a_c = \min\Bigl(N_c,\ \min_{t \le T}\bigl[N_c\,F(t) + \mu\,(T - t)\bigr]\Bigr), \qquad \text{verspätet}_c = N_c - a_c")
    st.markdown("Überdeckungsanteil beim Durchsatzmaß (0 additiv, 1 Minimum-Struktur):")
    st.latex(r"\lambda = \frac{-W_X}{\min(L_E,\,L_Z)}")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
