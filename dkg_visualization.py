"""Plotly-Abbildungen der App (alle Achsen gesperrt, `fixedrange`, damit Touch-Scrollen nicht am Diagramm hängen bleibt). Die Zahlen kommen aus den vorgerechneten Zellen."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import dkg_evaluation as EV

FARBE_W = "#1f77b4"
FARBE_VERGLEICH = "#7f7f7f"
FARBE_POS = "#d62728"
FARBE_NEG = "#2ca02c"
FARBE_NS = "#9e9e9e"
FARBE_FLUID = "#ff7f0e"


def _fest(fig: go.Figure) -> go.Figure:
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    return fig


def _farben(ws, ses):
    return [FARBE_POS if EV.klasse_w(w, s) == 1 else FARBE_NEG if EV.klasse_w(w, s) == -1 else FARBE_NS for w, s in zip(ws, ses)]


def fig_summe_gegen_gemeinsam(p: dict) -> go.Figure:
    """Zwei Säulen: die Summe der Einzelverluste V_S + V_Z (gestapelt) gegen den gemeinsam gemessenen Verlust V_SZ (Pp aller Pakete, Mittel über die Zufalls-Seeds)."""
    fig = go.Figure()
    fig.add_bar(name="V_S (Spitze allein)", x=["Summe der Einzelverluste"], y=[p["V_S"]], marker_color="#aec7e8")
    fig.add_bar(name="V_Z (Zuordnung allein)", x=["Summe der Einzelverluste"], y=[p["V_Z"]], marker_color="#ffbb78")
    fig.add_bar(name="V_SZ (gemeinsam gemessen)", x=["gemeinsam gemessen"], y=[p["V_SZ"]], error_y=dict(type="data", array=[2 * p["se_V_SZ"]], visible=True), marker_color=FARBE_W)
    fig.update_layout(barmode="stack", yaxis_title="Verspätungsanteil über V_G (Pp aller Pakete)", height=330)
    return _fest(fig)


def fig_verlauf(rhos, ws, ses, q_text: str, vergleich=None, gipfel_x=None, titel: str = "") -> go.Figure:
    """W über ρ mit Band ±2 SE; `vergleich`: (Name, ws, ses) einer zweiten Linie (z. B. q unendlich); `gipfel_x`: ρ der markierten Stelle."""
    fig = go.Figure()
    fig.add_hline(y=0, line_dash="dot", line_color=FARBE_VERGLEICH)
    if vergleich is not None:
        name, wv, sv = vergleich
        fig.add_scatter(x=list(rhos), y=wv, mode="lines+markers", name=name, line=dict(color=FARBE_VERGLEICH, dash="dash"), marker=dict(size=5),
                        error_y=dict(type="data", array=[2 * s for s in sv], visible=True, thickness=1))
    fig.add_scatter(x=list(rhos), y=[w + 2 * s for w, s in zip(ws, ses)], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=list(rhos), y=[w - 2 * s for w, s in zip(ws, ses)], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(31,119,180,0.18)",
                    name="± 2 SE", hoverinfo="skip")
    fig.add_scatter(x=list(rhos), y=list(ws), mode="lines+markers", name="W bei " + q_text, line=dict(color=FARBE_W), marker=dict(size=8, color=_farben(ws, ses)))
    if gipfel_x is not None:
        i = list(rhos).index(gipfel_x)
        fig.add_annotation(x=gipfel_x, y=ws[i], text="größtes W", showarrow=True, arrowhead=2, ax=0, ay=-35)
    fig.update_layout(xaxis_title="Auslastung ρ (der heißesten Rutsche bei Zuordnung G)", yaxis_title="W (Pp aller Pakete)", title=titel, height=420)
    fig.update_xaxes(tickmode="array", tickvals=list(rhos), ticktext=[EV.zahl(r, 2) for r in rhos])
    return _fest(fig)


def fig_spielraum(taus, kurven: dict, gewaehlt: str, vs_gewaehlt) -> go.Figure:
    """Oben W über den Spielraum τ für alle Einstellungen (die gewählte kräftig), unten der Spitzenverlust V_S der gewählten mit dem Fenster 5 bis 60 % (Übergang)."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.62, 0.38], vertical_spacing=0.08, subplot_titles=("W über den Spielraum τ", "Spitzenverlust V_S der gewählten Einstellung"))
    fig.add_hline(y=0, line_dash="dot", line_color=FARBE_VERGLEICH, row=1, col=1)
    for name, (ws, ses) in kurven.items():
        if name == gewaehlt:
            continue
        fig.add_scatter(x=list(taus), y=ws, mode="lines", name=name, line=dict(width=1, color="#bbbbbb"), row=1, col=1)
    ws, ses = kurven[gewaehlt]
    fig.add_scatter(x=list(taus), y=[w + 2 * s for w, s in zip(ws, ses)], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip", row=1, col=1)
    fig.add_scatter(x=list(taus), y=[w - 2 * s for w, s in zip(ws, ses)], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(31,119,180,0.18)", name="± 2 SE",
                    hoverinfo="skip", row=1, col=1)
    fig.add_scatter(x=list(taus), y=ws, mode="lines+markers", name=gewaehlt, line=dict(color=FARBE_W, width=3), marker=dict(size=8, color=_farben(ws, ses)), row=1, col=1)
    fig.add_hrect(y0=5, y1=60, fillcolor="rgba(255,127,14,0.12)", line_width=0, row=2, col=1)
    fig.add_scatter(x=list(taus), y=list(vs_gewaehlt), mode="lines+markers", name="V_S", line=dict(color=FARBE_FLUID), marker=dict(size=6), showlegend=False, row=2, col=1)
    fig.update_xaxes(type="log", tickvals=list(taus), ticktext=[str(t) for t in taus], title_text="Spielraum τ (Ticks)", row=2, col=1)
    fig.update_yaxes(title_text="W (Pp)", row=1, col=1)
    fig.update_yaxes(title_text="V_S (Pp)", row=2, col=1)
    fig.update_layout(height=560)
    return _fest(fig)


def fig_fluid(rhos, sim, se, fluid, q2=None, q2_se=None, titel: str = "") -> go.Figure:
    """W der Simulation ohne Rutschenbegrenzung (mit ±2 SE) gegen die Fluid-Rechnung ohne Ring; optional die Simulation bei q 2 (dort liegt das Fluid weit darunter)."""
    fig = go.Figure()
    fig.add_hline(y=0, line_dash="dot", line_color=FARBE_VERGLEICH)
    fig.add_scatter(x=list(rhos), y=sim, mode="lines+markers", name="Simulation, q unendlich", line=dict(color=FARBE_W), error_y=dict(type="data", array=[2 * s for s in se], visible=True))
    fig.add_scatter(x=list(rhos), y=fluid, mode="lines+markers", name="Fluid-Rechnung ohne Ring", line=dict(color=FARBE_FLUID, dash="dash"))
    if q2 is not None:
        fig.add_scatter(x=list(rhos), y=q2, mode="lines+markers", name="Simulation, q 2", line=dict(color=FARBE_VERGLEICH),
                        error_y=dict(type="data", array=[2 * s for s in q2_se], visible=True, thickness=1))
    fig.update_layout(xaxis_title="Auslastung ρ", yaxis_title="W (Pp aller Pakete)", title=titel, height=380)
    fig.update_xaxes(tickmode="array", tickvals=list(rhos), ticktext=[EV.zahl(r, 2) for r in rhos])
    return _fest(fig)


def fig_hand(ns, ws, n_aktuell: int) -> go.Figure:
    """Handbeispiel Teil A: W über die Paketzahl N (Brüche, exakt); die gewählte Paketzahl ist markiert."""
    fig = go.Figure()
    fig.add_hline(y=0, line_dash="dot", line_color=FARBE_VERGLEICH)
    fig.add_scatter(x=list(ns), y=list(ws), mode="lines+markers", name="W", line=dict(color=FARBE_W), marker=dict(size=7))
    if n_aktuell in list(ns):
        fig.add_scatter(x=[n_aktuell], y=[ws[list(ns).index(n_aktuell)]], mode="markers", name="gewählt", marker=dict(size=14, color=FARBE_POS, symbol="circle-open", line=dict(width=3)))
    fig.update_layout(xaxis_title="Pakete N im Handbeispiel", yaxis_title="W (Pp)", height=320)
    return _fest(fig)


def fig_lambda(lams, klassen, titel: str = "") -> go.Figure:
    """Überdeckungsanteil λ je Strukturzelle (sortiert): 0 additiv, 1 Minimum; die Schwelle 0,5 ist markiert."""
    farbe = {"Minimum-nah": FARBE_W, "Summe-nah": FARBE_FLUID, "offen": FARBE_NS}
    paare = sorted(zip(lams, klassen))
    fig = go.Figure()
    fig.add_hline(y=0.5, line_dash="dot", line_color=FARBE_VERGLEICH, annotation_text="Schwelle 0,5", annotation_position="top left")
    fig.add_bar(x=list(range(1, len(paare) + 1)), y=[p[0] for p in paare], marker_color=[farbe[p[1]] for p in paare], showlegend=False)
    for name, f in farbe.items():
        fig.add_scatter(x=[None], y=[None], mode="markers", marker=dict(size=10, color=f), name=name)
    fig.update_layout(xaxis_title="Strukturzellen, nach λ sortiert", yaxis_title="Überdeckungsanteil λ", title=titel, height=320)
    fig.update_yaxes(range=[0, 1.1])
    return _fest(fig)
