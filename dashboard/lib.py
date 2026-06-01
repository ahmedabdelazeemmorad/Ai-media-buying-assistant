"""Shared dashboard library: data access, theming and chart helpers.

Every Streamlit page imports from here so the look-and-feel, data loading and
caching are consistent. The dashboard runs **in-process** (loading models and
reading the database directly) so it works without the API running; set
``API_URL`` and use the API routers for a fully decoupled production setup.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# Make the project root importable when run via `streamlit run`.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import settings  # noqa: E402

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------
ACCENT = "#6366f1"
ACCENT2 = "#22d3ee"
GOOD = "#22c55e"
WARN = "#f59e0b"
BAD = "#ef4444"
SEQ = ["#6366f1", "#22d3ee", "#a855f7", "#22c55e", "#f59e0b", "#ef4444", "#ec4899", "#14b8a6"]

# Register a dark Plotly template used by all charts.
pio.templates["mb_dark"] = go.layout.Template(
    layout=dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e5e9f0", family="Inter, sans-serif"),
        colorway=SEQ,
        margin=dict(t=50, b=30, l=30, r=20),
        xaxis=dict(gridcolor="#1f2940", zerolinecolor="#1f2940"),
        yaxis=dict(gridcolor="#1f2940", zerolinecolor="#1f2940"),
    )
)
pio.templates.default = "mb_dark"

_CSS = """
<style>
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 2rem;}
.kpi-card {
  background: linear-gradient(145deg, #141d33 0%, #0e1526 100%);
  border: 1px solid #1f2940; border-radius: 16px; padding: 18px 20px;
  box-shadow: 0 6px 18px rgba(0,0,0,0.35);
}
.kpi-label {color:#93a1c0; font-size:0.8rem; letter-spacing:.04em; text-transform:uppercase;}
.kpi-value {color:#e5e9f0; font-size:1.8rem; font-weight:700; margin-top:4px;}
.kpi-delta-up {color:#22c55e; font-size:0.85rem;}
.kpi-delta-down {color:#ef4444; font-size:0.85rem;}
.badge {padding:3px 10px; border-radius:999px; font-size:0.75rem; font-weight:600;}
.hero {background:linear-gradient(120deg,#6366f1 0%, #22d3ee 100%);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
  font-size:2.1rem; font-weight:800;}
</style>
"""


def page_setup(title: str, icon: str = "📊") -> None:
    """Standard page config + global CSS + sidebar branding."""
    st.set_page_config(page_title=f"{title} · Media Buying AI", page_icon=icon, layout="wide")
    st.markdown(_CSS, unsafe_allow_html=True)
    with st.sidebar:
        st.markdown("### 🚀 Media Buying AI")
        st.caption("Enterprise campaign intelligence")
        st.divider()


def kpi_card(label: str, value: str, delta: str | None = None, up: bool = True) -> str:
    """Return HTML for a SaaS-style KPI card."""
    delta_html = ""
    if delta is not None:
        cls = "kpi-delta-up" if up else "kpi-delta-down"
        arrow = "▲" if up else "▼"
        delta_html = f'<div class="{cls}">{arrow} {delta}</div>'
    return (
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>{delta_html}</div>'
    )


def rating_badge(rating: str) -> str:
    colors = {"Excellent": GOOD, "Good": "#84cc16", "Average": WARN, "Weak": BAD}
    c = colors.get(rating, ACCENT)
    return f'<span class="badge" style="background:{c}22;color:{c};border:1px solid {c}">{rating}</span>'


# ---------------------------------------------------------------------------
# Data / model access (cached)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading models & data…")
def bootstrap() -> dict:
    """Ensure models are trained and the DB has data; return shared services."""
    from src.db.base import init_db, session_scope
    from src.db.repository import count_campaign_records
    from src.service import MediaBuyingService

    init_db()
    with session_scope() as s:
        n = count_campaign_records(s)
    if n == 0:
        from src.etl import ETLPipeline

        ETLPipeline().run(limit=400, auto_train=False)

    service = MediaBuyingService()
    try:
        service.load()
    except Exception:  # noqa: BLE001 - train on first run if no artifacts
        from src.training.auto_train import retrain_from_db

        retrain_from_db()
        service.load()

    from src.llm import LLMEngine

    return {"service": service, "llm": LLMEngine()}


@st.cache_data(ttl=120, show_spinner=False)
def get_campaigns_df() -> pd.DataFrame:
    """Load the campaign records from the database (cached 2 min)."""
    from src.db.base import session_scope
    from src.db.repository import load_campaign_dataframe

    with session_scope() as s:
        return load_campaign_dataframe(s)


def get_service():
    return bootstrap()["service"]


def get_llm():
    return bootstrap()["llm"]


def export_buttons(df: pd.DataFrame, label: str = "campaigns") -> None:
    """Render Excel + CSV download buttons for a DataFrame."""
    from src.export import dataframe_to_excel

    content, media, ext = dataframe_to_excel(df, sheet_name=label[:31])
    c1, c2 = st.columns(2)
    c1.download_button(
        f"⬇️ Export {label} ({ext.upper()})", content,
        file_name=f"{label}.{ext}", mime=media, use_container_width=True,
    )
    c2.download_button(
        "⬇️ Export CSV", df.to_csv(index=False).encode(),
        file_name=f"{label}.csv", mime="text/csv", use_container_width=True,
    )


def filter_sidebar(df: pd.DataFrame) -> pd.DataFrame:
    """Render interactive filters in the sidebar and return the filtered df."""
    if df.empty:
        return df
    with st.sidebar:
        st.markdown("#### 🔎 Filters")
        platforms = st.multiselect("Platform", sorted(df["platform"].unique()))
        industries = st.multiselect("Industry", sorted(df["industry"].unique()))
        locations = st.multiselect("Location", sorted(df["location"].unique()))
    out = df
    if platforms:
        out = out[out["platform"].isin(platforms)]
    if industries:
        out = out[out["industry"].isin(industries)]
    if locations:
        out = out[out["location"].isin(locations)]
    return out


def animated_bar(df: pd.DataFrame, x: str, y: str, title: str, color: str | None = None) -> go.Figure:
    """A bar chart with entrance animation."""
    fig = px.bar(df, x=x, y=y, title=title, color=color or x)
    fig.update_traces(marker_line_width=0)
    fig.update_layout(transition_duration=600, showlegend=False)
    return fig
