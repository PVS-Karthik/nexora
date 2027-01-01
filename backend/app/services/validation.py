"""CSV validation, profiling, type detection, and intelligent column auto-mapping."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd

EXPECTED_SCHEMAS: dict[str, dict[str, list[str]]] = {
    "sales": {
        "required": ["order_date", "revenue"],
        "optional": [
            "order_id", "customer_id", "customer_segment", "city",
            "product_id", "product_name", "category", "quantity",
            "unit_price", "discount_pct", "cogs", "acquisition_channel",
        ],
    },
    "products": {
        "required": ["product_id", "product_name", "category", "unit_price"],
        "optional": ["unit_cost", "stock_qty", "launch_year", "active"],
    },
    "reviews": {
        "required": ["review_text"],
        "optional": ["review_id", "review_date", "customer_id", "product_id", "product_name", "category", "rating"],
    },
    "competitors": {
        "required": ["competitor_name", "product_name", "unit_price"],
        "optional": ["competitor_id", "category", "rating", "key_features", "positioning_note", "data_source"],
    },
    "marketing": {
        "required": ["channel", "spend"],
        "optional": ["campaign_id", "campaign_date", "campaign_name", "impressions", "clicks", "conversions", "attributed_revenue"],
    },
    "expenses": {
        "required": ["expense_category", "amount"],
        "optional": ["expense_id", "expense_date", "notes"],
    },
    "customers": {
        "required": ["customer_id"],
        "optional": ["customer_name", "email", "city", "segment", "signup_date"],
    },
}

COLUMN_SYNONYMS: dict[str, list[str]] = {
    "order_date": ["date", "sale_date", "transaction_date", "order_dt", "invoice_date"],
    "revenue": ["sales", "amount", "total", "total_revenue", "net_sales", "gross_sales"],
    "cogs": ["cost", "cost_of_goods", "total_cost", "unit_cost_total"],
    "product_name": ["product", "item", "item_name", "sku_name", "title"],
    "product_id": ["sku", "item_id", "prod_id"],
    "category": ["product_category", "dept", "department", "type"],
    "quantity": ["qty", "units", "units_sold"],
    "unit_price": ["price", "mrp", "selling_price"],
    "unit_cost": ["cost_price", "cogs_per_unit", "purchase_price"],
    "customer_id": ["cust_id", "buyer_id", "user_id"],
    "customer_segment": ["segment", "customer_type", "tier"],
    "review_text": ["review", "comment", "feedback", "text", "description"],
    "review_date": ["date", "created_at", "feedback_date"],
    "rating": ["stars", "score", "review_rating"],
    "competitor_name": ["competitor", "brand", "vendor", "company"],
    "channel": ["marketing_channel", "source", "platform", "medium"],
    "spend": ["cost", "budget", "ad_spend", "marketing_spend"],
    "campaign_date": ["date", "start_date", "month"],
    "attributed_revenue": ["revenue", "sales_revenue", "conv_value"],
    "expense_category": ["category", "cost_type", "type"],
    "expense_date": ["date", "billing_date", "month"],
    "amount": ["cost", "expense", "value", "total"],
}


def _normalize_col(col: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", col.strip().lower()).strip("_")


def auto_map_columns(columns: list[str], dataset_type: str) -> dict[str, str]:
    """Maps canonical Nexora field names -> actual CSV column names."""
    schema = EXPECTED_SCHEMAS.get(dataset_type, {"required": [], "optional": []})
    canonical_fields = schema["required"] + schema["optional"]
    norm_to_raw = {_normalize_col(c): c for c in columns}
    mapping: dict[str, str] = {}

    for field in canonical_fields:
        if field in norm_to_raw:
            mapping[field] = norm_to_raw[field]
            continue
        for alias in COLUMN_SYNONYMS.get(field, []):
            if alias in norm_to_raw and norm_to_raw[alias] not in mapping.values():
                mapping[field] = norm_to_raw[alias]
                break
    return mapping


def read_and_validate_csv(
    file_path: Path,
    dataset_type: str,
    custom_mapping: dict[str, str] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    if dataset_type not in EXPECTED_SCHEMAS:
        raise ValueError(f"Unsupported dataset type: {dataset_type}")

    try:
        df = pd.read_csv(file_path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        df = pd.read_csv(file_path, encoding="latin-1")
    except Exception as exc:
        raise ValueError(f"Could not parse CSV file: {exc}") from exc

    if df.empty or len(df.columns) == 0:
        raise ValueError("Uploaded CSV file is empty or has no header columns.")

    raw_columns = [str(c).strip() for c in df.columns]
    df.columns = raw_columns

    mapping = auto_map_columns(raw_columns, dataset_type)
    if custom_mapping:
        for k, v in custom_mapping.items():
            if v in raw_columns:
                mapping[k] = v

    schema = EXPECTED_SCHEMAS[dataset_type]
    missing_required = [f for f in schema["required"] if f not in mapping]

    duplicate_rows = int(df.duplicated().sum())
    total_cells = int(df.shape[0] * df.shape[1]) or 1
    missing_cells = int(df.isna().sum().sum())
    missing_pct = round((missing_cells / total_cells) * 100, 2)

    dtypes = {col: str(df[col].dtype) for col in raw_columns}
    missing_by_col = {col: int(df[col].isna().sum()) for col in raw_columns if int(df[col].isna().sum()) > 0}

    warnings: list[str] = []
    if missing_required:
        warnings.append(f"Missing required field mapping(s): {', '.join(missing_required)}.")
    if duplicate_rows > 0:
        warnings.append(f"Detected {duplicate_rows} duplicate row(s). Duplicates are flagged, not silently deleted.")
    if missing_pct > 5:
        warnings.append(f"Missing values represent {missing_pct}% of all cells.")

    # Numeric/date health checks on mapped columns
    numeric_issues: dict[str, int] = {}
    for field in ("revenue", "unit_price", "unit_cost", "cogs", "spend", "amount", "rating", "quantity"):
        if field in mapping:
            col = mapping[field]
            coerced = pd.to_numeric(df[col], errors="coerce")
            bad = int(coerced.isna().sum() - df[col].isna().sum())
            if bad > 0:
                numeric_issues[col] = bad
                warnings.append(f"Column '{col}' has {bad} non-numeric value(s).")

    date_issues: dict[str, int] = {}
    for field in ("order_date", "review_date", "campaign_date", "expense_date", "signup_date"):
        if field in mapping:
            col = mapping[field]
            parsed = pd.to_datetime(df[col], errors="coerce")
            bad = int(parsed.isna().sum() - df[col].isna().sum())
            if bad > 0:
                date_issues[col] = bad
                warnings.append(f"Column '{col}' has {bad} unparseable date(s).")

    penalty = (
        len(missing_required) * 20
        + min(15, duplicate_rows * 0.5)
        + min(20, missing_pct * 1.2)
        + min(15, sum(numeric_issues.values()) * 1.5)
        + min(10, sum(date_issues.values()) * 1.5)
    )
    quality_score = round(max(10.0, 100.0 - penalty), 1)

    preview_rows = df.head(8).fillna("").astype(str).to_dict(orient="records")

    validation = {
        "row_count": int(len(df)),
        "column_count": int(len(raw_columns)),
        "columns": raw_columns,
        "dtypes": dtypes,
        "duplicate_rows": duplicate_rows,
        "missing_cells": missing_cells,
        "missing_pct": missing_pct,
        "missing_by_col": missing_by_col,
        "missing_required": missing_required,
        "numeric_issues": numeric_issues,
        "date_issues": date_issues,
        "quality_score": quality_score,
        "warnings": warnings,
        "mapping": mapping,
        "expected_required": schema["required"],
        "expected_optional": schema["optional"],
        "preview": preview_rows,
    }
    return df, validation


def apply_mapping(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    """Returns a copy with canonical column names added without dropping originals."""
    out = df.copy()
    rename_map = {raw: canon for canon, raw in mapping.items() if raw in out.columns and raw != canon}
    if rename_map:
        out = out.rename(columns=rename_map)
    return out
