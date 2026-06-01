"""Tests for platform integrations and the ETL pipeline."""

from __future__ import annotations

from src.data.schema import ALL_TARGET_COLUMNS, FEATURE_COLUMNS
from src.integrations import build_clients, get_client
from src.integrations.registry import _CLIENTS


def test_all_platforms_registered():
    assert set(_CLIENTS) == {"meta", "google", "instagram", "tiktok"}


def test_mock_client_returns_normalised_records():
    client = get_client("meta", mock=True)
    records = client.fetch_campaigns(limit=20)
    assert len(records) == 20
    rec = records[0].to_dict()
    for col in FEATURE_COLUMNS + ALL_TARGET_COLUMNS:
        assert col in rec
    assert rec["source"] == "meta"
    assert rec["platform"] == "Facebook"


def test_build_clients_defaults_to_all():
    clients = build_clients(mock=True)
    assert {c.source for c in clients} == {"meta", "google", "instagram", "tiktok"}


def test_etl_loads_into_db(isolated_db):
    from src.db.base import session_scope
    from src.db.repository import count_campaign_records, load_campaign_dataframe
    from src.etl import ETLPipeline

    result = ETLPipeline(sources=["meta", "google"]).run(limit=80, auto_train=False)
    assert result.extracted == 160
    assert result.per_source["meta"] == 80
    with session_scope() as s:
        assert count_campaign_records(s) >= 160
        df = load_campaign_dataframe(s, source="meta")
    assert not df.empty
    assert set(FEATURE_COLUMNS).issubset(df.columns)


def test_etl_upsert_is_idempotent(isolated_db):
    from src.db.base import session_scope
    from src.db.repository import count_campaign_records
    from src.etl import ETLPipeline

    ETLPipeline(sources=["tiktok"]).run(limit=50, auto_train=False)
    with session_scope() as s:
        first = count_campaign_records(s)
    # Re-running the same source should update, not duplicate.
    ETLPipeline(sources=["tiktok"]).run(limit=50, auto_train=False)
    with session_scope() as s:
        second = count_campaign_records(s)
    assert second == first
