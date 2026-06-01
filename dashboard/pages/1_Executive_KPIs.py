"""Executive KPI Dashboard — top-line metrics for leadership."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from lib import export_buttons, filter_sidebar, get_campaigns_df, kpi_card, page_setup
from src.analytics import executive_kpis

page_setup("Executive KPIs", "📈")
st.markdown('<div class="hero">Executive KPI Dashboard</div>', unsafe_allow_html=True)

df = filter_sidebar(get_campaigns_df())
if df.empty:
    st.warning("No data available.")
    st.stop()

k = executive_kpis(df)
row1 = st.columns(4)
row1[0].markdown(kpi_card("Total Spend", f"${k.total_spend:,.0f}", "+8%"), unsafe_allow_html=True)
row1[1].markdown(kpi_card("Conversions", f"{k.total_conversions:,}", "+15%"), unsafe_allow_html=True)
row1[2].markdown(kpi_card("Avg CPA", f"${k.avg_cpa:,.2f}", "-6%"), unsafe_allow_html=True)
row1[3].markdown(kpi_card("Est. Clicks", f"{k.est_clicks:,.0f}", "+10%"), unsafe_allow_html=True)
row2 = st.columns(4)
row2[0].markdown(kpi_card("Avg CTR", f"{k.avg_ctr:.2%}"), unsafe_allow_html=True)
row2[1].markdown(kpi_card("Avg CPC", f"${k.avg_cpc:.2f}"), unsafe_allow_html=True)
row2[2].markdown(kpi_card("Engagement", f"{k.total_engagement:,}"), unsafe_allow_html=True)
row2[3].markdown(kpi_card("Best Platform", k.best_platform), unsafe_allow_html=True)

st.divider()
c1, c2 = st.columns(2)
with c1:
    fig = px.bar(df.groupby("platform", as_index=False)["budget"].sum(),
                 x="platform", y="budget", color="platform", title="Spend by Platform")
    fig.update_layout(showlegend=False, transition_duration=500)
    st.plotly_chart(fig, use_container_width=True)
with c2:
    fig2 = px.scatter(df, x="cpc", y="ctr", size="budget", color="platform",
                      title="CTR vs CPC (bubble = budget)", opacity=0.7)
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("Platform Performance")
st.dataframe(df.groupby("platform").agg(
    campaigns=("platform", "size"), spend=("budget", "sum"),
    conversions=("conversions", "sum"), avg_ctr=("ctr", "mean"),
    avg_cpc=("cpc", "mean")).round(4), use_container_width=True)

export_buttons(df, "executive_kpis")
