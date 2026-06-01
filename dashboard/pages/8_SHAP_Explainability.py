"""SHAP Explainability Dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import get_service, page_setup
from src.data.schema import (AD_TYPES, DAYS, GENDERS, INDUSTRIES, LOCATIONS,
                             OBJECTIVES, PLATFORMS)
from src.explain import ModelExplainer

page_setup("SHAP Explainability", "🔬")
st.markdown('<div class="hero">SHAP Explainability Dashboard</div>', unsafe_allow_html=True)

service = get_service()
model_name = st.selectbox("Model", ["ctr", "cpc", "conversion", "engagement"])
model = {"ctr": service.predictor.ctr_model, "cpc": service.predictor.cpc_model,
         "conversion": service.predictor.conversion_model,
         "engagement": service.predictor.engagement_model}[model_name]
explainer = ModelExplainer(model)

st.subheader("🌍 Global Feature Importance")
gi = explainer.global_importance()
gi_df = pd.DataFrame({"feature": list(gi), "importance": list(gi.values())}).sort_values("importance")
fig = px.bar(gi_df, x="importance", y="feature", orientation="h",
             title=f"What drives {model_name.upper()} predictions", color="importance",
             color_continuous_scale="Viridis")
st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("🎯 Local Explanation for a Campaign")
with st.sidebar:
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

campaign = dict(platform=platform, budget=budget, objective=objective, audience_age=audience_age,
                gender=gender, location=location, ad_type=ad_type, industry=industry,
                day=day, hour=hour)
exp = explainer.explain(campaign)
st.caption(f"Method: **{exp.method}** · base value {exp.base_value}")

contrib = pd.DataFrame(
    {"feature": list(exp.contributions), "impact": list(exp.contributions.values())}
)
contrib["dir"] = contrib["impact"].apply(lambda v: "↑" if v >= 0 else "↓")
contrib = contrib.sort_values("impact")
fig2 = px.bar(contrib, x="impact", y="feature", orientation="h", color="impact",
              color_continuous_scale="RdBu", title="Feature contributions (this campaign)")
st.plotly_chart(fig2, use_container_width=True)

if exp.method == "feature_importance":
    st.info("Install `shap` for exact per-prediction SHAP values; showing the "
            "importance-based fallback.")
