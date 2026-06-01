# Media Buying AI — Next.js Frontend (Production)

The production-grade dashboard for the AI Media Buying Assistant. Talks to the
FastAPI backend over REST (JWT auth) and renders modern, dark-mode analytics
with **Plotly**, **ECharts** and **AG Grid**.

## Stack
- Next.js 14 (App Router) + TypeScript
- TailwindCSS (dark "SaaS" theme)
- Plotly (`react-plotly.js`), ECharts (`echarts-for-react`), AG Grid (`ag-grid-react`)
- SWR for data fetching

## Getting started
```bash
cd frontend
cp .env.local.example .env.local       # set NEXT_PUBLIC_API_URL
npm install
npm run dev                            # http://localhost:3000
```

Make sure the FastAPI backend is running (`uvicorn api.main:app`) and you've
logged in at `/login` (seed admin: `admin@example.com` / `admin12345`).

## Pages
| Route        | Module                         |
|--------------|--------------------------------|
| `/`          | Executive KPI dashboard        |
| `/login`     | JWT authentication             |
| `/chat`      | AI chat assistant              |
| `/health`    | Campaign health (scaffold)     |
| `/geo`       | Geographic heatmaps (scaffold) |
| `/segments`  | Audience segmentation (scaffold)|

The KPI and Chat pages are fully wired to the API; the remaining routes are
scaffolded to be filled in following the same `lib/api.ts` + Plotly/ECharts/AG
Grid pattern.

> This is the **production** frontend. The Streamlit app in `../dashboard` is the
> MVP and remains fully functional for rapid iteration.
