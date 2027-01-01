"""Financial Intelligence module: revenue, COGS, gross/net margins,
product profitability, break-even analysis, and interactive scenario modeling.
"""
from __future__ import annotations

from typing import Any

import pandas as pd


def analyze_financial(
    sales_df: pd.DataFrame | None,
    expenses_df: pd.DataFrame | None,
    marketing_df: pd.DataFrame | None,
    products_df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    if sales_df is None or sales_df.empty or "revenue" not in sales_df.columns:
        return {
            "available": False,
            "reason": "Sales transactions CSV with a 'revenue' column is required for Financial Intelligence.",
        }

    sdf = sales_df.copy()
    sdf["revenue"] = pd.to_numeric(sdf["revenue"], errors="coerce").fillna(0.0)
    sdf["quantity"] = pd.to_numeric(sdf["quantity"], errors="coerce").fillna(1.0) if "quantity" in sdf.columns else 1.0

    # Derive COGS directly or join from product catalogue
    has_cogs = bool("cogs" in sdf.columns and float(pd.to_numeric(sdf["cogs"], errors="coerce").fillna(0.0).sum()) > 0)
    if has_cogs:
        sdf["cogs"] = pd.to_numeric(sdf["cogs"], errors="coerce").fillna(0.0)
    elif products_df is not None and {"product_id", "unit_cost"}.issubset(products_df.columns) and "product_id" in sdf.columns:
        cost_map = dict(zip(products_df["product_id"].astype(str), pd.to_numeric(products_df["unit_cost"], errors="coerce").fillna(0.0)))
        sdf["cogs"] = sdf["product_id"].astype(str).map(cost_map).fillna(0.0) * sdf["quantity"]
        has_cogs = bool(float(sdf["cogs"].sum()) > 0)
    else:
        sdf["cogs"] = 0.0

    total_revenue = float(sdf["revenue"].sum())
    total_units = float(sdf["quantity"].sum())
    total_cogs = float(sdf["cogs"].sum()) if has_cogs else None
    gross_profit = (total_revenue - total_cogs) if total_cogs is not None else None
    gross_margin_pct = round((gross_profit / total_revenue) * 100, 2) if (gross_profit is not None and total_revenue > 0) else None

    # Operating expenses
    opex_breakdown: list[dict[str, Any]] = []
    total_opex = 0.0
    has_opex = False
    if expenses_df is not None and not expenses_df.empty and {"expense_category", "amount"}.issubset(expenses_df.columns):
        edf = expenses_df.copy()
        edf["amount"] = pd.to_numeric(edf["amount"], errors="coerce").fillna(0.0)
        total_opex = float(edf["amount"].sum())
        has_opex = total_opex > 0
        for cat, sub in edf.groupby("expense_category"):
            amt = float(sub["amount"].sum())
            opex_breakdown.append(
                {"category": str(cat), "amount": round(amt, 2), "share_pct": round((amt / total_opex) * 100, 1) if total_opex > 0 else 0.0}
            )
        opex_breakdown.sort(key=lambda x: x["amount"], reverse=True)

    # Marketing spend
    marketing_spend = 0.0
    if marketing_df is not None and not marketing_df.empty and "spend" in marketing_df.columns:
        marketing_spend = float(pd.to_numeric(marketing_df["spend"], errors="coerce").fillna(0.0).sum())

    total_fixed_costs = total_opex + marketing_spend
    net_profit = (gross_profit - total_fixed_costs) if (gross_profit is not None and (has_opex or marketing_spend > 0)) else None
    net_margin_pct = round((net_profit / total_revenue) * 100, 2) if (net_profit is not None and total_revenue > 0) else None

    # Break-even calculation (traceable formula: Fixed Costs / Gross Margin Ratio)
    avg_unit_price = (total_revenue / total_units) if total_units > 0 else 0.0
    avg_unit_cost = (total_cogs / total_units) if (total_cogs is not None and total_units > 0) else 0.0
    contribution_per_unit = avg_unit_price - avg_unit_cost
    break_even_units = (
        int(round(total_fixed_costs / contribution_per_unit))
        if (has_cogs and total_fixed_costs > 0 and contribution_per_unit > 0)
        else None
    )
    break_even_revenue = (
        round(total_fixed_costs / (gross_margin_pct / 100), 2)
        if (gross_margin_pct and gross_margin_pct > 0 and total_fixed_costs > 0)
        else None
    )

    # Product profitability
    product_profitability: list[dict[str, Any]] = []
    if "product_name" in sdf.columns:
        for pname, sub in sdf.groupby("product_name"):
            r = float(sub["revenue"].sum())
            c = float(sub["cogs"].sum()) if has_cogs else None
            gp = (r - c) if c is not None else None
            gm = round((gp / r) * 100, 1) if (gp is not None and r > 0) else None
            product_profitability.append(
                {
                    "product_name": str(pname),
                    "category": str(sub["category"].iloc[0]) if "category" in sub.columns else "General",
                    "units": int(sub["quantity"].sum()),
                    "revenue": round(r, 2),
                    "cogs": round(c, 2) if c is not None else None,
                    "gross_profit": round(gp, 2) if gp is not None else None,
                    "gross_margin_pct": gm,
                }
            )
        product_profitability.sort(key=lambda x: (x["gross_profit"] if x["gross_profit"] is not None else x["revenue"]), reverse=True)

    # Monthly P&L trend
    monthly_pnl: list[dict[str, Any]] = []
    if "order_date" in sdf.columns:
        dt = pd.to_datetime(sdf["order_date"], errors="coerce")
        valid = sdf[dt.notna()].copy()
        if not valid.empty:
            valid["month"] = dt[dt.notna()].dt.to_period("M").astype(str)
            rev_m = valid.groupby("month").agg(revenue=("revenue", "sum"), cogs=("cogs", "sum"))
            opex_m = {}
            if expenses_df is not None and {"expense_date", "amount"}.issubset(expenses_df.columns):
                edt = pd.to_datetime(expenses_df["expense_date"], errors="coerce")
                ev = expenses_df[edt.notna()].copy()
                ev["month"] = edt[edt.notna()].dt.to_period("M").astype(str)
                opex_m = ev.groupby("month")["amount"].sum().to_dict()
            mkt_m = {}
            if marketing_df is not None and {"campaign_date", "spend"}.issubset(marketing_df.columns):
                mdt = pd.to_datetime(marketing_df["campaign_date"], errors="coerce")
                mv = marketing_df[mdt.notna()].copy()
                mv["month"] = mdt[mdt.notna()].dt.to_period("M").astype(str)
                mkt_m = mv.groupby("month")["spend"].sum().to_dict()

            for mo, row in rev_m.sort_index().iterrows():
                r = float(row["revenue"])
                c = float(row["cogs"]) if has_cogs else 0.0
                op = float(opex_m.get(mo, 0.0)) + float(mkt_m.get(mo, 0.0))
                gp = (r - c) if has_cogs else None
                np_val = (gp - op) if (gp is not None) else None
                monthly_pnl.append(
                    {
                        "month": str(mo),
                        "revenue": round(r, 2),
                        "cogs": round(c, 2) if has_cogs else None,
                        "gross_profit": round(gp, 2) if gp is not None else None,
                        "expenses": round(op, 2),
                        "net_profit": round(np_val, 2) if np_val is not None else None,
                    }
                )

    return {
        "available": True,
        "disclaimer": "Management estimates calculated from uploaded/sample data — not audited financial statements or professional accounting advice.",
        "has_cogs": has_cogs,
        "has_opex": has_opex,
        "total_revenue": round(total_revenue, 2),
        "total_units": int(total_units),
        "total_cogs": round(total_cogs, 2) if total_cogs is not None else None,
        "gross_profit": round(gross_profit, 2) if gross_profit is not None else None,
        "gross_margin_pct": gross_margin_pct,
        "total_opex": round(total_opex, 2),
        "marketing_spend": round(marketing_spend, 2),
        "total_fixed_costs": round(total_fixed_costs, 2),
        "net_profit": round(net_profit, 2) if net_profit is not None else None,
        "net_margin_pct": net_margin_pct,
        "avg_unit_price": round(avg_unit_price, 2),
        "avg_unit_cost": round(avg_unit_cost, 2) if has_cogs else None,
        "contribution_per_unit": round(contribution_per_unit, 2) if has_cogs else None,
        "break_even_units": break_even_units,
        "break_even_revenue": break_even_revenue,
        "opex_breakdown": opex_breakdown,
        "product_profitability": product_profitability,
        "monthly_pnl": monthly_pnl,
    }


def run_financial_scenario(
    baseline: dict[str, Any],
    selling_price_change_pct: float = 0.0,
    unit_cost_change_pct: float = 0.0,
    marketing_budget_change_pct: float = 0.0,
    volume_change_pct: float = 0.0,
    opex_change_pct: float = 0.0,
) -> dict[str, Any]:
    """Transparent what-if sensitivity analysis traceable directly to baseline inputs."""
    base_units = float(baseline.get("total_units") or 0)
    base_price = float(baseline.get("avg_unit_price") or 0)
    base_cost = float(baseline.get("avg_unit_cost") or 0)
    base_mkt = float(baseline.get("marketing_spend") or 0)
    base_opex = float(baseline.get("total_opex") or 0)

    new_units = base_units * (1 + volume_change_pct / 100.0)
    new_price = base_price * (1 + selling_price_change_pct / 100.0)
    new_cost = base_cost * (1 + unit_cost_change_pct / 100.0)
    new_mkt = base_mkt * (1 + marketing_budget_change_pct / 100.0)
    new_opex = base_opex * (1 + opex_change_pct / 100.0)

    proj_revenue = round(new_units * new_price, 2)
    proj_cogs = round(new_units * new_cost, 2)
    proj_gp = round(proj_revenue - proj_cogs, 2)
    proj_gm = round((proj_gp / proj_revenue) * 100, 2) if proj_revenue > 0 else 0.0
    proj_net = round(proj_gp - new_mkt - new_opex, 2)
    proj_nm = round((proj_net / proj_revenue) * 100, 2) if proj_revenue > 0 else 0.0

    base_rev = float(baseline.get("total_revenue") or 0)
    base_gp = float(baseline.get("gross_profit") or 0)
    base_net = float(baseline.get("net_profit") or 0)

    return {
        "assumptions": {
            "selling_price_change_pct": selling_price_change_pct,
            "unit_cost_change_pct": unit_cost_change_pct,
            "marketing_budget_change_pct": marketing_budget_change_pct,
            "volume_change_pct": volume_change_pct,
            "opex_change_pct": opex_change_pct,
        },
        "baseline": {
            "revenue": round(base_rev, 2),
            "gross_profit": round(base_gp, 2),
            "net_profit": round(base_net, 2),
            "gross_margin_pct": baseline.get("gross_margin_pct"),
            "net_margin_pct": baseline.get("net_margin_pct"),
        },
        "projected": {
            "units": int(round(new_units)),
            "revenue": proj_revenue,
            "cogs": proj_cogs,
            "gross_profit": proj_gp,
            "gross_margin_pct": proj_gm,
            "marketing_spend": round(new_mkt, 2),
            "opex": round(new_opex, 2),
            "net_profit": proj_net,
            "net_margin_pct": proj_nm,
        },
        "delta": {
            "revenue": round(proj_revenue - base_rev, 2),
            "gross_profit": round(proj_gp - base_gp, 2),
            "net_profit": round(proj_net - base_net, 2),
        },
        "note": "Scenario outputs are linear sensitivity estimates and do not account for price elasticity.",
    }
