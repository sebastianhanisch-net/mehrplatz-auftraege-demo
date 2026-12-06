"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import mpa_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=legend,
                      legend=dict(orientation="h", y=-0.25))
    return lock_axes(fig)


def _gruppen(zeilen):
    """Aufeinanderfolgende Zeilennummern zu (von, bis)-Gruppen zusammenfassen."""
    gr, start, vor = [], None, None
    for z in sorted(zeilen):
        if start is None:
            start = vor = z
        elif z == vor + 1:
            vor = z
        else:
            gr.append((start, vor))
            start = vor = z
    if start is not None:
        gr.append((start, vor))
    return gr


def build_belegung(k, rows, jobs, starts, titel, t_max):
    """Server (senkrecht) über die Zeit (waagerecht): jeder Auftrag ein Rechteck über die Server, die er belegt. Darunter je Auftrag ein Strich für die Wartezeit."""
    fig = go.Figure()
    for name, zeilen, s, e in rows:
        farbe = C.FARBEN_AUFTRAG.get(name, "#888")
        for a, b in _gruppen(zeilen):
            fig.add_shape(type="rect", x0=s, x1=e, y0=a - 0.45, y1=b + 0.45, fillcolor=farbe, opacity=0.85, line=dict(color="white", width=1), layer="below")
        mitte = (min(zeilen) + max(zeilen)) / 2.0
        fig.add_annotation(x=(s + e) / 2.0, y=mitte, text=f"<b>{name}</b>", showarrow=False, font=dict(color="white", size=14))
    for i, name in enumerate(sorted(jobs)):
        a = jobs[name][0]
        y = -0.9 - 0.45 * i
        fig.add_trace(go.Scatter(x=[a, starts[name]], y=[y, y], mode="lines+markers", line=dict(color=C.FARBEN_AUFTRAG.get(name, "#888"), width=4),
                                 marker=dict(size=7), showlegend=False, hovertemplate=f"{name} wartet von %{{x:.1f}}<extra></extra>"))
        fig.add_annotation(x=0, xref="x", y=y, text=f"{name} wartet", showarrow=False, xanchor="right", font=dict(size=11))
    fig.add_trace(go.Scatter(x=[0, t_max], y=[-0.5, k - 0.5], mode="markers", marker=dict(opacity=0), showlegend=False, hoverinfo="skip"))
    fig.update_xaxes(title_text="Zeit", range=[-0.8, t_max + 0.2], dtick=1, zeroline=False)
    fig.update_yaxes(tickmode="array", tickvals=list(range(k)), ticktext=[f"Server {i + 1}" for i in range(k)], range=[-0.9 - 0.45 * len(jobs), k - 0.4],
                     autorange=False)
    fig.update_layout(title=dict(text=titel, font=dict(size=14)))
    return _base(fig, height=300 + 25 * k, legend=False)


def build_warten(zeilen):
    """Mittlere Wartezeit der kleinen und der großen Aufträge je Regel (logarithmische Achse)."""
    namen = [z["name"] for z in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=namen, y=[z["klein"] for z in zeilen], name="kleine Aufträge (1 Server)", marker_color=C.COLOR_KLEIN,
                         hovertemplate="%{x}: %{y:.2f}<extra>kleine</extra>"))
    fig.add_trace(go.Bar(x=namen, y=[z["gross"] for z in zeilen], name="große Aufträge (alle Server)", marker_color=C.COLOR_GROSS,
                         hovertemplate="%{x}: %{y:.2f}<extra>große</extra>"))
    fig.update_yaxes(title_text="mittlere Wartezeit (logarithmisch)", type="log")
    fig.update_layout(barmode="group")
    return _base(fig)


def build_verlauf(serien, kipp, leer):
    """Aufträge im System über die Zeit je Regel; die Marken `leer` (abgebaut) und `kipp` (wächst) sind eingezeichnet."""
    fig = go.Figure()
    t_max = 1.0
    for name, key, verlauf in serien:
        xs = [p[0] for p in verlauf]
        ys = [p[1] for p in verlauf]
        t_max = max(t_max, max(xs))
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name=name, line=dict(color=C.REGEL_FARBEN.get(key, "#444"), width=2.5),
                                 hovertemplate="Zeit %{x:.0f}: %{y} im System<extra>" + name + "</extra>"))
    fig.add_hline(y=kipp, line_dash="dot", line_color=C.COLOR_GRENZE, annotation_text="mehr als dies: wächst", annotation_position="top left")
    fig.add_hline(y=leer, line_dash="dot", line_color=C.COLOR_GRENZE, annotation_text="höchstens dies: abgebaut", annotation_position="bottom right")
    fig.update_xaxes(title_text="Zeit seit dem Ende der Störung", range=[0, t_max])
    fig.update_yaxes(title_text="Aufträge im System", range=[0, kipp * 1.1])
    return _base(fig)


def build_angaben(namen, werte, gewaehlt, fcfs, grenze):
    """Auslastung bei Dauerrückstand je Art der Zeitangabe; waagerecht: „der Reihe nach“ (gemessen) und die exakte Grenze."""
    farben = [C.COLOR_LINIE if n == gewaehlt else "rgba(76,120,168,0.55)" for n in namen]
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=farben, hovertemplate="%{x}: %{y:.3f}<extra></extra>"))
    if fcfs is not None:
        fig.add_hline(y=fcfs, line_dash="dash", line_color=C.COLOR_GROSS, annotation_text=f"der Reihe nach (gemessen) {fcfs:.3f}", annotation_position="top left")
    if grenze is not None:
        fig.add_hline(y=grenze, line_dash="dot", line_color=C.COLOR_GRENZE, annotation_text=f"exakte Grenze {grenze:.3f}", annotation_position="bottom left")
    fig.update_yaxes(title_text="Auslastung bei Dauerrückstand", range=[0, 1.05])
    fig.update_xaxes(tickangle=-25)
    return _base(fig, legend=False)


def build_grenze(kurven, marker=None):
    """Exakte Grenze von „der Reihe nach“ über die Zahl der Server, je Anteil der großen Aufträge an der Server-Zeit eine Kurve."""
    fig = go.Figure()
    for name, ks, ws in kurven:
        fig.add_trace(go.Scatter(x=ks, y=ws, mode="lines+markers", name=name, hovertemplate="k = %{x}: %{y:.1%}<extra>" + name + "</extra>"))
    if marker is not None:
        fig.add_trace(go.Scatter(x=[marker[0]], y=[marker[1]], mode="markers", marker=dict(size=14, color="black", symbol="diamond"), name="gewählt",
                                 hovertemplate="k = %{x}: %{y:.1%}<extra>gewählt</extra>"))
    fig.update_xaxes(title_text="Server k")
    fig.update_yaxes(title_text="höchste Last", tickformat=".0%", range=[0, 1.02])
    return _base(fig)


def build_packbar(k, ss, ws, gewaehlt=None):
    """Brauchen alle Aufträge gleich viele Server s: höchste Last floor(k/s)·s/k."""
    farben = [C.COLOR_LINIE if s == gewaehlt else "rgba(76,120,168,0.55)" for s in ss]
    fig = go.Figure(go.Bar(x=[str(s) for s in ss], y=ws, marker_color=farben, hovertemplate="je Auftrag %{x} von " + str(k) + " Servern: %{y:.1%}<extra></extra>"))
    fig.update_xaxes(title_text=f"Server je Auftrag (von {k})", type="category")
    fig.update_yaxes(title_text="höchste Last", tickformat=".0%", range=[0, 1.02])
    return _base(fig, legend=False)
