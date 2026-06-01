"""Forecasting Dashboard — near-term metric projection with confidence band."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from lib import ACCENT, ACCENT2, filter_sidebar, get_campaigns_df, page_setup
from src.analytics import forecast_series

page_setup("Forecasting", "🔮")
st.markdown('<div class="hero">Forecasting Dashboard</div>', unsafe_allow_html=True)

df = filter_sidebar(get_campaigns_df())
if df.empty:
    st.warning("No data available.")
    st.stop()

c1, c2 = st.columns(2)
metric = c1.selectbox("Metric", ["conversions", "ctr", "cpc", "budget", "likes"])
periods = c2.slider("Forecast horizon (steps)", 5, 60, 21)

# Build a pseudo time series by ordering records and smoothing into daily buckets.
series = df[metric].rolling(window=5, min_periods=1).mean().tolist()
fc = forecast_series(series, periods=periods)

hist_x = list(range(len(fc.history)))
fut_x = list(range(len(fc.history), len(fc.history) + len(fc.forecast)))

fig = go.Figure()
fig.add_trace(go.Scatter(x=hist_x, y=fc.history, name="History", line=dict(color=ACCENT)))
fig.add_trace(go.Scatter(x=fut_x, y=fc.forecast, name="Forecast",
                         line=dict(color=ACCENT2, dash="dash")))
fig.add_trace(go.Scatter(
    x=fut_x + fut_x[::-1], y=fc.upper + fc.lower[::-1],
    fill="toself", fillcolor="rgba(34,211,238,0.15)",
    line=dict(color="rgba(0,0,0,0)"), name="95% band", hoverinfo="skip",
))
fig.update_layout(title=f"{metric.upper()} forecast ({fc.method})", transition_duration=500)
st.plotly_chart(fig, use_container_width=True)

m = st.columns(3)
m[0].metric("Method", fc.method)
m[1].metric("Next-step", f"{fc.forecast[0]:.3f}")
m[2].metric("Horizon mean", f"{np.mean(fc.forecast):.3f}")
st.caption("Uses Holt-Winters when statsmodels is installed, else a linear+seasonal model.")
