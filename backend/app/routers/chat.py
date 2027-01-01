"""Grounded BI Chat Assistant endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..auth import get_current_user
from ..db import get_conn
from ..schemas import ChatRequest
from ..services.chat import answer_question
from .analysis import _load_full_run

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("")
def chat(payload: ChatRequest, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        biz = conn.execute("SELECT id, name FROM businesses WHERE id = ? AND user_id = ?", (payload.business_id, user["id"])).fetchone()
        if not biz:
            raise HTTPException(status_code=404, detail="Business workspace not found.")
        if payload.analysis_run_id:
            run_id = payload.analysis_run_id
        else:
            latest = conn.execute(
                "SELECT id FROM analysis_runs WHERE business_id = ? AND user_id = ? AND status = 'completed' ORDER BY id DESC LIMIT 1",
                (payload.business_id, user["id"]),
            ).fetchone()
            run_id = int(latest["id"]) if latest else None

    if not run_id:
        raise HTTPException(status_code=400, detail="Please run a complete analysis first so the assistant has grounded data.")

    run = _load_full_run(run_id, user["id"])
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")

    return answer_question(
        question=payload.question,
        results=run["results"],
        recommendations=run["recommendations"],
        business_name=biz["name"],
    )
