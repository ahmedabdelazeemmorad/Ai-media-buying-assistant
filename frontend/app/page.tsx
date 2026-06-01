"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import KpiCard from "@/components/KpiCard";
import { getKpis, ExecutiveKPIs } from "@/lib/api";

// Plotly must be client-only.
const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

export default function DashboardPage() {
  const [kpis, setKpis] = useState<ExecutiveKPIs | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getKpis().then(setKpis).catch((e) => setError(e.message));
  }, []);

  if (error)
    return (
      <div className="card">
        <h1 className="hero text-2xl font-bold mb-2">Executive KPIs</h1>
        <p className="text-red-400">Failed to load: {error}</p>
        <p className="text-slate-400 mt-2">
          Log in first and ensure the API is running on{" "}
          <code>{process.env.NEXT_PUBLIC_API_URL}</code>.
        </p>
      </div>
    );

  if (!kpis) return <p className="text-slate-400">Loading…</p>;

  const platforms = kpis.by_platform || [];
  return (
    <div>
      <h1 className="hero text-3xl font-extrabold mb-6">Executive KPI Dashboard</h1>
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
        <KpiCard label="Campaigns" value={kpis.total_campaigns.toLocaleString()} delta="+12%" />
        <KpiCard label="Spend" value={`$${kpis.total_spend.toLocaleString()}`} delta="+8%" />
        <KpiCard label="Avg CTR" value={`${(kpis.avg_ctr * 100).toFixed(2)}%`} delta="+0.3pp" />
        <KpiCard label="Avg CPC" value={`$${kpis.avg_cpc.toFixed(2)}`} delta="-4%" />
        <KpiCard label="Conversions" value={kpis.total_conversions.toLocaleString()} delta="+15%" />
      </div>

      <div className="card">
        <Plot
          data={[
            {
              type: "bar",
              x: platforms.map((p) => p.platform as string),
              y: platforms.map((p) => p.conversions as number),
              marker: { color: "#6366f1" },
            },
          ]}
          layout={{
            title: "Conversions by Platform",
            paper_bgcolor: "rgba(0,0,0,0)",
            plot_bgcolor: "rgba(0,0,0,0)",
            font: { color: "#e5e9f0" },
            margin: { t: 40 },
          }}
          style={{ width: "100%", height: "420px" }}
          config={{ displayModeBar: false }}
        />
      </div>
    </div>
  );
}
