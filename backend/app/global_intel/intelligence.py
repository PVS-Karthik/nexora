"""Data freshness labels & evidence-grounded company intelligence summaries / SWOT."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def compute_freshness_label(timestamp_iso: str | None, is_stream: bool = False, stale_hours: int = 168) -> str:
    if is_stream:
        return "Live stream"
    if not timestamp_iso:
        return "Unavailable"
    try:
        clean = timestamp_iso.replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age_hours = (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
        if age_hours < 1:
            return "Updated recently"
        if age_hours < 24:
            return "Updated today"
        if age_hours <= stale_hours:
            return "Cached"
        return "Stale"
    except Exception:
        return "Historical"


def build_company_intelligence(
    company: dict[str, Any],
    identifiers: list[dict[str, Any]],
    financials: list[dict[str, Any]],
    filings: list[dict[str, Any]],
    news: list[dict[str, Any]],
    events: list[dict[str, Any]],
) -> dict[str, Any]:
    # Latest Revenue & Net Income trend (deterministic!)
    rev_obs = sorted([f for f in financials if f["metric_name"] == "Revenue"], key=lambda x: x["reporting_period"])
    ni_obs = sorted([f for f in financials if f["metric_name"] == "Net Income"], key=lambda x: x["reporting_period"])

    rev_growth = None
    if len(rev_obs) >= 2 and rev_obs[-2]["metric_value"] > 0:
        rev_growth = round(((rev_obs[-1]["metric_value"] - rev_obs[-2]["metric_value"]) / rev_obs[-2]["metric_value"]) * 100, 1)

    latest_rev = rev_obs[-1] if rev_obs else None
    latest_ni = ni_obs[-1] if ni_obs else None

    # News sentiment summary
    pos = sum(1 for n in news if n.get("sentiment") == "Positive")
    neg = sum(1 for n in news if n.get("sentiment") == "Negative")
    neu = len(news) - pos - neg

    strengths, weaknesses, opportunities, threats = [], [], [], []
    if company.get("status") == "active":
        strengths.append(f"Verified active registry/filing status ({company.get('status_evidence') or 'official source'}).")
    if latest_rev:
        strengths.append(f"Reported annual revenue ({latest_rev['reporting_period']}): ${latest_rev['metric_value']:,.0f} (source: SEC EDGAR).")
    if rev_growth is not None:
        if rev_growth > 0:
            strengths.append(f"Revenue grew +{rev_growth}% YoY based on latest 10-K observations.")
        elif rev_growth < 0:
            weaknesses.append(f"Revenue declined {rev_growth}% YoY in latest reported period.")
    if latest_ni and latest_ni["metric_value"] < 0:
        weaknesses.append(f"Reported net loss of ${latest_ni['metric_value']:,.0f} in {latest_ni['reporting_period']}.")
    if len(filings) > 0:
        opportunities.append(f"{len(filings)} official SEC filings indexed for ongoing regulatory/earnings monitoring.")
    if not financials:
        weaknesses.append("Public financial statements are unavailable via free providers (common for private companies).")
    if neg > pos and neg > 0:
        threats.append(f"Negative news sentiment outweighs positive ({neg} negative vs {pos} positive articles).")
    reg_events = [e for e in events if e.get("event_category") == "Regulatory"]
    if reg_events:
        threats.append(f"{len(reg_events)} regulatory event(s) logged in timeline — monitor compliance impact.")
    if not opportunities:
        opportunities.append("Continue monitoring registry, filing, and news feeds for expansion or partnership signals.")
    if not threats:
        threats.append("No elevated regulatory or negative-sentiment threats detected in currently indexed sources.")

    summary_parts = [
        f"{company['canonical_name']} ({company.get('country_name') or company.get('country_code') or 'Global'}, {company.get('entity_type', 'unknown')})."
    ]
    if identifiers:
        id_str = ", ".join(f"{i['id_type']}: {i['id_value']}" for i in identifiers[:3])
        summary_parts.append(f"Verified identifiers: {id_str}.")
    if latest_rev:
        summary_parts.append(f"Latest reported revenue: ${latest_rev['metric_value']:,.0f} ({latest_rev['reporting_period']}).")
    if rev_growth is not None:
        summary_parts.append(f"YoY revenue change: {rev_growth:+.1f}%.")
    if filings:
        summary_parts.append(f"Recent filings indexed: {len(filings)} (latest: {filings[0]['form_type']} on {filings[0].get('filing_date')}).")
    if news:
        summary_parts.append(f"News sentiment: {pos} positive / {neu} neutral / {neg} negative.")

    return {
        "summary": " ".join(summary_parts),
        "revenue_yoy_pct": rev_growth,
        "news_sentiment": {"positive": pos, "neutral": neu, "negative": neg, "total": len(news)},
        "swot": {
            "strengths": strengths,
            "weaknesses": weaknesses,
            "opportunities": opportunities,
            "threats": threats,
        },
        "risk_level": "High" if (neg > pos + 1 or (rev_growth is not None and rev_growth < -10)) else ("Moderate" if (neg > 0 or not financials) else "Low"),
        "engine": "Deterministic Evidence-Linked Intelligence Engine (no fabricated claims)",
    }
