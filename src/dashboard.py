import os
import sys

sys.path.insert(0, ".")
import dash
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import callback, dash_table, dcc, html
from dash.dependencies import Input, Output

from src import pricing
from src.database import read_sql
from src.geo.engine import haversine

app = dash.Dash(
    __name__,
    title="EnRuta | Logistica colaborativa rural",
    suppress_callback_exceptions=True,
    assets_folder=os.path.join(os.path.dirname(__file__), "..", "assets"),
)

# -- Theme -----------------------------------------------------------------
COLORS = {
    "primary": "#2d5a3d",
    "primary_dark": "#1e3f2b",
    "sage": "#5f8a6b",
    "accent": "#7bc67b",
    "blue": "#3d7a8c",
    "orange": "#c97a3a",
    "text": "#1f2d26",
    "muted": "#5f7267",
    "grid": "rgba(45,90,61,0.08)",
}
CHART_SEQ = ["#2d5a3d", "#5f8a6b", "#7bc67b", "#3d7a8c", "#c97a3a", "#8b6b4a", "#6a8d73"]


def apply_theme(fig, height=380):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(247,250,247,0.5)",
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", color=COLORS["text"], size=12),
        title=dict(font=dict(size=15, color=COLORS["primary_dark"], family="Inter, Segoe UI, system-ui, sans-serif"), x=0, xanchor="left", pad=dict(b=8)),
        margin=dict(l=40, r=20, t=56, b=40),
        height=height,
        legend=dict(bgcolor="rgba(255,255,255,0.7)", bordercolor="rgba(45,90,61,0.1)", borderwidth=1, font=dict(size=11)),
        colorway=CHART_SEQ,
        hoverlabel=dict(bgcolor="#fff", bordercolor="rgba(45,90,61,0.2)", font=dict(size=12, color=COLORS["text"])),
    )
    fig.update_xaxes(gridcolor=COLORS["grid"], linecolor="rgba(45,90,61,0.12)", zerolinecolor=COLORS["grid"], tickfont=dict(size=11, color=COLORS["muted"]))
    fig.update_yaxes(gridcolor=COLORS["grid"], linecolor="rgba(45,90,61,0.12)", zerolinecolor=COLORS["grid"], tickfont=dict(size=11, color=COLORS["muted"]))
    return fig


# -- Components ------------------------------------------------------------
def kpi_card(label, value, color=COLORS["text"], unit=""):
    return html.Div([
        html.Div(value, className="kpi-value", style={"color": color}),
        html.Div(label, className="kpi-label"),
        html.Div(unit, className="kpi-unit") if unit else html.Div("", className="kpi-unit"),
    ], className="kpi-card", style={"--kpi-color": color})


def load_all():
    prods = read_sql("SELECT * FROM productores")
    trans = read_sql("SELECT * FROM transportistas")
    ofertas = read_sql("SELECT * FROM ofertas WHERE activa=1")
    demandas = read_sql("SELECT * FROM demandas WHERE activa=1")
    matches = read_sql("""
        SELECT m.*, o.origen_localidad, o.destino_localidad, o.origen_lat, o.origen_lon,
               o.destino_lat, o.destino_lon, d.kg, d.producto, d.urgente
        FROM matches m
        JOIN ofertas o ON m.oferta_id = o.id
        JOIN demandas d ON m.demanda_id = d.id
        ORDER BY m.score DESC
    """)
    provs = read_sql("SELECT * FROM provincias")
    reportes = read_sql("SELECT * FROM reportes_climaticos ORDER BY id DESC LIMIT 20")
    return prods, trans, ofertas, demandas, matches, provs, reportes


def build_mapa(prods, trans, ofertas, demandas, matches, show_prods=True, show_trans=True, show_rutas=True):
    fig = go.Figure()

    if show_prods and not prods.empty:
        fig.add_trace(go.Scattermapbox(
            lat=prods["lat"], lon=prods["lon"],
            mode="markers",
            marker=dict(size=6, color=COLORS["blue"], opacity=0.65),
            text=prods["nombre"],
            name="Productores",
            hovertemplate="<b>%{text}</b><br>%{customdata}<extra>Productor</extra>",
            customdata=prods["tipo"],
        ))

    if show_trans and not trans.empty:
        fig.add_trace(go.Scattermapbox(
            lat=trans["lat"], lon=trans["lon"],
            mode="markers",
            marker=dict(size=7, color=COLORS["primary"], opacity=0.75),
            text=trans["nombre"],
            name="Transportistas",
            hovertemplate="<b>%{text}</b><br>Cap: %{customdata} kg<extra>Transportista</extra>",
            customdata=trans["capacidad_kg"],
        ))

    if show_rutas:
        for _, of in ofertas.head(150).iterrows():
            fig.add_trace(go.Scattermapbox(
                lat=[of["origen_lat"], of["destino_lat"]],
                lon=[of["origen_lon"], of["destino_lon"]],
                mode="lines", line=dict(width=1, color=COLORS["sage"]),
                opacity=0.22, showlegend=False, hoverinfo="skip",
            ))
        for _, de in demandas.head(150).iterrows():
            fig.add_trace(go.Scattermapbox(
                lat=[de["origen_lat"], de["destino_lat"]],
                lon=[de["origen_lon"], de["destino_lon"]],
                mode="lines", line=dict(width=1, color=COLORS["blue"]),
                opacity=0.22, showlegend=False, hoverinfo="skip",
            ))

    if not matches.empty:
        mejores = matches.nsmallest(20, "ahorro_estimado")
        for i, (_, m) in enumerate(mejores.iterrows()):
            fig.add_trace(go.Scattermapbox(
                lat=[m["origen_lat"], m["destino_lat"]],
                lon=[m["origen_lon"], m["destino_lon"]],
                mode="lines+markers",
                line=dict(width=3, color=COLORS["orange"]),
                marker=dict(size=5, color=COLORS["orange"]),
                name="Mejores matches" if i == 0 else None,
                showlegend=(i == 0),
                hovertemplate=f"<b>{m['origen_localidad']} &rarr; {m['destino_localidad']}</b><br>Score: {m['score']:.0f}<br>Desvio: {m['ahorro_estimado']:.1f} km<extra>Match</extra>",
            ))

    fig.update_layout(
        mapbox=dict(style="open-street-map", center=dict(lat=40.0, lon=-3.5), zoom=5.3),
        margin=dict(l=0, r=0, t=0, b=0), height=560,
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", color=COLORS["text"]),
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01, bgcolor="rgba(255,255,255,0.88)", bordercolor="rgba(45,90,61,0.15)", borderwidth=1, font=dict(size=11)),
        hoverlabel=dict(bgcolor="#fff", bordercolor="rgba(45,90,61,0.2)", font=dict(size=12)),
    )
    return fig


def calc_pricing_matches(matches):
    total_ahorro_eur = 0
    total_co2 = matches["co2_evitado_kg"].sum() if not matches.empty else 0
    for _, m in matches.iterrows():
        km_ruta = haversine(m["origen_lat"], m["origen_lon"], m["destino_lat"], m["destino_lon"]) * 1.3
        p = pricing.calcular_ahorro(float(m.get("kg", 0) or 0), km_ruta, float(m.get("ahorro_estimado", 0) or 0))
        total_ahorro_eur += p["ahorro_eur"]
    return round(total_ahorro_eur, 0), round(total_co2, 0)


# -- Layout ----------------------------------------------------------------
app.layout = html.Div([
    html.Div(id="kpi-bar"),
    html.Div([
        dcc.Tabs(id="tabs", value="mapa", className="enruta-tabs", parent_className="enruta-tabs", children=[
            dcc.Tab(label="Mapa", value="mapa", className="tab", selected_className="tab--selected"),
            dcc.Tab(label="Analytics", value="analytics", className="tab", selected_className="tab--selected"),
            dcc.Tab(label="Matches", value="matches", className="tab", selected_className="tab--selected"),
            dcc.Tab(label="Rutas", value="rutas", className="tab", selected_className="tab--selected"),
        ]),
        html.Div(id="tabs-output", className="tab-body"),
    ], className="enruta-tabs-container"),
    dcc.Interval(id="refresh", interval=30000, n_intervals=0),
], className="enruta-app")


# -- Callbacks -------------------------------------------------------------
@callback(
    Output("kpi-bar", "children"),
    Input("refresh", "n_intervals"),
)
def update_dashboard(_):
    prods, trans, ofertas, demandas, matches, _provs, _reportes = load_all()
    ahorro, co2 = calc_pricing_matches(matches)

    return html.Div([
        html.Div([
            html.Div([
                html.Div("ER", className="enruta-logo"),
                html.Div([
                    html.H1("EnRuta", className="enruta-title"),
                    html.P("Logistica colaborativa rural · optimizacion de rutas y retorno", className="enruta-subtitle"),
                ]),
            ], style={"display": "flex", "alignItems": "center", "gap": "14px"}),
            html.Span("Dashboard operativo", className="enruta-badge"),
        ], className="enruta-brand"),
        html.Div([
            kpi_card("Productores", f"{len(prods):,}".replace(",", "."), COLORS["text"]),
            kpi_card("Transportistas", f"{len(trans):,}".replace(",", "."), COLORS["text"]),
            kpi_card("Ofertas", f"{len(ofertas):,}".replace(",", "."), COLORS["sage"]),
            kpi_card("Demandas", f"{len(demandas):,}".replace(",", "."), COLORS["blue"]),
            kpi_card("Matches", f"{len(matches):,}".replace(",", "."), COLORS["orange"]),
            kpi_card("Ahorro total", f"{ahorro:,.0f}".replace(",", "."), COLORS["primary"], "EUR"),
            kpi_card("CO2 evitado", f"{co2:,.0f}".replace(",", "."), COLORS["sage"], "kg"),
        ], className="kpi-grid"),
    ], className="enruta-header")


@callback(
    Output("tabs-output", "children"),
    [Input("tabs", "value"),
     Input("refresh", "n_intervals")],
)
def render_tab(tab, _):
    prods, trans, ofertas, demandas, matches, provs, _reportes = load_all()

    if tab == "mapa":
        fig = build_mapa(prods, trans, ofertas, demandas, matches)
        return html.Div([
            html.Div([
                html.Span("Capas visibles", className="controls-label"),
                dcc.Checklist(id="capas", options=[
                    {"label": "Productores", "value": "prods"},
                    {"label": "Transportistas", "value": "trans"},
                    {"label": "Rutas", "value": "rutas"},
                ], value=["prods", "trans", "rutas"], inline=True, className="enruta-checklist"),
            ], className="controls-bar"),
            html.Div([
                dcc.Graph(id="mapa-fig", figure=fig, style={"height": "560px"}, config={"displayModeBar": False, "scrollZoom": True}),
            ], className="map-container"),
        ])

    if tab == "analytics":
        prods_por_prov = prods.groupby("provincia_id").size().reset_index(name="count")
        prods_por_prov = prods_por_prov.merge(provs[["id", "nombre"]], left_on="provincia_id", right_on="id", how="left")
        trans_por_prov = trans.groupby("provincia_id").size().reset_index(name="count")
        trans_por_prov = trans_por_prov.merge(provs[["id", "nombre"]], left_on="provincia_id", right_on="id", how="left")

        fig_prods = px.bar(prods_por_prov.sort_values("count", ascending=False).head(15),
                           x="nombre", y="count", title="Productores por provincia",
                           color_discrete_sequence=[COLORS["blue"]])
        apply_theme(fig_prods).update_layout(xaxis_title="", yaxis_title="Productores")

        fig_trans = px.bar(trans_por_prov.sort_values("count", ascending=False).head(15),
                           x="nombre", y="count", title="Transportistas por provincia",
                           color_discrete_sequence=[COLORS["primary"]])
        apply_theme(fig_trans).update_layout(xaxis_title="", yaxis_title="Transportistas")

        fig_tipos = px.pie(prods, names="tipo", title="Tipo de productor", hole=0.45,
                           color_discrete_sequence=CHART_SEQ)
        apply_theme(fig_tipos).update_layout(legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5), margin=dict(l=20, r=20, t=56, b=40))

        fig_scores = px.histogram(matches, x="score", nbins=20, title="Distribucion de scores de matching",
                                  color_discrete_sequence=[COLORS["orange"]])
        apply_theme(fig_scores).update_layout(xaxis_title="Score", yaxis_title="Matches")

        return html.Div([
            html.Div([
                html.Div(dcc.Graph(id="fig-prods", figure=fig_prods, config={"displayModeBar": False}, style={"width": "100%"}), className="graph-card"),
                html.Div(dcc.Graph(id="fig-trans", figure=fig_trans, config={"displayModeBar": False}, style={"width": "100%"}), className="graph-card"),
            ], className="graphs-row graphs-row-2"),
            html.Div([
                html.Div(dcc.Graph(id="fig-tipos", figure=fig_tipos, config={"displayModeBar": False}, style={"width": "100%"}), className="graph-card"),
                html.Div(dcc.Graph(id="fig-scores", figure=fig_scores, config={"displayModeBar": False}, style={"width": "100%"}), className="graph-card"),
            ], className="graphs-row graphs-row-3-2"),
        ])

    if tab == "matches":
        match_rows = []
        total_ahorro_eur = 0.0
        for _, m in matches.iterrows():
            km_ruta = haversine(m["origen_lat"], m["origen_lon"], m["destino_lat"], m["destino_lon"]) * 1.3
            kg = float(m.get("kg", 0) or 0)
            extra = float(m.get("ahorro_estimado", 0) or 0)
            p = pricing.calcular_ahorro(kg, km_ruta, extra)
            total_ahorro_eur += p["ahorro_eur"]
            match_rows.append({
                "id": m["id"],
                "ruta": f"{m['origen_localidad'][:12]} -> {m['destino_localidad'][:12]}",
                "producto": str(m.get("producto", "-"))[:18],
                "score": round(m["score"], 0),
                "kg": kg,
                "trad_eur": p["coste_tradicional_eur"],
                "enruta_eur": p["coste_enruta_eur"],
                "ahorro_eur": p["ahorro_eur"],
                "ingreso_tpte": p["ingreso_transportista_eur"],
                "co2_kg": round(m["co2_evitado_kg"], 2),
                "desvio_km": round(extra, 1),
            })
        df = pd.DataFrame(match_rows)
        ahorro = round(total_ahorro_eur, 0)
        co2 = round(matches["co2_evitado_kg"].sum(), 0) if not matches.empty else 0

        return html.Div([
            html.Div([
                html.H3(f"{len(df)} matches activos", className="section-title"),
                html.Span(f"{ahorro:,.0f} EUR ahorro estimado · {co2:,.0f} kg CO2 evitado".replace(",", "."), className="section-meta"),
            ], className="section-header"),
            dash_table.DataTable(
                columns=[
                    {"name": "Ruta", "id": "ruta"},
                    {"name": "Producto", "id": "producto"},
                    {"name": "Score", "id": "score", "type": "numeric"},
                    {"name": "Kg", "id": "kg", "type": "numeric", "format": {"specifier": ".0f"}},
                    {"name": "Trad EUR", "id": "trad_eur", "type": "numeric", "format": {"specifier": ".2f"}},
                    {"name": "EnRuta EUR", "id": "enruta_eur", "type": "numeric", "format": {"specifier": ".2f"}},
                    {"name": "Ahorro EUR", "id": "ahorro_eur", "type": "numeric", "format": {"specifier": ".2f"}},
                    {"name": "Ingr. Tpte", "id": "ingreso_tpte", "type": "numeric", "format": {"specifier": ".2f"}},
                    {"name": "CO2 kg", "id": "co2_kg", "type": "numeric", "format": {"specifier": ".2f"}},
                    {"name": "Desvio km", "id": "desvio_km", "type": "numeric", "format": {"specifier": ".1f"}},
                ],
                data=df.to_dict("records") if not df.empty else [],
                sort_action="native", filter_action="native",
                page_size=15,
                style_table={"overflowX": "auto", "width": "100%"},
                style_cell={"fontFamily": "Inter, Segoe UI, system-ui, sans-serif", "fontSize": "12px", "padding": "10px 8px", "textAlign": "right", "border": "none", "borderBottom": "1px solid rgba(45,90,61,0.07)"},
                style_header={"background": "linear-gradient(180deg,#f0f5f1,#e8efe9)", "color": "#1e3f2b", "fontWeight": "650", "fontSize": "11px", "textTransform": "uppercase", "letterSpacing": "0.04em", "borderBottom": "1px solid rgba(45,90,61,0.12)"},
                style_cell_conditional=[{"if": {"column_id": "ruta"}, "textAlign": "left", "fontWeight": "500"},
                                        {"if": {"column_id": "producto"}, "textAlign": "left"}],
                style_data_conditional=[
                    {"if": {"filter_query": "{ahorro_eur} > 1000"}, "backgroundColor": "rgba(123,198,123,0.12)"},
                    {"if": {"row_index": "odd"}, "backgroundColor": "rgba(247,250,247,0.5)"},
                ],
            ),
        ])

    if tab == "rutas":
        top_rutas = matches.groupby(["origen_localidad", "destino_localidad"]).agg(
            num_matches=("id", "count"),
            avg_score=("score", "mean"),
            total_co2=("co2_evitado_kg", "sum"),
        ).reset_index().sort_values("num_matches", ascending=False).head(20)

        fig_rutas = px.bar(top_rutas, x="num_matches", y="origen_localidad",
                           orientation="h", title="Rutas mas frecuentes",
                           color="avg_score", color_continuous_scale=["#dceee0", "#2d5a3d"],
                           labels={"num_matches": "Matches", "origen_localidad": "Origen", "avg_score": "Score medio"})
        apply_theme(fig_rutas, height=420).update_layout(yaxis={"categoryorder": "total ascending"}, xaxis_title="Matches", yaxis_title="")

        fig_co2 = px.bar(matches.nlargest(15, "co2_evitado_kg"),
                         x="co2_evitado_kg", y="origen_localidad",
                         orientation="h", title="Top 15 matches por CO2 evitado",
                         color="score", color_continuous_scale=["#e8f5e9", "#2d5a3d"],
                         labels={"co2_evitado_kg": "CO2 kg", "origen_localidad": "Origen", "score": "Score"})
        apply_theme(fig_co2, height=420).update_layout(yaxis={"categoryorder": "total ascending"}, xaxis_title="CO2 evitado (kg)", yaxis_title="")

        return html.Div([
            html.Div([
                html.Div(dcc.Graph(figure=fig_rutas, config={"displayModeBar": False}, style={"width": "100%"}), className="graph-card"),
                html.Div(dcc.Graph(figure=fig_co2, config={"displayModeBar": False}, style={"width": "100%"}), className="graph-card"),
            ], className="graphs-row graphs-row-2"),
        ])

    return html.Div("Selecciona una pestana", className="section-meta")


@callback(
    Output("mapa-fig", "figure"),
    [Input("capas", "value"),
     Input("refresh", "n_intervals")],
)
def update_mapa(capas, _):
    capas = capas or []
    prods, trans, ofertas, demandas, matches, _provs, _reportes = load_all()
    return build_mapa(prods, trans, ofertas, demandas, matches,
                      show_prods="prods" in capas,
                      show_trans="trans" in capas,
                      show_rutas="rutas" in capas)


if __name__ == "__main__":
    debug = os.getenv("ENRUTA_DASH_DEBUG", "").lower() == "true"
    port = int(os.getenv("ENRUTA_DASH_PORT", "8050"))
    print(f"[EnRuta] Dashboard en http://127.0.0.1:{port} (debug={debug})")
    app.run(debug=debug, host="127.0.0.1", port=port)
