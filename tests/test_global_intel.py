"""Automated tests for NEXORA v2.0 Global Real-Time Company Intelligence."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app import db as db_mod  # noqa: E402
from app.auth import ensure_demo_user  # noqa: E402
from app.global_intel.entity_resolution import resolve_or_create_company  # noqa: E402
from app.global_intel.events import ingest_corporate_event  # noqa: E402
from app.global_intel.intelligence import compute_freshness_label  # noqa: E402
from app.global_intel.providers import seed_providers  # noqa: E402
from app.global_intel.schema import init_global_tables  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_mod.set_db_path(Path(tmpdir) / "test_global.sqlite")
        db_mod.init_db()
        init_global_tables()
        seed_providers()
        ensure_demo_user()
        with TestClient(app) as tc:
            yield tc
        db_mod.set_db_path(None)


def test_entity_resolution_never_merges_by_similar_name_only(client: TestClient):
    # Two companies with similar names and DIFFERENT authoritative IDs must NOT merge!
    id1 = resolve_or_create_company({
        "canonical_name": "Acme Global Holdings",
        "country_code": "US",
        "identifiers": [{"id_type": "LEI", "id_value": "5493001KJTIIGC8Y1R12"}],
        "source_provider": "gleif",
    })
    id2 = resolve_or_create_company({
        "canonical_name": "Acme Global Holdings Ltd",
        "country_code": "GB",
        "identifiers": [{"id_type": "LEI", "id_value": "5493001KJTIIGC8Y1R99"}],
        "source_provider": "gleif",
    })
    assert id1 != id2

    # Same authoritative LEI MUST merge into the existing entity
    id3 = resolve_or_create_company({
        "canonical_name": "Acme Global Holdings Inc.",
        "industry": "Software",
        "identifiers": [{"id_type": "LEI", "id_value": "5493001KJTIIGC8Y1R12"}],
        "source_provider": "sec_edgar",
    })
    assert id3 == id1


def test_event_deduplication_and_freshness_labels(client: TestClient):
    cid = resolve_or_create_company({
        "canonical_name": "Dedup Test Corp",
        "country_code": "US",
        "identifiers": [{"id_type": "CIK", "id_value": "0009999999"}],
        "source_provider": "sec_edgar",
    })
    ev1 = ingest_corporate_event(
        company_id=cid,
        dedup_key="unique-test-key-001",
        event_category="Filing",
        importance="High",
        title="10-K Filed",
        description="Annual report.",
        source_provider="sec_edgar",
    )
    ev2 = ingest_corporate_event(
        company_id=cid,
        dedup_key="unique-test-key-001",
        event_category="Filing",
        importance="High",
        title="10-K Filed",
        description="Duplicate delivery.",
        source_provider="sec_edgar",
    )
    assert ev1 is not None
    assert ev2 is None  # strictly deduplicated!
    assert compute_freshness_label(None) == "Unavailable"
    assert compute_freshness_label("2020-01-01T00:00:00+00:00") == "Stale"
    assert compute_freshness_label(None, is_stream=True) == "Live stream"


def test_global_providers_watchlists_alerts_and_simulated_separation(client: TestClient):
    token = client.post("/api/auth/demo").json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Providers list & toggle
    prov = client.get("/api/global/providers", headers=headers)
    assert prov.status_code == 200
    keys = {p["provider_key"] for p in prov.json()["providers"]}
    assert {"gleif", "sec_edgar", "wikidata", "gdelt", "companies_house", "opencorporates", "market_data"}.issubset(keys)

    # Toggle provider off and back on
    off = client.patch("/api/global/providers/gdelt", headers=headers, json={"enabled": False})
    assert off.status_code == 200 and off.json()["provider"]["enabled"] == 0
    on = client.patch("/api/global/providers/gdelt", headers=headers, json={"enabled": True})
    assert on.status_code == 200 and on.json()["provider"]["enabled"] == 1

    # Create alert rule + watchlist + emit simulated demo event
    alert = client.post("/api/global/alerts", headers=headers, json={"event_category": "ALL", "min_importance": "Medium"})
    assert alert.status_code == 200

    sim = client.post("/api/global/demo/emit", headers=headers, json={})
    assert sim.status_code == 200
    assert sim.json()["event"]["is_simulated"] is True
    assert sim.json()["event"]["notifications_created"] >= 1

    # Strict separation: include_simulated=false MUST exclude simulated events!
    real_only = client.get("/api/global/activity?include_simulated=false", headers=headers)
    assert real_only.status_code == 200
    assert all(e["is_simulated"] == 0 for e in real_only.json()["events"])

    # Notifications received & mark all read
    notifs = client.get("/api/global/notifications", headers=headers)
    assert notifs.status_code == 200 and notifs.json()["unread_count"] >= 1
    client.post("/api/global/notifications/read-all", headers=headers)
    assert client.get("/api/global/notifications", headers=headers).json()["unread_count"] == 0

    # Real global search against official SEC EDGAR + GLEIF for Apple
    srch = client.get("/api/global/search?q=AAPL&enrich_live=true", headers=headers)
    assert srch.status_code == 200
    assert srch.json()["count"] >= 1
    apple_id = srch.json()["companies"][0]["id"]

    # Company profile endpoint
    prof = client.get(f"/api/global/companies/{apple_id}", headers=headers)
    assert prof.status_code == 200
    assert "field_freshness" in prof.json()
    assert "intelligence" in prof.json()
