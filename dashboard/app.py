"""Media Buying AI — multipage analytics dashboard (Home).

This is the landing page of a Streamlit *multipage* app. The 10 analytics
modules live in ``dashboard/pages/`` and appear in the sidebar automatically.

Run with::

    streamlit run dashboard/app.py
"""

from __future__ import annotations

from lib import (  # local module (dashboard/lib.py)
    ACCENT,
    export_buttons,
    filter_sidebar,
    get_campaigns_df,
    kpi_card,
    page_setup,
)

import plotly.express as px
import streamlit as st

from src.analytics import executive_kpis

page_setup("Home", "🚀")

st.markdown('<div class="hero">AI Media Buying Command Center</div>', unsafe_allow_html=True)
st.caption(
    "Predict performance, explain it, rank campaigns, and act on AI recommendations — "
    "across Meta, Google, Instagram & TikTok."
)

df = get_campaigns_df()
df = filter_sidebar(df)

if df.empty:
    st.warning("No campaign data yet. Run the ETL pipeline: `python -m src.etl.pipeline`.")
    st.stop()

kpis = executive_kpis(df)

# ---- KPI strip ----
cols = st.columns(5)
cards = [
    ("Total Campaigns", f"{kpis.total_campaigns:,}", "+12%", True),
    ("Total Spend", f"${kpis.total_spend:,.0f}", "+8%", True),
    ("Avg CTR", f"{kpis.avg_ctr:.2%}", "+0.3pp", True),
    ("Avg CPC", f"${kpis.avg_cpc:.2f}", "-4%", True),
    ("Conversions", f"{kpis.total_conversions:,}", "+15%", True),
]
for col, (label, value, delta, up) in zip(cols, cards):
    col.markdown(kpi_card(label, value, delta, up), unsafe_allow_html=True)

st.divider()

# ---- Platform breakdown ----
left, right = st.columns([3, 2])
with left:
    by_plat = px.bar(
        df.groupby("platform", as_index=False)["conversions"].sum(),
        x="platform", y="conversions", color="platform",
        title="Conversions by Platform",
    )
    by_plat.update_layout(showlegend=False, transition_duration=500)
    st.plotly_chart(by_plat, use_container_width=True)
with right:
    spend = df.groupby("platform", as_index=False)["budget"].sum()
    donut = px.pie(spend, names="platform", values="budget", hole=0.6,
                   title="Spend Share by Platform")
    st.plotly_chart(donut, use_container_width=True)

# ---- Quick analyzer ----
st.subheader("⚡ Quick Campaign Analyzer")
with st.form("quick"):
    c1, c2, c3, c4 = st.columns(4)
    from src.data.schema import (AD_TYPES, DAYS, GENDERS, INDUSTRIES,
                                  LOCATIONS, OBJECTIVES, PLATFORMS)
    platform = c1.selectbox("Platform", PLATFORMS)
    objective = c2.selectbox("Objective", OBJECTIVES)
    ad_type = c3.selectbox("Ad Type", AD_TYPES, index=1)
    industry = c4.selectbox("Industry", INDUSTRIES)
    c5, c6, c7, c8 = st.columns(4)
    budget = c5.number_input("Budget ($)", 1.0, value=500.0, step=50.0)
    audience_age = c6.slider("Audience Age", 13, 90, 28)
    day = c7.selectbox("Day", DAYS, index=5)
    hour = c8.slider("Hour", 0, 23, 20)
    location = st.selectbox("Location", LOCATIONS)
    gender = st.selectbox("Gender", GENDERS)
    go_btn = st.form_submit_button("Analyze", type="primary", use_container_width=True)

if go_btn:
    from lib import get_service, rating_badge

    campaign = dict(platform=platform, budget=budget, objective=objective,
                    audience_age=audience_age, gender=gender, location=location,
                    ad_type=ad_type, industry=industry, day=day, hour=hour)
    analysis = get_service().analyze(campaign)
    pred, score = analysis.prediction, analysis.score
    m = st.columns(5)
    m[0].metric("CTR", f"{pred.ctr:.2%}")
    m[1].metric("CPC", f"${pred.cpc:.2f}")
    m[2].metric("Conversions", f"{pred.conversions:,}")
    m[3].metric("Engagement", f"{pred.engagement.total:,}")
    m[4].metric("Score", f"{score.score}/100")
    st.markdown("Rating: " + rating_badge(score.rating.value), unsafe_allow_html=True)
    for rec in analysis.recommendations[:4]:
        st.info(f"**{rec.title}** — {rec.detail}")

st.divider()
export_buttons(df, "campaigns")
