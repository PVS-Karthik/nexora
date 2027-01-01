"""Automated analysis pipeline, history, progress status, and financial scenario endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..auth import get_current_user
from ..db import get_conn, json_loads
from ..schemas import AnalysisRunRequest, ScenarioRequest
from ..services.financial import run_financial_scenario
from ..services.pipeline import execute_analysis_pipeline

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


def _load_full_run(run_id: int, user_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM analysis_runs WHERE id = ? AND user_id = ?", (run_id, user_id)).fetchone()
        if not row:
            return None
        recs = [
            {
                "id": r["id"],
                "priority": r["priority"],
                "module": r["module"],
                "title": r["title"],
                "explanation": r["explanation"],
                "supporting_metrics": json_loads(r["supporting_metrics_json"], {}),
                "source_dataset": r["source_dataset"],
                "suggested_action": r["suggested_action"],
                "expected_implication": r["expected_implication"],
            }
            for r in conn.execute("SELECT * FROM recommendations WHERE analysis_run_id = ? ORDER BY id ASC", (run_id,)).fetchall()
        ]
    return {
        "id": row["id"],
        "business_id": row["business_id"],
        "status": row["status"],
        "current_stage": row["current_stage"],
        "progress_pct": row["progress_pct"],
        "stages": json_loads(row["stages_json"], []),
        "filters": json_loads(row["filters_json"], {}),
        "summary": json_loads(row["summary_json"], {}),
        "results": json_loads(row["results_json"], {}),
        "recommendations": recs,
        "started_at": row["started_at"],
        "completed_at": row["completed_at"],
    }


@router.post("/run")
def run_analysis(payload: AnalysisRunRequest, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        biz = conn.execute("SELECT id FROM businesses WHERE id = ? AND user_id = ?", (payload.business_id, user["id"])).fetchone()
    if not biz:
        raise HTTPException(status_code=404, detail="Business workspace not found.")

    filters = {
        k: v
        for k, v in {
            "date_from": payload.date_from,
            "date_to": payload.date_to,
            "category": payload.category,
            "product": payload.product,
            "segment": payload.segment,
        }.items()
        if v
    }
    return execute_analysis_pipeline(
        business_id=payload.business_id,
        user_id=user["id"],
        filters=filters,
        horizon_months=payload.forecast_horizon_months,
    )


@router.get("/latest")
def get_latest_analysis(business_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM analysis_runs WHERE business_id = ? AND user_id = ? ORDER BY id DESC LIMIT 1",
            (business_id, user["id"]),
        ).fetchone()
    if not row:
        return {"run": None}
    return {"run": _load_full_run(int(row["id"]), user["id"])}


@router.get("/history")
def list_history(business_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = [
            {
                "id": r["id"],
                "status": r["status"],
                "current_stage": r["current_stage"],
                "progress_pct": r["progress_pct"],
                "filters": json_loads(r["filters_json"], {}),
                "summary": json_loads(r["summary_json"], {}),
                "started_at": r["started_at"],
                "completed_at": r["completed_at"],
            }
            for r in conn.execute(
                "SELECT * FROM analysis_runs WHERE business_id = ? AND user_id = ? ORDER BY id DESC LIMIT 20",
                (business_id, user["id"]),
            ).fetchall()
        ]
    return {"runs": rows}


@router.get("/status/{run_id}")
def get_run_status(run_id: int, user: dict = Depends(get_current_user)):
    run = _load_full_run(run_id, user["id"])
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    return run


@router.post("/financial/scenario")
def financial_scenario(payload: ScenarioRequest, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM analysis_runs WHERE business_id = ? AND user_id = ? AND status = 'completed' ORDER BY id DESC LIMIT 1",
            (payload.business_id, user["id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Run a complete analysis first before simulating financial scenarios.")
    run = _load_full_run(int(row["id"]), user["id"])
    financial = (run or {}).get("results", {}).get("financial", {})
    if not financial.get("available"):
        raise HTTPException(status_code=400, detail="Financial baseline data is unavailable.")
    return run_financial_scenario(
        baseline=financial,
        selling_price_change_pct=payload.selling_price_change_pct,
        unit_cost_change_pct=payload.unit_cost_change_pct,
        marketing_budget_change_pct=payload.marketing_budget_change_pct,
        volume_change_pct=payload.volume_change_pct,
        opex_change_pct=payload.opex_change_pct,
    )
