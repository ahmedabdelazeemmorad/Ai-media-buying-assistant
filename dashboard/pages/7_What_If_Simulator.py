"""What-If Campaign Simulator — sweep features and watch metrics change."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import get_service, page_setup
from src.analytics import WhatIfSimulator
from src.data.schema import (AD_TYPES, DAYS, GENDERS, INDUSTRIES, LOCATIONS,
                             OBJECTIVES, PLATFORMS)

page_setup("What-If Simulator", "🎛️")
st.markdown('<div class="hero">What-If Campaign Simulator</div>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown("#### Base Campaign")
    platform = st.selectbox("Platform", PLATFORMS)
    objective = st.selectbox("Objective", OBJECTIVES, index=4)
    ad_type = st.selectbox("Ad Type", AD_TYPES, index=1)
    industry = st.selectbox("Industry", INDUSTRIES)
    location = st.selectbox("Location", LOCATIONS)
    gender = st.selectbox("Gender", GENDERS, index=2)
    audience_age = st.slider("Audience Age", 13, 90, 28)
    day = st.selectbox("Day", DAYS, index=5)

base = dict(platform=platform, budget=500.0, objective=objective, audience_age=audience_age,
            gender=gender, location=location, ad_type=ad_type, industry=industry,
            day=day, hour=20)

st.markdown("#### Sweep dimensions")
c1, c2 = st.columns(2)
sweep_budget = c1.multiselect("Budgets ($)", [50, 100, 250, 500, 1000, 2500, 5000],
                              default=[100, 500, 1000, 2500])
sweep_adtype = c2.multiselect("Ad Types", AD_TYPES, default=["Image", "Video"])
sweep_hour = st.multiselect("Hours", list(range(0, 24, 3)), default=[3, 12, 20])

grid = {}
if sweep_budget:
    grid["budget"] = [float(b) for b in sweep_budget]
if sweep_adtype:
    grid["ad_type"] = sweep_adtype
if sweep_hour:
    grid["hour"] = [int(h) for h in sweep_hour]

if st.button("Run Simulation", type="primary", use_container_width=True):
    sim = WhatIfSimulator(get_service())
    points = sim.simulate(base, grid)
    rows = []
    for p in points:
        row = {**p.overrides, "score": p.score, "rating": p.rating,
               "ctr": p.ctr, "cpc": p.cpc, "conversions": p.conversions,
               "engagement": p.engagement_total}
        rows.append(row)
    res = pd.DataFrame(rows).sort_values("score", ascending=False)
    st.success(f"Simulated {len(res)} scenarios. Best score: {res.iloc[0]['score']}")

    x = "budget" if "budget" in grid else list(grid)[0]
    color = "ad_type" if "ad_type" in grid else None
    fig = px.line(res.sort_values(x), x=x, y="score", color=color, markers=True,
                  title="Score vs " + x)
    fig.update_layout(transition_duration=500)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(res, use_container_width=True)
else:
    st.info("Pick sweep dimensions and click **Run Simulation**.")
