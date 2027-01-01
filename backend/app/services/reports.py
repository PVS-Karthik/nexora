"""Automated PDF & sanitized CSV report generator using ReportLab."""
from __future__ import annotations

import csv
import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def csv_safe_value(val: Any) -> str:
    s = "" if val is None else str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{s}"
    return s


def build_csv_bytes(rows: list[dict[str, Any]]) -> bytes:
    if not rows:
        return b"message\nNo rows available for export\n"
    buf = io.StringIO()
    headers = list(rows[0].keys())
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([csv_safe_value(row.get(h)) for h in headers])
    return buf.getvalue().encode("utf-8")


def _fmt_inr(val: Any) -> str:
    if val is None:
        return "N/A"
    return f"Rs. {float(val):,.0f}"


def build_pdf_report(
    business: dict[str, Any],
    run: dict[str, Any],
    recommendations: list[dict[str, Any]],
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("NexoraTitle", parent=styles["Title"], textColor=colors.HexColor("#0f172a"), fontSize=20, spaceAfter=6)
    h2_style = ParagraphStyle("NexoraH2", parent=styles["Heading2"], textColor=colors.HexColor("#1e3a5f"), fontSize=13, spaceBefore=12, spaceAfter=6)
    body = ParagraphStyle("NexoraBody", parent=styles["Normal"], textColor=colors.HexColor("#334155"), fontSize=9.5, leading=13)
    small = ParagraphStyle("NexoraSmall", parent=styles["Normal"], textColor=colors.HexColor("#64748b"), fontSize=8, leading=11)

    results = run.get("results", {})
    overview = results.get("overview", {})
    consumer = results.get("consumer", {})
    competitor = results.get("competitor", {})
    predictive = results.get("predictive", {})
    marketing = results.get("marketing", {})
    financial = results.get("financial", {})

    story = [
        Paragraph(f"NEXORA Business Intelligence Report — {business['name']}", title_style),
        Paragraph(
            f"Industry: {business.get('industry', 'Consumer Electronics')} | Analysis Run #{run['id']} | "
            f"Period: {overview.get('date_range') or 'N/A'} | Demo Data: {'Yes (Fictional)' if business.get('is_demo') else 'No'}",
            small,
        ),
        Spacer(1, 12),
        Paragraph("1. Executive KPI Summary", h2_style),
    ]

    kpi_data = [
        ["Metric", "Value", "Metric", "Value"],
        ["Total Revenue", _fmt_inr(overview.get("total_revenue")), "Total Orders", str(overview.get("total_orders", 0))],
        ["Average Order Value", _fmt_inr(overview.get("aov")), "Customer Count", str(overview.get("customer_count", 0))],
        ["Gross Profit", _fmt_inr(financial.get("gross_profit")), "Gross Margin", f"{financial.get('gross_margin_pct')}% " if financial.get("gross_margin_pct") is not None else "N/A"],
        ["Net Profit Est.", _fmt_inr(financial.get("net_profit")), "Satisfaction Index", f"{consumer.get('satisfaction_index')}%" if consumer.get("available") else "N/A"],
    ]
    tbl = Table(kpi_data, colWidths=[1.6 * inch, 1.8 * inch, 1.6 * inch, 1.8 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)

    # Top Products
    if overview.get("top_products"):
        story.append(Paragraph("2. Top Performing Products", h2_style))
        p_rows = [["Product", "Revenue", "Units"]] + [
            [p["product_name"], _fmt_inr(p["revenue"]), str(p["units"])]
            for p in overview["top_products"][:6]
        ]
        pt = Table(p_rows, colWidths=[3.4 * inch, 2.0 * inch, 1.4 * inch])
        pt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(pt)

    # Consumer Insights
    story.append(Paragraph("3. Consumer Intelligence", h2_style))
    if consumer.get("available"):
        top_complaints = ", ".join(f"{c['topic']} ({c['mentions']})" for c in consumer.get("common_complaints", [])[:4]) or "None"
        story.append(
            Paragraph(
                f"Analyzed {consumer['total_reviews']} reviews using: {consumer['model_used']}. "
                f"Average rating: {consumer.get('avg_rating')}/5. Satisfaction Index: {consumer['satisfaction_index']}%. "
                f"Top complaint topics: {top_complaints}.",
                body,
            )
        )
    else:
        story.append(Paragraph(consumer.get("reason", "Not available."), body))

    # Competitor Summary
    story.append(Paragraph("4. Competitor Positioning", h2_style))
    if competitor.get("available"):
        story.append(
            Paragraph(
                f"Tracked {competitor['competitor_count']} competitors ({competitor['competitor_products_count']} SKUs). "
                + " ".join(competitor.get("advantages", [])[:2])
                + " "
                + " ".join(competitor.get("weaknesses", [])[:2]),
                body,
            )
        )
    else:
        story.append(Paragraph(competitor.get("reason", "Not available."), body))

    # Forecast
    story.append(Paragraph("5. Predictive Sales Forecast", h2_style))
    if predictive.get("available") and predictive.get("forecast"):
        fc_rows = [["Month", "Forecast Revenue", "Lower Bound", "Upper Bound"]] + [
            [p["month"], _fmt_inr(p["revenue_forecast"]), _fmt_inr(p["lower_bound"]), _fmt_inr(p["upper_bound"])]
            for p in predictive["forecast"]
        ]
        ft = Table(fc_rows, colWidths=[1.5 * inch, 1.8 * inch, 1.75 * inch, 1.75 * inch])
        ft.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(ft)
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"Method: {predictive['method']}. {predictive['limitation_note']}", small))
    else:
        story.append(Paragraph(predictive.get("limitation_note") or predictive.get("reason", "Not available."), body))

    # Marketing
    story.append(Paragraph("6. Marketing Performance", h2_style))
    if marketing.get("available"):
        mo = marketing["overview"]
        story.append(
            Paragraph(
                f"Total Spend: {_fmt_inr(mo['spend'])} | Clicks: {mo['clicks']:,} | Conversions: {mo['conversions']:,} | "
                f"CTR: {mo['ctr_pct']}% | CVR: {mo['cvr_pct']}% | Blended ROAS: {mo.get('roas')}x.",
                body,
            )
        )
    else:
        story.append(Paragraph(marketing.get("reason", "Not available."), body))

    # Recommendations
    story.append(Paragraph("7. Prioritized AI Decision Recommendations", h2_style))
    for i, r in enumerate(recommendations[:6], start=1):
        story.append(
            Paragraph(
                f"<b>{i}. [{r['priority']}] {r['title']}</b> ({r['module']}) — {r['explanation']} "
                f"<i>Action:</i> {r['suggested_action']} <i>Implication:</i> {r['expected_implication']}",
                body,
            )
        )
        story.append(Spacer(1, 4))

    story.append(Spacer(1, 8))
    story.append(Paragraph("8. Limitations & Disclaimer", h2_style))
    story.append(
        Paragraph(
            "All financial metrics are management estimates derived from uploaded or fictional demonstration datasets, "
            "not audited accounting statements. Forecasts are statistical projections that exclude external market shocks. "
            "Competitor records reflect imported/sample datasets without automated web scraping.",
            small,
        )
    )

    doc.build(story)
    return buf.getvalue()
