"""Automated PDF report generation, CSV exports, and saved reports endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from ..auth import get_current_user
from ..db import get_conn, row_to_dict
from ..schemas import SaveReportRequest
from ..services.reports import build_csv_bytes, build_pdf_report
from .analysis import _load_full_run

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("")
def list_saved_reports(business_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM saved_reports WHERE business_id = ? AND user_id = ? ORDER BY id DESC",
                (business_id, user["id"]),
            ).fetchall()
        ]
    return {"reports": rows}


@router.post("")
def save_report_entry(payload: SaveReportRequest, user: dict = Depends(get_current_user)):
    run = _load_full_run(payload.analysis_run_id, user["id"])
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO saved_reports (analysis_run_id, business_id, user_id, title, format) VALUES (?, ?, ?, ?, ?)",
            (run["id"], run["business_id"], user["id"], payload.title.strip(), payload.format),
        )
        row = row_to_dict(conn.execute("SELECT * FROM saved_reports WHERE id = ?", (int(cur.lastrowid),)).fetchone())
    return {"report": row}


@router.delete("/{report_id}")
def delete_saved_report(report_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM saved_reports WHERE id = ? AND user_id = ?", (report_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Saved report not found.")
        conn.execute("DELETE FROM saved_reports WHERE id = ?", (report_id,))
    return {"deleted": True}


@router.get("/pdf/{run_id}")
def download_pdf(run_id: int, user: dict = Depends(get_current_user)):
    run = _load_full_run(run_id, user["id"])
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    with get_conn() as conn:
        biz = row_to_dict(conn.execute("SELECT * FROM businesses WHERE id = ?", (run["business_id"],)).fetchone())
    if not biz:
        raise HTTPException(status_code=404, detail="Business not found.")

    pdf_bytes = build_pdf_report(biz, run, run["recommendations"])
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="nexora-report-run-{run_id}.pdf"'},
    )


@router.get("/csv/{run_id}/{table_name}")
def download_csv(run_id: int, table_name: str, user: dict = Depends(get_current_user)):
    run = _load_full_run(run_id, user["id"])
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    results = run["results"]
    table_map = {
        "top_products": results.get("overview", {}).get("top_products", []),
        "categories": results.get("overview", {}).get("top_categories", []),
        "sentiment_products": results.get("consumer", {}).get("by_product", []),
        "competitors": results.get("competitor", {}).get("table", []),
        "forecast": results.get("predictive", {}).get("forecast", []),
        "marketing_channels": results.get("marketing", {}).get("by_channel", []),
        "product_profitability": results.get("financial", {}).get("product_profitability", []),
        "recommendations": run["recommendations"],
    }
    if table_name not in table_map:
        raise HTTPException(status_code=400, detail=f"Unknown export table '{table_name}'. Allowed: {list(table_map.keys())}")
    data = build_csv_bytes(table_map[table_name])
    return Response(
        content=data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="nexora-{table_name}-run-{run_id}.csv"'},
    )
