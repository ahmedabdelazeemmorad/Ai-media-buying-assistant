"""Model explainability (SHAP with a feature-importance fallback)."""

from src.explain.shap_explainer import ModelExplainer, ShapExplanation

__all__ = ["ModelExplainer", "ShapExplanation"]
