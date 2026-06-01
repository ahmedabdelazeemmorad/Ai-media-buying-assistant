"""AI Insights Panel — LLM/template narrative analysis of a campaign."""

from __future__ import annotations

import streamlit as st

from lib import get_llm, get_service, page_setup, rating_badge
from src.data.schema import (AD_TYPES, DAYS, GENDERS, INDUSTRIES, LOCATIONS,
                             OBJECTIVES, PLATFORMS)
from src.explain import ModelExplainer

page_setup("AI Insights", "🤖")
st.markdown('<div class="hero">AI Insights Panel</div>', unsafe_allow_html=True)

llm = get_llm()
st.caption(
    ("🟢 GPT-powered insights active" if llm.is_live
     else "🟡 Offline template engine (set OPENAI_API_KEY for GPT insights)")
)

with st.sidebar:
    st.markdown("#### Campaign")
    platform = st.selectbox("Platform", PLATFORMS)
    objective = st.selectbox("Objective", OBJECTIVES, index=4)
    ad_type = st.selectbox("Ad Type", AD_TYPES, index=1)
    industry = st.selectbox("Industry", INDUSTRIES)
    location = st.selectbox("Location", LOCATIONS)
    gender = st.selectbox("Gender", GENDERS, index=2)
    budget = st.number_input("Budget ($)", 1.0, value=500.0, step=50.0)
    audience_age = st.slider("Audience Age", 13, 90, 28)
    day = st.selectbox("Day", DAYS, index=5)
    hour = st.slider("Hour", 0, 23, 20)

campaign = dict(platform=platform, budget=budget, objective=objective,
                audience_age=audience_age, gender=gender, location=location,
                ad_type=ad_type, industry=industry, day=day, hour=hour)

service = get_service()
analysis = service.analyze(campaign)
pred, score = analysis.prediction, analysis.score

cols = st.columns(5)
cols[0].metric("CTR", f"{pred.ctr:.2%}")
cols[1].metric("CPC", f"${pred.cpc:.2f}")
cols[2].metric("Conversions", f"{pred.conversions:,}")
cols[3].metric("Engagement", f"{pred.engagement.total:,}")
cols[4].metric("Score", f"{score.score}/100")
st.markdown("Rating: " + rating_badge(score.rating.value), unsafe_allow_html=True)

st.divider()
with st.spinner("Generating AI insight…"):
    explanation = ModelExplainer(service.predictor.ctr_model).explain(campaign).to_dict()
    insight = llm.generate_insights(campaign, analysis, explanation)

st.subheader("💡 AI Narrative")
st.markdown(insight)

st.subheader("📋 Prioritised Recommendations")
for rec in analysis.recommendations:
    icon = {"high": "🔴", "medium": "🟠", "low": "🟢"}.get(rec.severity.value, "•")
    with st.expander(f"{icon} {rec.title} · {rec.category}", expanded=rec.severity.value == "high"):
        st.write(rec.detail)
