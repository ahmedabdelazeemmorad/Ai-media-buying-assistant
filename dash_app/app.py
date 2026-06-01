"""Plotly Dash analytics app (alternative to the Streamlit MVP).

A lightweight, dark-themed executive dashboard built with Dash + Plotly. Reads
the same campaign database and analytics functions as everything else. Run with::

    python dash_app/app.py     # http://localhost:8050

Requires the optional ``dash`` dependency (``pip install dash``).
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import plotly.express as px  # noqa: E402

from src.analytics import executive_kpis, geo_performance  # noqa: E402
from src.db.base import session_scope  # noqa: E402
from src.db.repository import load_campaign_dataframe  # noqa: E402

DARK = {"backgroundColor": "#0b1020", "color": "#e5e9f0",
        "fontFamily": "Inter, sans-serif", "padding": "24px"}
CARD = {"background": "#121a2e", "borderRadius": "16px", "padding": "18px",
        "border": "1px solid #1f2940", "flex": "1", "margin": "8px"}


def _load_df():
    with session_scope() as s:
        return load_campaign_dataframe(s)


def _figure(df, kind):
    px.defaults.template = "plotly_dark"
    if kind == "platform":
        d = df.groupby("platform", as_index=False)["conversions"].sum()
        return px.bar(d, x="platform", y="conversions", color="platform",
                      title="Conversions by Platform")
    geo = geo_performance(df)
    return px.choropleth(geo, locations="iso3", color="conversions",
                         hover_name="location", color_continuous_scale="Turbo",
                         title="Conversions by Country")


def build_app():
    from dash import Dash, dcc, html

    app = Dash(__name__, title="Media Buying AI — Dash")
    df = _load_df()
    k = executive_kpis(df)

    def kpi(label, value):
        return html.Div([
            html.Div(label, style={"color": "#93a1c0", "fontSize": "12px"}),
            html.Div(value, style={"fontSize": "26px", "fontWeight": "700"}),
        ], style=CARD)

    app.layout = html.Div(style=DARK, children=[
        html.H1("🚀 AI Media Buying — Executive Dashboard"),
        html.Div(style={"display": "flex"}, children=[
            kpi("Campaigns", f"{k.total_campaigns:,}"),
            kpi("Spend", f"${k.total_spend:,.0f}"),
            kpi("Avg CTR", f"{k.avg_ctr:.2%}"),
            kpi("Avg CPC", f"${k.avg_cpc:.2f}"),
            kpi("Conversions", f"{k.total_conversions:,}"),
        ]),
        dcc.Graph(figure=_figure(df, "platform")),
        dcc.Graph(figure=_figure(df, "geo")),
    ])
    return app


if __name__ == "__main__":
    build_app().run(debug=True, port=8050)
