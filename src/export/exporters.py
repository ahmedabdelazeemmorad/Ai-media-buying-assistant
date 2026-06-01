"""Excel and PDF exporters.

Both functions return ``bytes`` so they can be streamed from the API or offered
as Streamlit downloads. They degrade gracefully:

* Excel: uses ``openpyxl``/``xlsxwriter`` via pandas if available, else CSV bytes.
* PDF: uses ``reportlab`` if available, else a self-contained HTML document.

The returned ``(content, media_type, filename_ext)`` tuple tells the caller what
was actually produced.
"""

from __future__ import annotations

import io

import pandas as pd

from src.logger import get_logger

logger = get_logger(__name__)


def dataframe_to_excel(df: pd.DataFrame, sheet_name: str = "Report") -> tuple[bytes, str, str]:
    """Serialise a DataFrame to XLSX bytes, falling back to CSV.

    Returns:
        ``(content, media_type, extension)``.
    """
    buffer = io.BytesIO()
    for engine in ("xlsxwriter", "openpyxl"):
        try:
            with pd.ExcelWriter(buffer, engine=engine) as writer:
                df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
            return (
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "xlsx",
            )
        except Exception:  # noqa: BLE001 - try next engine / fallback
            buffer.seek(0)
            buffer.truncate(0)
    logger.warning("No Excel engine available — exporting CSV instead.")
    return df.to_csv(index=False).encode(), "text/csv", "csv"


def report_to_pdf(title: str, kpis: dict, table: pd.DataFrame | None = None) -> tuple[bytes, str, str]:
    """Render a simple KPI report to PDF bytes, falling back to HTML.

    Returns:
        ``(content, media_type, extension)``.
    """
    try:
        return _pdf_via_reportlab(title, kpis, table), "application/pdf", "pdf"
    except Exception as exc:  # noqa: BLE001
        logger.warning("reportlab unavailable (%s) — exporting HTML.", exc)
        return _html_report(title, kpis, table).encode(), "text/html", "html"


def _pdf_via_reportlab(title: str, kpis: dict, table: pd.DataFrame | None) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
        Paragraph,
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [Paragraph(title, styles["Title"]), Spacer(1, 12)]

    kpi_rows = [["Metric", "Value"]] + [[str(k), str(v)] for k, v in kpis.items()]
    kpi_table = Table(kpi_rows, hAlign="LEFT")
    kpi_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ])
    )
    elements.extend([kpi_table, Spacer(1, 18)])

    if table is not None and not table.empty:
        data = [list(table.columns)] + table.astype(str).values.tolist()[:40]
        tbl = Table(data, hAlign="LEFT")
        tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#374151")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
            ])
        )
        elements.append(tbl)

    doc.build(elements)
    return buffer.getvalue()


def _html_report(title: str, kpis: dict, table: pd.DataFrame | None) -> str:
    kpi_html = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in kpis.items())
    table_html = table.to_html(index=False) if table is not None and not table.empty else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>{title}</title>
<style>body{{font-family:Arial;margin:40px;color:#111}}
table{{border-collapse:collapse;margin-bottom:24px}}
td,th{{border:1px solid #ccc;padding:6px 10px}}
th{{background:#1f2937;color:#fff}}</style></head>
<body><h1>{title}</h1>
<h2>KPIs</h2><table>{kpi_html}</table>
{table_html}</body></html>"""
