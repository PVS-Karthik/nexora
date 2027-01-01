"""Grounded Business Intelligence Chat Assistant.

Answers strictly from calculated analysis results & dataset metadata.
No API key required; optional OpenAI hook can polish wording without inventing numbers.
"""
from __future__ import annotations

from typing import Any


def answer_question(question: str, results: dict[str, Any], recommendations: list[dict[str, Any]], business_name: str) -> dict[str, Any]:
    q = question.strip().lower()
    overview = results.get("overview", {})
    consumer = results.get("consumer", {})
    predictive = results.get("predictive", {})
    marketing = results.get("marketing", {})
    financial = results.get("financial", {})
    competitor = results.get("competitor", {})
    date_range = overview.get("date_range") or "available dataset period"

    def respond(answer: str, evidence: dict[str, Any], source: str, is_estimate: bool = False) -> dict[str, Any]:
        return {
            "question": question,
            "answer": answer,
            "business_name": business_name,
            "date_range": date_range,
            "source": source,
            "is_estimate": is_estimate,
            "evidence": evidence,
            "engine": "Grounded Rule-Based BI Engine (no external LLM required)",
        }

    # 1. Best-performing / top products
    if any(k in q for k in ("best", "top", "highest")) and any(k in q for k in ("product", "sku", "selling")):
        top_p = overview.get("top_products", [])
        if not top_p:
            return respond("No product-level sales data is available yet. Upload a sales CSV and run analysis.", {}, "overview")
        lines = [f"{i+1}. {p['product_name']} — ₹{p['revenue']:,.0f} ({p['units']} units)" for i, p in enumerate(top_p[:5])]
        return respond(
            f"Top-performing products for {business_name} ({date_range}):\n" + "\n".join(lines),
            {"top_products": top_p[:5]},
            "sales_transactions.csv",
        )

    # 2. Category revenue
    if "category" in q or "categories" in q:
        cats = overview.get("top_categories", [])
        if not cats:
            return respond("Category breakdown is unavailable because no sales dataset with categories was analyzed.", {}, "overview")
        lines = [f"• {c['category']}: ₹{c['revenue']:,.0f} ({c['share_pct']}% share)" for c in cats]
        return respond(
            f"Revenue by category ({date_range}):\n" + "\n".join(lines),
            {"top_categories": cats},
            "sales_transactions.csv",
        )

    # 3. Complaints / negative reviews / sentiment
    if any(k in q for k in ("complaint", "negative", "hate", "problem", "review", "sentiment", "customer")):
        if not consumer.get("available"):
            return respond("Customer reviews data has not been analyzed yet.", {}, "consumer")
        complaints = consumer.get("common_complaints", [])[:5]
        worst_prods = consumer.get("by_product", [])[:3]
        ans = (
            f"Customer satisfaction index is {consumer['satisfaction_index']}% across {consumer['total_reviews']} reviews "
            f"(avg rating: {consumer.get('avg_rating')}/5).\n"
            "Top complaint topics:\n" + ("\n".join(f"• {c['topic']} ({c['mentions']} mentions)" for c in complaints) or "• None detected") +
            "\nProducts with highest negative review share:\n" +
            "\n".join(f"• {p['product_name']}: {p['negative_pct']}% negative" for p in worst_prods)
        )
        return respond(ans, {"complaints": complaints, "worst_products": worst_prods}, "customer_reviews.csv")

    # 4. Revenue decline / drop / why did revenue decline
    if any(k in q for k in ("decline", "drop", "falling", "down", "decrease", "worst product")):
        decl = [p for p in predictive.get("product_trends", []) if p.get("change_pct", 0) < 0]
        if not decl:
            return respond("No products show declining revenue between the earlier and recent halves of the analyzed period.", {"trend_direction": predictive.get("trend_direction")}, "sales_transactions.csv")
        lines = [f"• {p['product_name']}: {p['change_pct']}% (₹{p['early_revenue']:,.0f} → ₹{p['recent_revenue']:,.0f})" for p in decl[:5]]
        return respond(
            f"Overall sales trend is {predictive.get('trend_direction')} ({predictive.get('trend_pct')}%). Declining SKUs to examine:\n" + "\n".join(lines),
            {"declining_products": decl[:5]},
            "sales_transactions.csv",
        )

    # 5. Marketing / campaign / ROAS
    if any(k in q for k in ("marketing", "campaign", "roas", "ad", "channel", "cpc", "cpa")):
        if not marketing.get("available"):
            return respond("Marketing campaign data is not available yet.", {}, "marketing")
        ch = marketing.get("by_channel", [])
        best = ch[0] if ch else None
        worst = ch[-1] if ch else None
        ans = (
            f"Total marketing spend: ₹{marketing['overview']['spend']:,.0f}, conversions: {marketing['overview']['conversions']}, "
            f"blended ROAS: {marketing['overview'].get('roas')}x.\n"
            + (f"Best channel: {best['channel']} ({best.get('roas')}x ROAS, ₹{best.get('cpa')} CPA).\n" if best else "")
            + (f"Weakest channel: {worst['channel']} ({worst.get('roas')}x ROAS, ₹{worst.get('cpa')} CPA)." if worst else "")
        )
        return respond(ans, {"channels": ch}, "marketing_campaigns.csv")

    # 6. Forecast / next 3 months / future
    if any(k in q for k in ("forecast", "predict", "next", "future", "projection")):
        if not predictive.get("available") or not predictive.get("forecast"):
            return respond(predictive.get("limitation_note") or "Forecast unavailable due to insufficient history.", {}, "predictive", True)
        fc = predictive["forecast"]
        lines = [f"• {p['month']}: ₹{p['revenue_forecast']:,.0f} (range ₹{p['lower_bound']:,.0f}–₹{p['upper_bound']:,.0f})" for p in fc]
        return respond(
            f"Estimated forecast ({predictive['method']}):\n" + "\n".join(lines) + f"\nTotal projected: ₹{predictive['total_forecast_revenue']:,.0f}.\nNote: {predictive['limitation_note']}",
            {"forecast": fc, "metrics": predictive.get("metrics")},
            "sales_transactions.csv (statistical projection)",
            is_estimate=True,
        )

    # 7. Profit / margin / finance / break-even
    if any(k in q for k in ("profit", "margin", "financial", "expense", "cost", "break-even", "breakeven")):
        if not financial.get("available"):
            return respond("Financial analysis is unavailable yet.", {}, "financial")
        ans = (
            f"Financial snapshot ({date_range}):\n"
            f"• Total Revenue: ₹{financial['total_revenue']:,.0f}\n"
            f"• Gross Profit: ₹{financial.get('gross_profit') or 0:,.0f} ({financial.get('gross_margin_pct')}% margin)\n"
            f"• Operating Expenses + Marketing: ₹{financial['total_fixed_costs']:,.0f}\n"
            f"• Net Profit Estimate: ₹{financial.get('net_profit') or 0:,.0f} ({financial.get('net_margin_pct')}% margin)\n"
            f"• Break-even Revenue: ₹{financial.get('break_even_revenue') or 0:,.0f}"
        )
        return respond(ans, {"total_revenue": financial["total_revenue"], "gross_margin_pct": financial.get("gross_margin_pct"), "net_profit": financial.get("net_profit")}, "sales + expenses + marketing", is_estimate=True)

    # 8. Competitor comparison
    if any(k in q for k in ("competitor", "rival", "market position", "compare")):
        if not competitor.get("available"):
            return respond("No competitor dataset is loaded yet.", {}, "competitor")
        return respond(
            f"Tracked {competitor['competitor_count']} competitors ({competitor['competitor_products_count']} products).\n"
            "Advantages:\n" + "\n".join(f"• {a}" for a in competitor["advantages"]) +
            "\nWatchouts:\n" + "\n".join(f"• {w}" for w in competitor["weaknesses"]),
            {"category_comparison": competitor["category_comparison"]},
            "competitors.csv (sample/imported)",
        )

    # 9. Priority / investigate first / recommendations
    if any(k in q for k in ("first", "priority", "recommend", "focus", "investigate", "action")):
        if not recommendations:
            return respond("No recommendations generated yet. Run a complete analysis first.", {}, "decision")
        lines = [f"{i+1}. [{r['priority']}] {r['title']} — {r['explanation']}" for i, r in enumerate(recommendations[:3])]
        return respond(
            "Top prioritized actions based on current evidence:\n" + "\n".join(lines),
            {"recommendations": recommendations[:3]},
            "cross-module decision engine",
            is_estimate=True,
        )

    # Fallback: grounded executive summary
    return respond(
        f"Here is the verified summary for {business_name} ({date_range}): "
        f"Revenue ₹{overview.get('total_revenue', 0):,.0f}, {overview.get('total_orders', 0)} orders, "
        f"AOV ₹{overview.get('aov', 0):,.0f}, Gross Margin {overview.get('gross_margin_pct')}%, "
        f"Customer Satisfaction {consumer.get('satisfaction_index')}%. "
        "Try asking about top products, declining sales, complaints, marketing ROAS, forecasts, profitability, competitors, or what to investigate first.",
        {"overview": {k: overview.get(k) for k in ("total_revenue", "total_orders", "aov", "gross_margin_pct")}},
        "analysis summary",
    )
