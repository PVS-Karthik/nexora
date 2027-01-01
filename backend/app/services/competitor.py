"""Competitor Intelligence module: structured product, price & positioning comparison."""
from __future__ import annotations

from typing import Any

import pandas as pd


def analyze_competitors(
    competitors_df: pd.DataFrame | None,
    products_df: pd.DataFrame | None,
    manual_rows: list[dict[str, Any]] | None = None,
    our_product_ratings: dict[str, float] | None = None,
) -> dict[str, Any]:
    frames = []
    if competitors_df is not None and not competitors_df.empty:
        frames.append(competitors_df.copy())
    if manual_rows:
        frames.append(pd.DataFrame(manual_rows))

    if not frames:
        return {
            "available": False,
            "reason": "Upload a competitor CSV or add competitors manually to run Competitor Intelligence.",
        }

    cdf = pd.concat(frames, ignore_index=True)
    for col in ("unit_price", "rating"):
        if col in cdf.columns:
            cdf[col] = pd.to_numeric(cdf[col], errors="coerce")
    cdf = cdf.dropna(subset=["competitor_name", "unit_price"])
    if cdf.empty:
        return {"available": False, "reason": "No valid competitor entries with pricing found."}

    cdf["rating"] = cdf["rating"].fillna(4.0) if "rating" in cdf.columns else 4.0
    cdf["category"] = cdf["category"].fillna("General") if "category" in cdf.columns else "General"
    cdf["key_features"] = cdf["key_features"].fillna("") if "key_features" in cdf.columns else ""
    cdf["positioning_note"] = cdf["positioning_note"].fillna("") if "positioning_note" in cdf.columns else ""
    cdf["data_source"] = cdf["data_source"].fillna("Imported / Sample Data") if "data_source" in cdf.columns else "Imported / Sample Data"

    category_comparison: list[dict[str, Any]] = []
    advantages: list[str] = []
    weaknesses: list[str] = []
    positioning: list[dict[str, Any]] = []

    our_products_clean = pd.DataFrame()
    if products_df is not None and not products_df.empty and {"product_name", "category", "unit_price"}.issubset(products_df.columns):
        our_products_clean = products_df.copy()
        our_products_clean["unit_price"] = pd.to_numeric(our_products_clean["unit_price"], errors="coerce")
        our_products_clean = our_products_clean.dropna(subset=["unit_price"])

    categories = sorted(set(cdf["category"].astype(str).tolist()) | set(our_products_clean["category"].astype(str).tolist() if not our_products_clean.empty else []))
    for cat in categories:
        c_sub = cdf[cdf["category"] == cat]
        o_sub = our_products_clean[our_products_clean["category"] == cat] if not our_products_clean.empty else pd.DataFrame()
        comp_avg = round(float(c_sub["unit_price"].mean()), 2) if not c_sub.empty else None
        our_avg = round(float(o_sub["unit_price"].mean()), 2) if not o_sub.empty else None
        diff_pct = round(((our_avg - comp_avg) / comp_avg) * 100, 1) if comp_avg and our_avg else None
        category_comparison.append(
            {
                "category": cat,
                "our_avg_price": our_avg,
                "competitor_avg_price": comp_avg,
                "price_diff_pct": diff_pct,
                "our_sku_count": int(len(o_sub)),
                "competitor_sku_count": int(len(c_sub)),
                "competitor_avg_rating": round(float(c_sub["rating"].mean()), 2) if not c_sub.empty else None,
            }
        )
        if diff_pct is not None:
            if diff_pct <= -4:
                advantages.append(f"{cat}: Nexora average price is {abs(diff_pct)}% below competitor average (price advantage).")
            elif diff_pct >= 5:
                weaknesses.append(f"{cat}: Nexora average price is {diff_pct}% above competitor average — verify value differentiation.")

    # Positioning scatter dataset (price vs rating)
    for _, row in cdf.iterrows():
        positioning.append(
            {
                "name": str(row["product_name"]),
                "brand": str(row["competitor_name"]),
                "category": str(row["category"]),
                "price": float(row["unit_price"]),
                "rating": float(row["rating"]),
                "is_ours": False,
            }
        )
    if not our_products_clean.empty:
        rating_lookup = our_product_ratings or {}
        for _, row in our_products_clean.iterrows():
            pname = str(row["product_name"])
            r_val = rating_lookup.get(pname)
            if r_val is None:
                continue
            positioning.append(
                {
                    "name": pname,
                    "brand": "Nexora",
                    "category": str(row["category"]),
                    "price": float(row["unit_price"]),
                    "rating": float(r_val),
                    "is_ours": True,
                }
            )

    cols = ["competitor_name", "product_name", "category", "unit_price", "rating", "key_features", "positioning_note", "data_source"]
    if "id" in cdf.columns:
        cols.append("id")
    competitor_table = cdf[cols].where(pd.notna(cdf[cols]), None).to_dict(orient="records")

    return {
        "available": True,
        "data_notice": "Based strictly on uploaded/imported or sample demonstration datasets — no live web scraping performed.",
        "competitor_count": int(cdf["competitor_name"].nunique()),
        "competitor_products_count": int(len(cdf)),
        "category_comparison": category_comparison,
        "positioning": positioning,
        "advantages": advantages or ["Pricing broadly aligns with competitor averages across tracked categories."],
        "weaknesses": weaknesses or ["No major price-disadvantage flags detected in current dataset."],
        "table": competitor_table,
    }
