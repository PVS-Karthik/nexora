"""AI Decision Intelligence engine: transparent, evidence-grounded rules engine
cross-referencing Sales, Consumer, Competitor, Predictive, Marketing & Financial modules.
Never invents numbers; explicitly states when evidence is insufficient.
"""
from __future__ import annotations

from typing import Any


def generate_recommendations(results: dict[str, Any]) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []

    consumer = results.get("consumer", {})
    predictive = results.get("predictive", {})
    marketing = results.get("marketing", {})
    financial = results.get("financial", {})
    competitor = results.get("competitor", {})

    # 1. Cross-module red flag: declining product + high negative reviews
    declining = [p for p in predictive.get("product_trends", []) if p.get("status") == "Declining"]
    neg_map = {p["product_name"]: p for p in consumer.get("by_product", [])}

    for prod in declining[:2]:
        pname = prod["product_name"]
        sent = neg_map.get(pname)
        if sent and sent["negative_pct"] >= 30:
            recs.append(
                {
                    "priority": "Critical",
                    "module": "Consumer + Sales",
                    "title": f"Investigate quality & demand drop in {pname}",
                    "explanation": (
                        f"{pname} revenue declined {abs(prod['change_pct'])}% in the recent half while "
                        f"receiving {sent['negative_pct']}% negative customer reviews ({sent['negative']}/{sent['total_reviews']})."
                    ),
                    "supporting_metrics": {
                        "revenue_change_pct": prod["change_pct"],
                        "negative_review_pct": sent["negative_pct"],
                        "avg_rating": sent.get("avg_rating"),
                    },
                    "source_dataset": "sales_transactions.csv + customer_reviews.csv",
                    "suggested_action": "Pause heavy promotional spend on this SKU, audit top recurring defect topics with QA, and evaluate hardware/firmware remediation or replacement.",
                    "expected_implication": "Estimate: Stopping churn and defects can stabilize category sentiment and reduce return/warranty leakage.",
                }
            )
        else:
            recs.append(
                {
                    "priority": "High",
                    "module": "Predictive",
                    "title": f"Reverse declining sales trend in {pname}",
                    "explanation": f"{pname} revenue shifted {prod['change_pct']}% compared to the earlier half of the dataset.",
                    "supporting_metrics": {
                        "early_revenue": prod["early_revenue"],
                        "recent_revenue": prod["recent_revenue"],
                        "change_pct": prod["change_pct"],
                    },
                    "source_dataset": "sales_transactions.csv",
                    "suggested_action": "Review pricing vs. competitors, bundle with high-margin accessories, or phase down inventory.",
                    "expected_implication": "Estimate: Rebalancing inventory frees working capital for growing SKUs.",
                }
            )

    # 2. Top recurring customer complaints
    if consumer.get("available") and consumer.get("common_complaints"):
        top_c = consumer["common_complaints"][0]
        recs.append(
            {
                "priority": "High",
                "module": "Consumer",
                "title": f"Resolve top recurring complaint: {top_c['topic']}",
                "explanation": f"'{top_c['topic']}' appeared in {top_c['mentions']} negative review(s), making it the single most frequent customer pain point.",
                "supporting_metrics": {
                    "complaint_mentions": top_c["mentions"],
                    "satisfaction_index": consumer.get("satisfaction_index"),
                },
                "source_dataset": "customer_reviews.csv",
                "suggested_action": "Assign an engineering/support root-cause sprint focused on this issue and communicate fixes clearly on product pages.",
                "expected_implication": "Estimate: Directly addresses the largest driver of 1–2 star reviews.",
            }
        )

    # 3. Underperforming marketing channel (ROAS < 1.5)
    if marketing.get("available") and marketing.get("by_channel"):
        channels = marketing["by_channel"]
        if marketing.get("has_revenue_attribution"):
            weak = [c for c in channels if c.get("roas") is not None and c["roas"] < 1.5]
            strong = [c for c in channels if c.get("roas") is not None and c["roas"] >= 3.0]
            if weak:
                w = weak[-1]
                recs.append(
                    {
                        "priority": "Critical",
                        "module": "Marketing",
                        "title": f"Cut or rework underperforming channel: {w['channel']}",
                        "explanation": (
                            f"{w['channel']} spent ₹{w['spend']:,.0f} ({w['spend_share_pct']}% of budget) "
                            f"with ROAS of only {w['roas']}x and CPA of ₹{w['cpa'] or 0:,.0f}."
                        ),
                        "supporting_metrics": {
                            "spend": w["spend"],
                            "roas": w["roas"],
                            "cpa": w["cpa"],
                            "conversions": w["conversions"],
                        },
                        "source_dataset": "marketing_campaigns.csv",
                        "suggested_action": (
                            f"Reallocate 50–70% of {w['channel']} spend toward higher-efficiency channels"
                            + (f" such as {strong[0]['channel']} ({strong[0]['roas']}x ROAS)." if strong else ".")
                        ),
                        "expected_implication": "Estimate: Reallocating low-ROAS spend improves blended marketing efficiency without increasing total budget.",
                    }
                )
            if strong:
                s = strong[0]
                recs.append(
                    {
                        "priority": "Medium",
                        "module": "Marketing",
                        "title": f"Scale top-converting channel: {s['channel']}",
                        "explanation": f"{s['channel']} delivered the strongest efficiency at {s['roas']}x ROAS and {s['cvr_pct']}% conversion rate.",
                        "supporting_metrics": {
                            "roas": s["roas"],
                            "cvr_pct": s["cvr_pct"],
                            "spend_share_pct": s["spend_share_pct"],
                        },
                        "source_dataset": "marketing_campaigns.csv",
                        "suggested_action": "Run controlled A/B budget expansion (+20% monthly) while monitoring marginal CPA.",
                        "expected_implication": "Estimate: Expands incremental conversions from proven demand capture.",
                    }
                )

    # 4. Strongest margin SKU / category to push
    if financial.get("available") and financial.get("has_cogs") and financial.get("product_profitability"):
        by_margin = [p for p in financial["product_profitability"] if p.get("gross_margin_pct") is not None]
        if by_margin:
            top_m = max(by_margin, key=lambda x: x["gross_margin_pct"])
            recs.append(
                {
                    "priority": "Medium",
                    "module": "Financial",
                    "title": f"Promote high-margin hero product: {top_m['product_name']}",
                    "explanation": (
                        f"{top_m['product_name']} earns a {top_m['gross_margin_pct']}% gross margin "
                        f"(₹{top_m['gross_profit']:,.0f} gross profit across {top_m['units']} units)."
                    ),
                    "supporting_metrics": {
                        "gross_margin_pct": top_m["gross_margin_pct"],
                        "gross_profit": top_m["gross_profit"],
                        "units": top_m["units"],
                    },
                    "source_dataset": "sales_transactions.csv",
                    "suggested_action": "Feature this SKU in homepage banners, cross-sell bundles, and retargeting campaigns.",
                    "expected_implication": "Estimate: Growing high-margin mix lifts blended gross margin and profit per order.",
                }
            )

    # 5. Competitor price disadvantage
    if competitor.get("available"):
        price_gaps = [c for c in competitor.get("category_comparison", []) if (c.get("price_diff_pct") or 0) >= 5]
        if price_gaps:
            g = max(price_gaps, key=lambda x: x["price_diff_pct"])
            recs.append(
                {
                    "priority": "Medium",
                    "module": "Competitor",
                    "title": f"Defend pricing position in {g['category']}",
                    "explanation": (
                        f"Average Nexora price in {g['category']} is ₹{g['our_avg_price']:,.0f} vs. "
                        f"₹{g['competitor_avg_price']:,.0f} competitor average (+{g['price_diff_pct']}%)."
                    ),
                    "supporting_metrics": {
                        "our_avg_price": g["our_avg_price"],
                        "competitor_avg_price": g["competitor_avg_price"],
                        "price_diff_pct": g["price_diff_pct"],
                    },
                    "source_dataset": "competitors.csv + products.csv",
                    "suggested_action": "Highlight superior warranty/features or run targeted value bundles instead of blanket price cuts.",
                    "expected_implication": "Estimate: Protects conversion rate against lower-priced alternatives while preserving margin.",
                }
            )

    # 6. Operating cost concentration
    if financial.get("available") and financial.get("opex_breakdown"):
        biggest = financial["opex_breakdown"][0]
        recs.append(
            {
                "priority": "Low",
                "module": "Financial",
                "title": f"Audit largest OpEx category: {biggest['category']}",
                "explanation": f"{biggest['category']} accounts for {biggest['share_pct']}% (₹{biggest['amount']:,.0f}) of total recorded operating expenses.",
                "supporting_metrics": {
                    "amount": biggest["amount"],
                    "share_pct": biggest["share_pct"],
                },
                "source_dataset": "business_expenses.csv",
                "suggested_action": "Benchmark vendor rates/utilization quarterly and set unit-cost targets as revenue scales.",
                "expected_implication": "Estimate: Even a 5% efficiency gain meaningfully expands net operating margin.",
            }
        )

    if not recs:
        recs.append(
            {
                "priority": "Low",
                "module": "Data Quality",
                "title": "Upload additional datasets for deeper recommendations",
                "explanation": "Current analysis has insufficient cross-module data to generate high-confidence business recommendations.",
                "supporting_metrics": {},
                "source_dataset": "workspace",
                "suggested_action": "Upload sales transactions, customer reviews, marketing campaigns, and operating expenses CSV files.",
                "expected_implication": "Enables grounded sentiment, margin, ROAS, and forecasting insights.",
            }
        )

    priority_rank = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    recs.sort(key=lambda r: priority_rank.get(r["priority"], 4))
    return recs
