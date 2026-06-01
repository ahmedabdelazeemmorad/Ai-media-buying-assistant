"""Campaign Health Score dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import GOOD, WARN, export_buttons, filter_sidebar, get_campaigns_df, kpi_card, page_setup
from src.analytics import campaign_health

page_setup("Campaign Health", "🩺")
st.markdown('<div class="hero">Campaign Health Score</div>', unsafe_allow_html=True)

df = filter_sidebar(get_campaigns_df())
if df.empty:
    st.warning("No data available.")
    st.stop()

health = campaign_health(df)
records = pd.DataFrame(health["records"])

c1, c2, c3 = st.columns([1, 1, 2])
c1.markdown(kpi_card("Mean Health", f"{health['mean_health']}/100"), unsafe_allow_html=True)
excellent = health["distribution"].get("Excellent", 0)
weak = health["distribution"].get("Weak", 0)
c2.markdown(kpi_card("Excellent", f"{excellent}"), unsafe_allow_html=True)
c3.markdown(kpi_card("Weak (needs attention)", f"{weak}", up=False), unsafe_allow_html=True)

st.divider()
left, right = st.columns(2)
with left:
    dist = pd.DataFrame(
        {"rating": list(health["distribution"]), "count": list(health["distribution"].values())}
    )
    order = ["Excellent", "Good", "Average", "Weak"]
    dist["rating"] = pd.Categorical(dist["rating"], order)
    fig = px.bar(dist.sort_values("rating"), x="rating", y="count", color="rating",
                 title="Health Rating Distribution",
                 color_discrete_map={"Excellent": GOOD, "Good": "#84cc16",
                                     "Average": WARN, "Weak": "#ef4444"})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
with right:
    if not records.empty:
        fig2 = px.histogram(records, x="health_score", nbins=20, title="Health Score Histogram")
        st.plotly_chart(fig2, use_container_width=True)

st.subheader("Campaigns Needing Attention")
if not records.empty:
    worst = records.sort_values("health_score").head(15)
    st.dataframe(worst, use_container_width=True)
    export_buttons(records, "campaign_health")
