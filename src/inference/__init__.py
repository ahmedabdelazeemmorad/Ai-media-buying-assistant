"""Inference package — loads trained models and serves predictions."""

from src.inference.predictor import CampaignPredictor, PredictionResult

__all__ = ["CampaignPredictor", "PredictionResult"]
