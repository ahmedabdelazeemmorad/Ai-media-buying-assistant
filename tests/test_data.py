"""Tests for data generation, loading and preprocessing."""

from __future__ import annotations

import pandas as pd
import pytest

from src.data.data_generator import generate_campaign_data
from src.data.data_loader import DataLoader
from src.data.preprocessor import build_preprocessor, ensure_feature_frame
from src.data.schema import ALL_TARGET_COLUMNS, FEATURE_COLUMNS
from src.exceptions import DataLoadError, DataValidationError


def test_generate_has_all_columns():
    df = generate_campaign_data(n_rows=100, seed=1)
    assert len(df) == 100
    for col in FEATURE_COLUMNS + ALL_TARGET_COLUMNS:
        assert col in df.columns


def test_generate_is_reproducible():
    a = generate_campaign_data(n_rows=50, seed=123)
    b = generate_campaign_data(n_rows=50, seed=123)
    pd.testing.assert_frame_equal(a, b)


def test_generated_targets_are_non_negative():
    df = generate_campaign_data(n_rows=200, seed=2)
    assert (df["ctr"] >= 0).all()
    assert (df["cpc"] > 0).all()
    assert (df[["likes", "comments", "shares", "conversions"]] >= 0).all().all()


def test_loader_generates_when_missing(tmp_path):
    path = tmp_path / "campaigns.csv"
    df = DataLoader(path).load(generate_if_missing=True)
    assert path.exists()
    assert not df.empty


def test_loader_raises_when_missing_and_disabled(tmp_path):
    with pytest.raises(DataLoadError):
        DataLoader(tmp_path / "nope.csv").load(generate_if_missing=False)


def test_loader_validates_columns(tmp_path):
    path = tmp_path / "bad.csv"
    pd.DataFrame({"platform": ["Facebook"]}).to_csv(path, index=False)
    with pytest.raises(DataValidationError):
        DataLoader(path).load()


def test_preprocessor_fit_transform_shape():
    df = generate_campaign_data(n_rows=100, seed=3)
    pre = build_preprocessor()
    transformed = pre.fit_transform(df[FEATURE_COLUMNS])
    assert transformed.shape[0] == 100
    # One-hot expansion means more columns than raw features.
    assert transformed.shape[1] > len(FEATURE_COLUMNS)


def test_ensure_feature_frame_from_dict(sample_campaign):
    frame = ensure_feature_frame(sample_campaign)
    assert list(frame.columns) == FEATURE_COLUMNS
    assert len(frame) == 1


def test_ensure_feature_frame_missing_column():
    with pytest.raises(DataValidationError):
        ensure_feature_frame({"platform": "Facebook"})
