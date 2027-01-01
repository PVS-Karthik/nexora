"""Businesses router: CRUD + 1-click Load Demo Workspace (Nexora Electronics)."""
from __future__ import annotations

import json
import shutil

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import get_current_user
from ..config import DATASETS_DIR, UPLOAD_DIR
from ..db import get_conn, row_to_dict
from ..schemas import BusinessCreateRequest
from ..services.pipeline import execute_analysis_pipeline
from ..services.validation import read_and_validate_csv

router = APIRouter(prefix="/api/businesses", tags=["businesses"])

DEMO_FILES = {
    "products": "products.csv",
    "customers": "customers.csv",
    "sales": "sales_transactions.csv",
    "reviews": "customer_reviews.csv",
    "competitors": "competitors.csv",
    "marketing": "marketing_campaigns.csv",
    "expenses": "business_expenses.csv",
}


@router.get("")
def list_businesses(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT b.*,
                       (SELECT COUNT(*) FROM datasets d WHERE d.business_id = b.id) AS dataset_count,
                       (SELECT COUNT(*) FROM analysis_runs a WHERE a.business_id = b.id AND a.status = 'completed') AS analysis_count
                FROM businesses b
                WHERE b.user_id = ?
                ORDER BY b.is_demo DESC, b.id DESC
                """,
                (user["id"],),
            ).fetchall()
        ]
    return {"businesses": rows}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_business(payload: BusinessCreateRequest, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO businesses (user_id, name, industry, currency, description, is_demo) VALUES (?, ?, ?, ?, ?, 0)",
            (user["id"], payload.name.strip(), payload.industry.strip(), payload.currency.strip().upper(), payload.description.strip()),
        )
        bid = int(cur.lastrowid)
        row = row_to_dict(conn.execute("SELECT * FROM businesses WHERE id = ?", (bid,)).fetchone())
    return {"business": row}


@router.put("/{business_id}")
def update_business(business_id: int, payload: BusinessCreateRequest, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM businesses WHERE id = ? AND user_id = ?", (business_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Business not found.")
        conn.execute(
            "UPDATE businesses SET name = ?, industry = ?, currency = ?, description = ? WHERE id = ?",
            (payload.name.strip(), payload.industry.strip(), payload.currency.strip().upper(), payload.description.strip(), business_id),
        )
        updated = row_to_dict(conn.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone())
    return {"business": updated}


@router.delete("/{business_id}")
def delete_business(business_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM businesses WHERE id = ? AND user_id = ?", (business_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Business not found.")
        conn.execute("DELETE FROM businesses WHERE id = ?", (business_id,))
    return {"deleted": True}


@router.post("/load-demo-workspace")
def load_demo_workspace(run_analysis: bool = False, user: dict = Depends(get_current_user)):
    """Loads the fictional 'Nexora Electronics' business and all 7 consistent sample CSVs."""
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT * FROM businesses WHERE user_id = ? AND is_demo = 1 ORDER BY id DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
        if existing:
            business = dict(existing)
            ds_count = conn.execute("SELECT COUNT(*) FROM datasets WHERE business_id = ?", (business["id"],)).fetchone()[0]
        else:
            cur = conn.execute(
                """
                INSERT INTO businesses (user_id, name, industry, currency, description, is_demo)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (
                    user["id"],
                    "Nexora Electronics",
                    "Consumer Electronics Retail",
                    "INR",
                    "Fictional demonstration workspace featuring 18 months of internally consistent sales, reviews, competitors, campaigns, and expense data.",
                ),
            )
            business = dict(conn.execute("SELECT * FROM businesses WHERE id = ?", (int(cur.lastrowid),)).fetchone())
            ds_count = 0

    if ds_count == 0:
        biz_dir = UPLOAD_DIR / f"biz_{business['id']}"
        biz_dir.mkdir(parents=True, exist_ok=True)
        for dtype, fname in DEMO_FILES.items():
            src = DATASETS_DIR / fname
            if not src.exists():
                continue
            dst = biz_dir / fname
            shutil.copy2(src, dst)
            _, validation = read_and_validate_csv(dst, dtype)
            with get_conn() as conn:
                conn.execute(
                    """
                    INSERT INTO datasets (
                        business_id, user_id, dataset_type, original_filename, stored_path,
                        row_count, column_count, quality_score, validation_json, column_mapping_json, is_sample
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        business["id"],
                        user["id"],
                        dtype,
                        fname,
                        str(dst),
                        validation["row_count"],
                        validation["column_count"],
                        validation["quality_score"],
                        json.dumps(validation),
                        json.dumps(validation["mapping"]),
                    ),
                )

    analysis_result = None
    if run_analysis:
        analysis_result = execute_analysis_pipeline(business["id"], user["id"], filters={}, horizon_months=3)

    return {
        "business": business,
        "demo_notice": "Fictional demonstration data — Nexora Electronics (Jul 2025 – Dec 2026).",
        "analysis": analysis_result,
    }
