"""Comprehensive pytest suite for NEXORA backend, analytics engines, auth, uploads & PDF/CSV."""
from __future__ import annotations

import io
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app import db as db_mod  # noqa: E402
from app.auth import ensure_demo_user  # noqa: E402
from app.main import app  # noqa: E402
from app.services.consumer import analyze_consumer, classify_sentiment  # noqa: E402
from app.services.decision import generate_recommendations  # noqa: E402
from app.services.financial import analyze_financial, run_financial_scenario  # noqa: E402
from app.services.predictive import analyze_predictive  # noqa: E402
from app.services.validation import read_and_validate_csv  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_mod.set_db_path(Path(tmpdir) / "test_nexora.sqlite")
        db_mod.init_db()
        ensure_demo_user()
        with TestClient(app) as tc:
            yield tc
        db_mod.set_db_path(None)


def test_health(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_sentiment_classification():
    lbl_pos, sc_pos = classify_sentiment("Excellent build quality and smooth performance!", 5)
    lbl_neg, sc_neg = classify_sentiment("Disappointed, overheating and poor battery backup", 1)
    assert lbl_pos == "Positive" and sc_pos > 0
    assert lbl_neg == "Negative" and sc_neg < 0


def test_predictive_handles_small_dataset():
    df = pd.DataFrame(
        {"order_date": ["2026-10-01", "2026-11-01"], "revenue": [10000, 12000], "quantity": [5, 6]}
    )
    out = analyze_predictive(df, horizon_months=3)
    assert out["available"] is True
    assert out["limited_data"] is True
    assert out["forecast"] == []
    assert "Only 2 month(s)" in out["limitation_note"]


def test_financial_and_scenario_math():
    sales = pd.DataFrame({"order_date": ["2026-10-01", "2026-11-01"], "revenue": [100000, 100000], "cogs": [60000, 60000], "quantity": [10, 10], "product_name": ["A", "A"]})
    exp = pd.DataFrame({"expense_date": ["2026-10-15"], "expense_category": ["Payroll"], "amount": [30000]})
    mkt = pd.DataFrame({"campaign_date": ["2026-10-01"], "channel": ["Search"], "spend": [10000]})
    fin = analyze_financial(sales, exp, mkt)
    assert fin["gross_profit"] == 80000.0
    assert fin["gross_margin_pct"] == 40.0
    assert fin["net_profit"] == 40000.0
    assert fin["break_even_revenue"] == 100000.0

    sc = run_financial_scenario(fin, selling_price_change_pct=10.0)
    assert sc["projected"]["revenue"] == 220000.0
    assert sc["delta"]["revenue"] == 20000.0


def test_csv_validation_flags_missing_required(tmp_path: Path):
    bad = tmp_path / "bad.csv"
    bad.write_text("col_a,col_b\n1,2\n", encoding="utf-8")
    _, val = read_and_validate_csv(bad, "sales")
    assert "order_date" in val["missing_required"]
    assert "revenue" in val["missing_required"]
    assert val["quality_score"] < 100


def test_full_end_to_end_demo_flow(client: TestClient):
    # 1. Protected route blocks unauth
    assert client.get("/api/businesses").status_code == 401

    # 2. Demo login
    demo = client.post("/api/auth/demo")
    assert demo.status_code == 200
    token = demo.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Load demo workspace + run complete automated analysis
    loaded = client.post("/api/businesses/load-demo-workspace?run_analysis=true", headers=headers)
    assert loaded.status_code == 200
    biz_id = loaded.json()["business"]["id"]
    run = loaded.json()["analysis"]
    assert run["status"] == "completed"
    assert run["progress_pct"] == 100
    assert run["results"]["overview"]["total_revenue"] > 0
    assert run["results"]["consumer"]["available"] is True
    assert run["results"]["competitor"]["available"] is True
    assert run["results"]["predictive"]["available"] is True
    assert run["results"]["predictive"]["metrics"] is not None  # holdout MAE/RMSE/MAPE
    assert run["results"]["marketing"]["available"] is True
    assert run["results"]["financial"]["available"] is True
    assert len(run["recommendations"]) >= 4

    # Verify our planted stories are genuinely detected from raw CSVs!
    titles = " ".join(r["title"] for r in run["recommendations"])
    assert "Edge Air" in titles or "Programmatic Display" in titles

    # 4. Grounded BI chat
    chat_res = client.post(
        "/api/chat",
        headers=headers,
        json={"business_id": biz_id, "question": "What are the most common customer complaints?"},
    )
    assert chat_res.status_code == 200
    assert "satisfaction index" in chat_res.json()["answer"].lower()

    # 5. Financial scenario endpoint
    sc_res = client.post(
        "/api/analysis/financial/scenario",
        headers=headers,
        json={"business_id": biz_id, "selling_price_change_pct": 5, "volume_change_pct": 0},
    )
    assert sc_res.status_code == 200
    assert sc_res.json()["delta"]["revenue"] > 0

    # 6. PDF & CSV report exports
    pdf = client.get(f"/api/reports/pdf/{run['id']}", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    csv_exp = client.get(f"/api/reports/csv/{run['id']}/top_products", headers=headers)
    assert csv_exp.status_code == 200
    assert "product_name" in csv_exp.text

    # 7. Upload invalid non-CSV rejected cleanly
    bad_up = client.post(
        "/api/datasets/upload",
        headers=headers,
        data={"business_id": str(biz_id), "dataset_type": "sales"},
        files={"file": ("evil.exe", io.BytesIO(b"\x00\x01binary"), "application/octet-stream")},
    )
    assert bad_up.status_code == 400

    # 8. Auth isolation — second user cannot read demo user's business
    reg = client.post(
        "/api/auth/register",
        json={"name": "Second User", "email": "other@nexora.test", "password": "Password123!"},
    )
    assert reg.status_code == 201
    other_headers = {"Authorization": f"Bearer {reg.json()['token']}"}
    assert client.get(f"/api/datasets?business_id={biz_id}", headers=other_headers).status_code == 404
    assert client.get(f"/api/reports/pdf/{run['id']}", headers=other_headers).status_code == 404
