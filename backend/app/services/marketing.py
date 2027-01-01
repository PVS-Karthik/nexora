"""Marketing Intelligence module: spend, clicks, CTR, CVR, CPC, CPA, ROAS & trends."""
from __future__ import annotations

from typing import Any

import pandas as pd


def analyze_marketing(marketing_df: pd.DataFrame | None) -> dict[str, Any]:
    if marketing_df is None or marketing_df.empty or not {"channel", "spend"}.issubset(marketing_df.columns):
        return {
            "available": False,
            "reason": "Marketing campaigns CSV with 'channel' and 'spend' columns is required.",
        }

    df = marketing_df.copy()
    for col in ("spend", "impressions", "clicks", "conversions", "attributed_revenue"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        else:
            df[col] = 0.0

    total_spend = float(df["spend"].sum())
    total_impressions = int(df["impressions"].sum())
    total_clicks = int(df["clicks"].sum())
    total_conversions = int(df["conversions"].sum())
    has_rev_attr = bool("attributed_revenue" in marketing_df.columns and df["attributed_revenue"].sum() > 0)
    total_attr_rev = float(df["attributed_revenue"].sum()) if has_rev_attr else 0.0

    def calc_metrics(spend: float, imp: float, clicks: float, conv: float, rev: float) -> dict[str, float | None]:
        return {
            "spend": round(spend, 2),
            "impressions": int(imp),
            "clicks": int(clicks),
            "conversions": int(conv),
            "attributed_revenue": round(rev, 2) if has_rev_attr else None,
            "ctr_pct": round((clicks / imp) * 100, 2) if imp > 0 else 0.0,
            "cvr_pct": round((conv / clicks) * 100, 2) if clicks > 0 else 0.0,
            "cpc": round(spend / clicks, 2) if clicks > 0 else None,
            "cpa": round(spend / conv, 2) if conv > 0 else None,
            "roas": round(rev / spend, 2) if (has_rev_attr and spend > 0) else None,
        }

    overview = calc_metrics(total_spend, total_impressions, total_clicks, total_conversions, total_attr_rev)

    # Channel comparison
    by_channel: list[dict[str, Any]] = []
    for ch, sub in df.groupby("channel"):
        m = calc_metrics(
            float(sub["spend"].sum()),
            float(sub["impressions"].sum()),
            float(sub["clicks"].sum()),
            float(sub["conversions"].sum()),
            float(sub["attributed_revenue"].sum()),
        )
        m["channel"] = str(ch)
        m["spend_share_pct"] = round((float(sub["spend"].sum()) / total_spend) * 100, 1) if total_spend > 0 else 0.0
        by_channel.append(m)
    by_channel.sort(key=lambda x: (x["roas"] if x["roas"] is not None else -1), reverse=True)

    # Top/bottom campaigns
    by_campaign: list[dict[str, Any]] = []
    if "campaign_name" in df.columns:
        for cname, sub in df.groupby("campaign_name"):
            m = calc_metrics(
                float(sub["spend"].sum()),
                float(sub["impressions"].sum()),
                float(sub["clicks"].sum()),
                float(sub["conversions"].sum()),
                float(sub["attributed_revenue"].sum()),
            )
            m["campaign_name"] = str(cname)
            m["channel"] = str(sub["channel"].iloc[0])
            by_campaign.append(m)
        by_campaign.sort(key=lambda x: (x["roas"] if x["roas"] is not None else -1), reverse=True)

    # Monthly trend
    trend: list[dict[str, Any]] = []
    if "campaign_date" in df.columns:
        dt = pd.to_datetime(df["campaign_date"], errors="coerce")
        valid = df[dt.notna()].copy()
        if not valid.empty:
            valid["month"] = dt[dt.notna()].dt.to_period("M").astype(str)
            grp = valid.groupby("month").agg(
                spend=("spend", "sum"),
                conversions=("conversions", "sum"),
                clicks=("clicks", "sum"),
                attributed_revenue=("attributed_revenue", "sum"),
            ).reset_index().sort_values("month")
            for _, row in grp.iterrows():
                sp = float(row["spend"])
                rv = float(row["attributed_revenue"])
                trend.append(
                    {
                        "month": str(row["month"]),
                        "spend": round(sp, 2),
                        "conversions": int(row["conversions"]),
                        "clicks": int(row["clicks"]),
                        "attributed_revenue": round(rv, 2) if has_rev_attr else None,
                        "roas": round(rv / sp, 2) if (has_rev_attr and sp > 0) else None,
                    }
                )

    return {
        "available": True,
        "has_revenue_attribution": has_rev_attr,
        "overview": overview,
        "by_channel": by_channel,
        "top_campaigns": by_campaign[:10],
        "bottom_campaigns": list(reversed(by_campaign[-10:])) if len(by_campaign) > 0 else [],
        "trend": trend,
    }
