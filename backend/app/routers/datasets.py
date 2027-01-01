"""Dataset upload, validation, preview, column mapping, and deletion endpoints."""
from __future__ import annotations

import json
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from ..auth import get_current_user
from ..config import MAX_UPLOAD_BYTES, UPLOAD_DIR
from ..db import get_conn, json_loads
from ..schemas import ColumnMappingUpdate
from ..services.validation import EXPECTED_SCHEMAS, read_and_validate_csv

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


def _verify_business_owner(business_id: int, user_id: int) -> None:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM businesses WHERE id = ? AND user_id = ?", (business_id, user_id)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Business workspace not found.")


@router.get("/schemas")
def get_schemas():
    return {"schemas": EXPECTED_SCHEMAS}


@router.get("")
def list_datasets(business_id: int, user: dict = Depends(get_current_user)):
    _verify_business_owner(business_id, user["id"])
    with get_conn() as conn:
        rows = [
            {
                "id": r["id"],
                "business_id": r["business_id"],
                "dataset_type": r["dataset_type"],
                "original_filename": r["original_filename"],
                "row_count": r["row_count"],
                "column_count": r["column_count"],
                "quality_score": r["quality_score"],
                "validation": json_loads(r["validation_json"], {}),
                "column_mapping": json_loads(r["column_mapping_json"], {}),
                "is_sample": bool(r["is_sample"]),
                "uploaded_at": r["uploaded_at"],
            }
            for r in conn.execute(
                "SELECT * FROM datasets WHERE business_id = ? AND user_id = ? ORDER BY id DESC",
                (business_id, user["id"]),
            ).fetchall()
        ]
    return {"datasets": rows}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    business_id: int = Form(...),
    dataset_type: str = Form(...),
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    _verify_business_owner(business_id, user["id"])
    dtype = dataset_type.strip().lower()
    if dtype not in EXPECTED_SCHEMAS:
        raise HTTPException(status_code=400, detail=f"Invalid dataset_type '{dtype}'. Allowed: {list(EXPECTED_SCHEMAS.keys())}")

    filename = Path(file.filename or "upload.csv").name
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File exceeds size limit ({MAX_UPLOAD_BYTES // (1024 * 1024)} MB).")

    # Basic check against binary executables masquerading as CSV
    if b"\x00" in content[:1024]:
        raise HTTPException(status_code=400, detail="Binary content detected. Please upload a valid UTF-8 CSV file.")

    biz_dir = UPLOAD_DIR / f"biz_{business_id}"
    biz_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{dtype}_{secrets.token_hex(6)}.csv"
    dst = biz_dir / safe_name
    dst.write_bytes(content)

    try:
        _, validation = read_and_validate_csv(dst, dtype)
    except ValueError as exc:
        dst.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO datasets (
                business_id, user_id, dataset_type, original_filename, stored_path,
                row_count, column_count, quality_score, validation_json, column_mapping_json, is_sample
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                business_id,
                user["id"],
                dtype,
                filename,
                str(dst),
                validation["row_count"],
                validation["column_count"],
                validation["quality_score"],
                json.dumps(validation),
                json.dumps(validation["mapping"]),
            ),
        )
        ds_id = int(cur.lastrowid)

    return {
        "dataset": {
            "id": ds_id,
            "business_id": business_id,
            "dataset_type": dtype,
            "original_filename": filename,
            "row_count": validation["row_count"],
            "column_count": validation["column_count"],
            "quality_score": validation["quality_score"],
            "validation": validation,
            "column_mapping": validation["mapping"],
            "is_sample": False,
        }
    }


@router.put("/{dataset_id}/mapping")
def update_mapping(dataset_id: int, payload: ColumnMappingUpdate, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, user["id"])).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    path = Path(row["stored_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored CSV file missing.")

    _, validation = read_and_validate_csv(path, row["dataset_type"], custom_mapping=payload.mapping)
    with get_conn() as conn:
        conn.execute(
            "UPDATE datasets SET quality_score = ?, validation_json = ?, column_mapping_json = ? WHERE id = ?",
            (validation["quality_score"], json.dumps(validation), json.dumps(validation["mapping"]), dataset_id),
        )
    return {"dataset_id": dataset_id, "validation": validation, "column_mapping": validation["mapping"]}


@router.delete("/{dataset_id}")
def delete_dataset(dataset_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT stored_path, is_sample FROM datasets WHERE id = ? AND user_id = ?", (dataset_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Dataset not found.")
        conn.execute("DELETE FROM datasets WHERE id = ?", (dataset_id,))
    Path(row["stored_path"]).unlink(missing_ok=True)
    return {"deleted": True}
