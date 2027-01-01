"""Manual competitor management endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import get_current_user
from ..db import get_conn, row_to_dict
from ..schemas import CompetitorCreateRequest

router = APIRouter(prefix="/api/competitors", tags=["competitors"])


@router.get("")
def list_competitors(business_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM competitors WHERE business_id = ? AND user_id = ? ORDER BY id DESC",
                (business_id, user["id"]),
            ).fetchall()
        ]
    return {"competitors": rows}


@router.post("", status_code=status.HTTP_201_CREATED)
def add_competitor(payload: CompetitorCreateRequest, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        biz = conn.execute("SELECT id FROM businesses WHERE id = ? AND user_id = ?", (payload.business_id, user["id"])).fetchone()
        if not biz:
            raise HTTPException(status_code=404, detail="Business workspace not found.")
        cur = conn.execute(
            """
            INSERT INTO competitors (
                business_id, user_id, competitor_name, product_name, category,
                unit_price, rating, key_features, positioning_note, data_source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Manual Entry')
            """,
            (
                payload.business_id,
                user["id"],
                payload.competitor_name.strip(),
                payload.product_name.strip(),
                payload.category.strip(),
                payload.unit_price,
                payload.rating,
                payload.key_features.strip(),
                payload.positioning_note.strip(),
            ),
        )
        row = row_to_dict(conn.execute("SELECT * FROM competitors WHERE id = ?", (int(cur.lastrowid),)).fetchone())
    return {"competitor": row}


@router.delete("/{competitor_id}")
def delete_competitor(competitor_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM competitors WHERE id = ? AND user_id = ?", (competitor_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Competitor entry not found.")
        conn.execute("DELETE FROM competitors WHERE id = ?", (competitor_id,))
    return {"deleted": True}
