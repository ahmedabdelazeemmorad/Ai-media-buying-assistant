"""Campaign Comparison Dashboard — rank and compare multiple briefs side by side."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lib import export_buttons, get_service, page_setup, rating_badge
from src.data.schema import (AD_TYPES, DAYS, GENDERS, INDUSTRIES, LOCATIONS,
                             OBJECTIVES, PLATFORMS)
from src.ranking import CampaignRankingEngine
from src.ranking.engine import RankingObjective

page_setup("Campaign Comparison", "⚖️")
st.markdown('<div class="hero">Campaign Comparison Dashboard</div>', unsafe_allow_html=True)

n = st.number_input("Campaigns to compare", 2, 6, 3)
objective_metric = st.selectbox(
    "Rank by", ["score", "ctr", "low_cpc", "conversions", "engagement"]
)

campaigns = []
cols = st.columns(int(n))
for i, col in enumerate(cols):
    with col:
        st.markdown(f"**Campaign {chr(65+i)}**")
        campaigns.append(dict(
            platform=st.selectbox("Platform", PLATFORMS, key=f"p{i}", index=i % len(PLATFORMS)),
            objective=st.selectbox("Objective", OBJECTIVES, key=f"o{i}"),
            ad_type=st.selectbox("Ad Type", AD_TYPES, key=f"a{i}", index=i % len(AD_TYPES)),
            industry=st.selectbox("Industry", INDUSTRIES, key=f"i{i}"),
            location=st.selectbox("Location", LOCATIONS, key=f"l{i}"),
            gender=st.selectbox("Gender", GENDERS, key=f"g{i}", index=2),
            budget=st.number_input("Budget", 1.0, value=500.0, step=50.0, key=f"b{i}"),
            audience_age=st.slider("Age", 13, 90, 28, key=f"ag{i}"),
            day=st.selectbox("Day", DAYS, key=f"d{i}", index=5),
            hour=st.slider("Hour", 0, 23, 20, key=f"h{i}"),
        ))

if st.button("Compare & Rank", type="primary", use_container_width=True):
    engine = CampaignRankingEngine(get_service())
    ranked = engine.rank(campaigns, objective=RankingObjective(objective_metric))

    rows = []
    for r in ranked:
        rows.append({"rank": r.rank, "platform": r.campaign["platform"],
                     "ad_type": r.campaign["ad_type"], "score": r.score, "rating": r.rating,
                     "ctr": r.ctr, "cpc": r.cpc, "conversions": r.conversions,
                     "engagement": r.engagement_total})
    res = pd.DataFrame(rows)

    winner = ranked[0]
    st.success(f"🏆 Winner: **{winner.campaign['platform']} / {winner.campaign['ad_type']}** "
               f"— score {winner.score}")
    st.markdown("Rating: " + rating_badge(winner.rating), unsafe_allow_html=True)

    # Radar comparison (normalised metrics).
    metrics = ["score", "ctr", "cpc", "conversions", "engagement"]
    norm = res.copy()
    for m in metrics:
        col = norm[m].astype(float)
        if m == "cpc":  # lower is better -> invert
            col = col.max() - col
        rng = col.max() - col.min() or 1
        norm[m] = (col - col.min()) / rng
    fig = go.Figure()
    for _, row in norm.iterrows():
        fig.add_trace(go.Scatterpolar(
            r=[row[m] for m in metrics], theta=metrics, fill="toself",
            name=f"#{int(row['rank'])} {row['platform']}"))
    fig.update_layout(title="Normalised metric comparison", height=480)
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(res, use_container_width=True)
    export_buttons(res, "comparison")
