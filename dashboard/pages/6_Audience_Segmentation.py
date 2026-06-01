"""Audience Segmentation Analysis (K-Means clustering)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import filter_sidebar, get_campaigns_df, page_setup
from src.analytics import segment_audiences

page_setup("Audience Segmentation", "🧩")
st.markdown('<div class="hero">Audience Segmentation Analysis</div>', unsafe_allow_html=True)

df = filter_sidebar(get_campaigns_df())
if df.empty:
    st.warning("No data available.")
    st.stop()

n = st.slider("Number of segments", 2, 8, 4)
result = segment_audiences(df, n_segments=n)
if result.n_segments == 0:
    st.warning("Not enough data to segment.")
    st.stop()

work = df.copy()
work["segment"] = [str(s) for s in result.labels]

c1, c2 = st.columns(2)
with c1:
    fig = px.scatter(work, x="audience_age", y="budget", color="segment",
                     size="conversions", title="Segments: Age vs Budget", opacity=0.75)
    st.plotly_chart(fig, use_container_width=True)
with c2:
    fig2 = px.scatter(work, x="cpc", y="ctr", color="segment",
                      title="Segments: CTR vs CPC", opacity=0.75)
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("Segment Profiles")
profiles = pd.DataFrame(result.profiles)
st.dataframe(profiles, use_container_width=True)

for p in result.profiles:
    st.markdown(
        f"**Segment {p['segment']}** ({p['size']} campaigns) · "
        f"avg age {p['avg_age']}, ${p['avg_budget']:.0f} budget, "
        f"CTR {p['avg_ctr']:.2%}, top platform **{p['top_platform']}**, "
        f"objective **{p['top_objective']}**."
    )
