"""Permalink (begrenzen), Presets (Schnellstart in der Seitenleiste) und die Regler der App (DEMO-PLAYBOOK §2 und §3).

Die Regler wählen eine vorgerechnete Zelle der Messreihen in `data\\*.json` (Zufalls-Seeds 11400 bis 11499); die App rechnet im Lauf nichts außer dem Handbeispiel Teil A und den einzelnen Läufen der Draufsicht (Abschnitt unten). Darum haben die Regler
feste Stützstellen (Auswahl statt freier Zahl). Die UI-Konstanten (Presets, Hilfetexte) stehen hier und nicht in `dkg_constants.py`: diese Datei gehört zum Kern und hat eine festgehaltene Prüfsumme."""

from collections.abc import Callable
from dataclasses import dataclass

import streamlit as st

import dkg_constants as C

VARIANTEN = ("V1", "V2", "V3", "V4", "V5")
HAND_N = (20, 96, 4)            # Handbeispiel Teil A: Pakete N von 20 bis 96 in Schritten von 4
Q_AUSWAHL = C.Q_WERTE           # (1, 2, 4, UNENDLICH)
REGELN = ("Z", "K")
BEZUEGE = ("G", "L")


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object
    lo: int | None = None
    hi: int | None = None
    optionen: tuple | None = None
    zu_url: Callable | None = None          # Wert → Text der Adresszeile (Standard: str)


def _q_aus_text(text) -> int:
    return C.UNENDLICH if str(text) == "inf" else int(text)


def _q_zu_text(q) -> str:
    return "inf" if q >= C.UNENDLICH else str(q)


SETTING_SPECS = {
    "rho": SettingSpec("rho", float, 0.80, optionen=C.RHO_RASTER_BREIT),
    "q": SettingSpec("q", _q_aus_text, 2, optionen=Q_AUSWAHL, zu_url=_q_zu_text),
    "regel": SettingSpec("regel", str, "Z", optionen=REGELN),
    "bezug": SettingSpec("bezug", str, "G", optionen=BEZUEGE),
    "delta": SettingSpec("delta", int, C.DELTA_STANDARD, optionen=C.DELTAS),
    "einst": SettingSpec("einst", str, "S3", optionen=tuple(C.FEST)),
    "variante": SettingSpec("var", str, "V1", optionen=VARIANTEN),
    "hand_n": SettingSpec("n", int, 40, lo=HAND_N[0], hi=HAND_N[1]),
}

# Presets: was ein Preset nicht nennt, steht auf Standard (= das erste Preset). Der Standard der Seite ist das erste Preset.
PRESETS = {
    "Mittlere Auslastung: gemeinsam größer": {},
    "Hohe Auslastung: das Vorzeichen kehrt sich um": {"rho": 1.05},
    "Ohne Rutschenbegrenzung (q unendlich)": {"rho": 0.95, "q": C.UNENDLICH},
    "Anderer Bezug der Zuordnung: L statt G": {"rho": 0.90, "bezug": "L"},
    "Klumpende Zuordnung K": {"rho": 0.65, "regel": "K"},
    "Kleine Auslastung: Bodeneffekt": {"rho": 0.50},
    "Kleiner Spielraum der Frist (S6)": {"rho": 0.70, "einst": "S6"},
    "Handbeispiel in Sättigung (N 60)": {"hand_n": 60},
}
PRESET_HELP = {
    "Mittlere Auslastung: gemeinsam größer": "ρ 0,80, q 2, Zuordnung Z gegen Bezug G, Sammelfrist δ 400: der gemeinsame Verspätungsanteil ist größer als die Summe der Einzelverluste.",
    "Hohe Auslastung: das Vorzeichen kehrt sich um": "ρ 1,05 bei q 2: der gemeinsame Verspätungsanteil ist kleiner als die Summe (Decke).",
    "Ohne Rutschenbegrenzung (q unendlich)": "ρ 0,95 ohne Rutschenbegrenzung: W bleibt klein und positiv, kein Vorzeichenwechsel.",
    "Anderer Bezug der Zuordnung: L statt G": "ρ 0,90, q 2: gegen den Bezug L (LPT ohne Zählgrenze) ist W deutlich größer als gegen G.",
    "Klumpende Zuordnung K": "ρ 0,65, q 2: die extreme Zuordnung K gibt ein viel größeres W als die zufällige Z (K ist nur bei q 2 vorgerechnet).",
    "Kleine Auslastung: Bodeneffekt": "ρ 0,50: es geht kaum etwas verloren, W ist nicht signifikant. Das heißt nicht, dass sich die Verluste addieren.",
    "Kleiner Spielraum der Frist (S6)": "Einstellung S6 (ρ 0,70, φ 0,6, w 0,1): bei kleinem Spielraum (Reiter 3) ist W negativ, bei mittlerem positiv.",
    "Handbeispiel in Sättigung (N 60)": "Handbeispiel Teil A mit 60 Paketen statt 40: die Rutsche A bekommt bei Z drei Viertel der Pakete und ist allein dadurch schon überlastet, W wird negativ.",
}


def bounds(key):
    spec = SETTING_SPECS[key]
    return spec.lo, spec.hi


def begrenzt(key, wert):
    """Wert auf den zulässigen Bereich bringen; None, wenn er nicht zu retten ist."""
    spec = SETTING_SPECS[key]
    if spec.optionen is not None:
        return wert if wert in spec.optionen else None
    if spec.lo is not None:
        wert = min(spec.hi, max(spec.lo, wert))
        wert = spec.lo + ((wert - spec.lo) // HAND_N[2]) * HAND_N[2]       # Schrittweite des Reglers
    return wert


def init_session_state_defaults():
    for key, spec in SETTING_SPECS.items():
        if key not in st.session_state:
            st.session_state[key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for key, spec in SETTING_SPECS.items():
        if spec.url_param not in qp:
            continue
        try:
            wert = begrenzt(key, spec.caster(qp[spec.url_param]))
        except (ValueError, TypeError, OverflowError):
            continue
        if wert is not None:
            st.session_state[key] = wert
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {Schlüssel: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for key, value in values.items():
            spec = SETTING_SPECS[key]
            st.query_params[spec.url_param] = (spec.zu_url or str)(value)
    except Exception:
        pass


def preset_werte(name) -> dict:
    """Alle Regler eines Presets; was es nicht nennt, steht auf Standard."""
    return {key: PRESETS[name].get(key, spec.default) for key, spec in SETTING_SPECS.items()}


def apply_preset(name):
    for key, wert in preset_werte(name).items():
        st.session_state[key] = wert


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None."""
    for name in PRESETS:
        if all(st.session_state.get(key, SETTING_SPECS[key].default) == wert for key, wert in preset_werte(name).items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


# ---- Draufsicht (Auswahl im Hauptbereich, nicht in der Seitenleiste; die UI-Konstanten stehen hier, weil `dkg_constants.py` eine Kern-Prüfsumme hat) ----------------------------------
AUSSCHNITT_DAUER = 300                                              # Ticks des gezeigten Ausschnitts
AUSSCHNITT_VORLAUF = {"beginn": 100, "ende": 150, "spaet": 100, "frist": AUSSCHNITT_DAUER}   # Ticks vor dem Anker (Beginn der Spitze, Ende der Spitze, erste verspätete Ankunft, Tick hinter der Sammelfrist)
AUSSCHNITT_NAMEN = {"spaet": "erste Ankunft, die ihre Frist verfehlt", "ende": "Ende der Spitze", "beginn": "Beginn der Spitze", "frist": "Sammelfrist (die Ticks bis zu ihr)"}
SEEDS_DRAUFSICHT = C.BAU_SEEDS[:10]                                 # Zufalls-Seeds der Draufsicht: die ersten zehn der Messreihen (der Lauf ist ein einzelner, keine Messreihe)
TAU_STANDARD = 600                                                  # Spielraum τ der paketbezogenen Frist, wenn sie gewählt ist
FRISTEN = ("Sammelfrist D = P + δ (δ aus der Seitenleiste)", "paketbezogen: Verladung höchstens τ nach der Ankunft")

# Vergleich: je Ring (Zuordnung, mit Spitze); "bezug" ist die gute Zuordnung des Reglers „Bezug der Zuordnung“, "regel" die schlechte des Reglers „Schlechte Zuordnung“.
VERGLEICHE = {
    "zuordnung": ("Beide mit Spitze: gute gegen schlechte Zuordnung", (("bezug", True), ("regel", True))),
    "spitze_gut": ("Gute Zuordnung: gleichmäßige Ankunft gegen Spitze", (("bezug", False), ("bezug", True))),
    "spitze_schlecht": ("Schlechte Zuordnung: gleichmäßige Ankunft gegen Spitze", (("regel", False), ("regel", True))),
    "beides": ("Gleichmäßig mit guter gegen Spitze mit schlechter Zuordnung", (("bezug", False), ("regel", True))),
    "einzeln": ("Ein Ring: Spitze mit schlechter Zuordnung", (("regel", True),)),
}


def spitzenprofile() -> dict:
    """Die Spitzenformen (φ, w) der festen Einstellungen S1 bis S6, nach Form zusammengefasst: {(φ, w): [Namen der Einstellungen]}; die erste ist die des Rasters (Reiter 1 und 2)."""
    gruppen: dict = {}
    for name, (_, phi, w, _) in C.FEST.items():
        gruppen.setdefault((phi, w), []).append(name)
    return gruppen
