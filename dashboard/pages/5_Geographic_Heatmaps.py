"""Geographic Performance Heatmaps."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from lib import export_buttons, filter_sidebar, get_campaigns_df, page_setup
from src.analytics import geo_performance

page_setup("Geographic Heatmaps", "🗺️")
st.markdown('<div class="hero">Geographic Performance Heatmaps</div>', unsafe_allow_html=True)

df = filter_sidebar(get_campaigns_df())
if df.empty:
    st.warning("No data available.")
    st.stop()

geo = geo_performance(df)
metric = st.selectbox(
    "Metric", ["conversions", "spend", "avg_ctr", "avg_cpc", "total_engagement", "campaigns"]
)

fig = px.choropleth(
    geo, locations="iso3", color=metric, hover_name="location",
    color_continuous_scale="Turbo", title=f"{metric.upper()} by Country",
)
fig.update_geos(bgcolor="rgba(0,0,0,0)", showframe=False, showcoastlines=False,
                landcolor="#16203a")
fig.update_layout(height=520)
st.plotly_chart(fig, use_container_width=True)

c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(
        px.bar(geo.sort_values(metric, ascending=False), x="location", y=metric,
               color="location", title=f"{metric.upper()} ranking").update_layout(showlegend=False),
        use_container_width=True,
    )
with c2:
    st.dataframe(geo, use_container_width=True)

export_buttons(geo, "geo_performance")
