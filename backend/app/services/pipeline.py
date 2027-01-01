"""Real staged automated analysis pipeline orchestrator."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from ..config import USE_HF_SENTIMENT
from ..db import get_conn, json_loads
from .competitor import analyze_competitors
from .consumer import analyze_consumer
from .decision import generate_recommendations
from .financial import analyze_financial
from .marketing import analyze_marketing
from .predictive import analyze_predictive
from .validation import apply_mapping


def _json_default(obj: Any) -> Any:
    if hasattr(obj, "item"):
        return obj.item()
    return str(obj)


def _update_stage(run_id: int, stage_name: str, pct: int, stages: list[dict[str, Any]], status: str = "running") -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE analysis_runs
            SET status = ?, current_stage = ?, progress_pct = ?, stages_json = ?
            WHERE id = ?
            """,
            (status, stage_name, pct, json.dumps(stages), run_id),
        )


def _load_dataset_frame(row: dict[str, Any]) -> pd.DataFrame | None:
    path = Path(row["stored_path"])
    if not path.exists():
        return None
    df = pd.read_csv(path, encoding="utf-8-sig")
    mapping = json_loads(row.get("column_mapping_json"), {})
    return apply_mapping(df, mapping)


def _apply_sales_filters(df: pd.DataFrame, filters: dict[str, Any]) -> pd.DataFrame:
    out = df.copy()
    if "order_date" in out.columns:
        dt = pd.to_datetime(out["order_date"], errors="coerce")
        if filters.get("date_from"):
            out = out[dt >= pd.to_datetime(filters["date_from"])]
            dt = pd.to_datetime(out["order_date"], errors="coerce")
        if filters.get("date_to"):
            out = out[dt <= pd.to_datetime(filters["date_to"])]
    if filters.get("category") and "category" in out.columns:
        out = out[out["category"] == filters["category"]]
    if filters.get("product") and "product_name" in out.columns:
        out = out[out["product_name"] == filters["product"]]
    if filters.get("segment") and "customer_segment" in out.columns:
        out = out[out["customer_segment"] == filters["segment"]]
    return out


def _compute_overview(sales_df: pd.DataFrame | None, financial: dict[str, Any], consumer: dict[str, Any]) -> dict[str, Any]:
    if sales_df is None or sales_df.empty or "revenue" not in sales_df.columns:
        return {"available": False, "total_revenue": 0, "total_orders": 0, "aov": 0, "customer_count": 0}

    sdf = sales_df.copy()
    sdf["revenue"] = pd.to_numeric(sdf["revenue"], errors="coerce").fillna(0.0)
    sdf["quantity"] = pd.to_numeric(sdf["quantity"], errors="coerce").fillna(1.0) if "quantity" in sdf.columns else 1.0

    total_rev = float(sdf["revenue"].sum())
    total_orders = int(sdf["order_id"].nunique()) if "order_id" in sdf.columns else int(len(sdf))
    aov = round(total_rev / total_orders, 2) if total_orders > 0 else 0.0
    cust_count = int(sdf["customer_id"].nunique()) if "customer_id" in sdf.columns else 0

    date_range = ""
    growth_pct = None
    revenue_trend: list[dict[str, Any]] = []
    if "order_date" in sdf.columns:
        dt = pd.to_datetime(sdf["order_date"], errors="coerce")
        valid = sdf[dt.notna()].copy()
        if not valid.empty:
            date_range = f"{dt[dt.notna()].min().date()} to {dt[dt.notna()].max().date()}"
            valid["month"] = dt[dt.notna()].dt.to_period("M").astype(str)
            mgrp = valid.groupby("month").agg(revenue=("revenue", "sum"), orders=("revenue", "count")).reset_index().sort_values("month")
            revenue_trend = [{"month": str(r["month"]), "revenue": round(float(r["revenue"]), 2), "orders": int(r["orders"])} for _, r in mgrp.iterrows()]
            if len(revenue_trend) >= 2:
                prev, curr = revenue_trend[-2]["revenue"], revenue_trend[-1]["revenue"]
                growth_pct = round(((curr - prev) / prev) * 100, 1) if prev > 0 else None

    top_products: list[dict[str, Any]] = []
    if "product_name" in sdf.columns:
        pgrp = sdf.groupby("product_name").agg(revenue=("revenue", "sum"), units=("quantity", "sum")).reset_index().sort_values("revenue", ascending=False)
        top_products = [
            {"product_name": str(r["product_name"]), "revenue": round(float(r["revenue"]), 2), "units": int(r["units"])}
            for _, r in pgrp.head(8).iterrows()
        ]

    top_categories: list[dict[str, Any]] = []
    if "category" in sdf.columns:
        cgrp = sdf.groupby("category")["revenue"].sum().reset_index().sort_values("revenue", ascending=False)
        top_categories = [
            {
                "category": str(r["category"]),
                "revenue": round(float(r["revenue"]), 2),
                "share_pct": round((float(r["revenue"]) / total_rev) * 100, 1) if total_rev > 0 else 0.0,
            }
            for _, r in cgrp.iterrows()
        ]

    # Collect available filter options from full sales frame
    return {
        "available": True,
        "date_range": date_range,
        "total_revenue": round(total_rev, 2),
        "total_orders": total_orders,
        "aov": aov,
        "gross_profit": financial.get("gross_profit"),
        "gross_margin_pct": financial.get("gross_margin_pct"),
        "net_profit": financial.get("net_profit"),
        "customer_count": cust_count,
        "sales_growth_mom_pct": growth_pct,
        "satisfaction_index": consumer.get("satisfaction_index") if consumer.get("available") else None,
        "avg_rating": consumer.get("avg_rating") if consumer.get("available") else None,
        "revenue_trend": revenue_trend,
        "top_products": top_products,
        "top_categories": top_categories,
    }


def execute_analysis_pipeline(
    business_id: int,
    user_id: int,
    filters: dict[str, Any],
    horizon_months: int = 3,
) -> dict[str, Any]:
    stage_names = [
        "Validating datasets",
        "Preparing data",
        "Analysing customers",
        "Evaluating business performance",
        "Generating forecasts",
        "Preparing recommendations",
        "Saving results",
    ]
    stages = [{"name": s, "status": "pending"} for s in stage_names]

    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO analysis_runs (business_id, user_id, status, current_stage, progress_pct, stages_json, filters_json)
            VALUES (?, ?, 'running', ?, 5, ?, ?)
            """,
            (business_id, user_id, stage_names[0], json.dumps(stages), json.dumps(filters)),
        )
        run_id = int(cur.lastrowid)

    def mark(idx: int, status_val: str = "done") -> None:
        stages[idx]["status"] = status_val
        pct = int(round(((idx + 1) / len(stages)) * 100))
        _update_stage(run_id, stage_names[min(idx, len(stage_names) - 1)], pct, stages, "completed" if idx == len(stages) - 1 else "running")

    # Stage 1: Validate datasets present
    with get_conn() as conn:
        ds_rows = [dict(r) for r in conn.execute("SELECT * FROM datasets WHERE business_id = ? ORDER BY id DESC", (business_id,)).fetchall()]
        manual_comps = [dict(r) for r in conn.execute("SELECT * FROM competitors WHERE business_id = ?", (business_id,)).fetchall()]
    latest_by_type: dict[str, dict[str, Any]] = {}
    for row in ds_rows:
        if row["dataset_type"] not in latest_by_type:
            latest_by_type[row["dataset_type"]] = row
    mark(0)

    # Stage 2: Load & apply filters
    frames: dict[str, pd.DataFrame | None] = {}
    for dtype in ("sales", "products", "reviews", "competitors", "marketing", "expenses", "customers"):
        frames[dtype] = _load_dataset_frame(latest_by_type[dtype]) if dtype in latest_by_type else None

    full_sales = frames.get("sales")
    filter_options = {
        "categories": sorted(full_sales["category"].dropna().astype(str).unique().tolist()) if full_sales is not None and "category" in full_sales.columns else [],
        "products": sorted(full_sales["product_name"].dropna().astype(str).unique().tolist()) if full_sales is not None and "product_name" in full_sales.columns else [],
        "segments": sorted(full_sales["customer_segment"].dropna().astype(str).unique().tolist()) if full_sales is not None and "customer_segment" in full_sales.columns else [],
    }
    sales_filtered = _apply_sales_filters(full_sales, filters) if full_sales is not None else None
    reviews_df = frames.get("reviews")
    if reviews_df is not None and filters.get("category") and "category" in reviews_df.columns:
        reviews_df = reviews_df[reviews_df["category"] == filters["category"]]
    if reviews_df is not None and filters.get("product") and "product_name" in reviews_df.columns:
        reviews_df = reviews_df[reviews_df["product_name"] == filters["product"]]
    mark(1)

    # Stage 3: Consumer Intelligence
    consumer = analyze_consumer(reviews_df, use_hf=USE_HF_SENTIMENT)
    mark(2)

    # Stage 4: Competitor + Marketing + Financial + Overview
    our_ratings = {
        p["product_name"]: float(p["avg_rating"])
        for p in (consumer.get("by_product") or [])
        if p.get("avg_rating") is not None
    }
    competitor = analyze_competitors(frames.get("competitors"), frames.get("products"), manual_comps, our_ratings)
    marketing = analyze_marketing(frames.get("marketing"))
    financial = analyze_financial(sales_filtered, frames.get("expenses"), frames.get("marketing"), frames.get("products"))
    overview = _compute_overview(sales_filtered, financial, consumer)
    mark(3)

    # Stage 5: Predictive BI
    predictive = analyze_predictive(sales_filtered, horizon_months=horizon_months)
    mark(4)

    # Stage 6: AI Decision Intelligence & alerts
    results = {
        "overview": overview,
        "consumer": consumer,
        "competitor": competitor,
        "predictive": predictive,
        "marketing": marketing,
        "financial": financial,
        "filter_options": filter_options,
        "datasets_summary": [
            {
                "dataset_type": k,
                "filename": v["original_filename"],
                "row_count": v["row_count"],
                "quality_score": v["quality_score"],
                "is_sample": bool(v["is_sample"]),
            }
            for k, v in latest_by_type.items()
        ],
    }
    recs = generate_recommendations(results)
    alerts = [
        {"priority": r["priority"], "title": r["title"], "module": r["module"]}
        for r in recs
        if r["priority"] in ("Critical", "High")
    ]
    results["alerts"] = alerts
    mark(5)

    # Stage 7: Persist run + recommendations (mark all stages done before final save)
    stages[-1]["status"] = "done"
    completed_at = datetime.now(timezone.utc).isoformat()
    summary = {
        "total_revenue": overview.get("total_revenue", 0),
        "total_orders": overview.get("total_orders", 0),
        "gross_margin_pct": financial.get("gross_margin_pct"),
        "satisfaction_index": consumer.get("satisfaction_index") if consumer.get("available") else None,
        "recommendations_count": len(recs),
        "datasets_used": len(latest_by_type),
    }

    with get_conn() as conn:
        conn.execute(
            """
            UPDATE analysis_runs
            SET status = 'completed', current_stage = 'Completed', progress_pct = 100,
                stages_json = ?, summary_json = ?, results_json = ?, completed_at = ?
            WHERE id = ?
            """,
            (json.dumps(stages, default=_json_default), json.dumps(summary, default=_json_default), json.dumps(results, default=_json_default), completed_at, run_id),
        )
        for r in recs:
            conn.execute(
                """
                INSERT INTO recommendations (
                    analysis_run_id, business_id, priority, module, title, explanation,
                    supporting_metrics_json, source_dataset, suggested_action, expected_implication
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    business_id,
                    r["priority"],
                    r["module"],
                    r["title"],
                    r["explanation"],
                    json.dumps(r["supporting_metrics"]),
                    r["source_dataset"],
                    r["suggested_action"],
                    r["expected_implication"],
                ),
            )

    return {
        "id": run_id,
        "business_id": business_id,
        "status": "completed",
        "progress_pct": 100,
        "stages": stages,
        "filters": filters,
        "summary": summary,
        "results": results,
        "recommendations": recs,
        "completed_at": completed_at,
    }
