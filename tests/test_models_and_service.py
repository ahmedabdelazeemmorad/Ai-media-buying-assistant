"""Integration tests: training, persistence, prediction and the service.

These rely on the session-scoped ``trained_model_dir`` fixture which trains all
four models on a small synthetic dataset into a temporary directory.
"""

from __future__ import annotations

import numpy as np
import pytest

from src.exceptions import ModelLoadError, ModelNotTrainedError
from src.inference.predictor import CampaignPredictor
from src.models import CTRModel
from src.service import MediaBuyingService


def test_untrained_model_raises(sample_campaign):
    with pytest.raises(ModelNotTrainedError):
        CTRModel().predict(sample_campaign)


def test_models_are_persisted(trained_model_dir):
    for name in ("ctr", "cpc", "engagement", "conversion"):
        assert (trained_model_dir / f"{name}_model.joblib").exists()


def test_predictor_loads_and_predicts(trained_model_dir, sample_campaign):
    predictor = CampaignPredictor(trained_model_dir).load()
    result = predictor.predict(sample_campaign)
    assert result.ctr >= 0
    assert result.cpc >= 0
    assert result.conversions >= 0
    assert result.engagement.total >= 0
    assert result.estimated_clicks > 0


def test_predictor_raises_when_models_missing(tmp_path, sample_campaign):
    predictor = CampaignPredictor(tmp_path)
    with pytest.raises(ModelLoadError):
        predictor.predict(sample_campaign)


def test_service_analyze_returns_full_bundle(trained_model_dir, sample_campaign):
    service = MediaBuyingService(trained_model_dir).load()
    analysis = service.analyze(sample_campaign)
    payload = analysis.to_dict()
    assert {"prediction", "score", "recommendations"} <= set(payload)
    assert 0 <= payload["score"]["score"] <= 100
    assert isinstance(payload["recommendations"], list)


def test_ctr_model_has_reasonable_fit(trained_model_dir):
    model = CTRModel.load(trained_model_dir)
    # R² is stored at evaluation time and persisted with the artifact.
    assert "r2" in model.metrics
    assert model.metrics["r2"] > 0.3  # signal is learnable on synthetic data


def test_prediction_batch_shape(trained_model_dir):
    import pandas as pd

    from src.data.data_generator import generate_campaign_data
    from src.data.schema import FEATURE_COLUMNS

    df = generate_campaign_data(n_rows=5, seed=9)[FEATURE_COLUMNS]
    preds = CTRModel.load(trained_model_dir).predict(df)
    assert preds.shape == (5, 1)
    assert np.all(preds >= 0)
