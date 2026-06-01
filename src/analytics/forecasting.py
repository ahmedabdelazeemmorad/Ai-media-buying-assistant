"""Lightweight time-series forecasting.

Fits a linear trend plus optional weekly seasonality with scikit-learn (no
statsmodels dependency) and returns point forecasts with an approximate
confidence band derived from in-sample residuals. If ``statsmodels`` is
installed, it is used for a more robust Holt-Winters fit.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Forecast:
    """Forecast output."""

    history: list[float]
    forecast: list[float]
    lower: list[float]
    upper: list[float]
    method: str

    def to_dict(self) -> dict:
        return self.__dict__


def _seasonal_features(n: int, period: int = 7) -> np.ndarray:
    """Build trend + sin/cos seasonal design matrix for ``n`` timesteps."""
    t = np.arange(n)
    cols = [t]
    for k in (1, 2):
        cols.append(np.sin(2 * np.pi * k * t / period))
        cols.append(np.cos(2 * np.pi * k * t / period))
    return np.column_stack(cols)


def forecast_series(values: list[float] | pd.Series, periods: int = 14) -> Forecast:
    """Forecast ``periods`` future steps for a 1-D series.

    Args:
        values: Historical values (chronological).
        periods: Number of future steps to predict.
    """
    series = np.asarray(list(values), dtype=float)
    series = series[~np.isnan(series)]
    n = len(series)
    if n < 4:
        # Too short to fit — flat-line the last value.
        last = float(series[-1]) if n else 0.0
        return Forecast(
            history=series.tolist(),
            forecast=[last] * periods,
            lower=[last] * periods,
            upper=[last] * periods,
            method="naive",
        )

    # Try statsmodels Holt-Winters if available.
    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing

        seasonal = "add" if n >= 14 else None
        sp = 7 if seasonal else None
        model = ExponentialSmoothing(
            series, trend="add", seasonal=seasonal, seasonal_periods=sp
        ).fit()
        fc = np.asarray(model.forecast(periods))
        resid_std = float(np.std(series - model.fittedvalues))
        method = "holt-winters"
    except Exception:  # noqa: BLE001 - fall back to sklearn trend+seasonality
        X = _seasonal_features(n)
        reg = LinearRegression().fit(X, series)
        future_X = _seasonal_features(n + periods)[n:]
        fc = reg.predict(future_X)
        resid_std = float(np.std(series - reg.predict(X)))
        method = "linear-seasonal"

    band = 1.96 * resid_std
    fc = np.clip(fc, 0, None)
    return Forecast(
        history=series.round(4).tolist(),
        forecast=fc.round(4).tolist(),
        lower=np.clip(fc - band, 0, None).round(4).tolist(),
        upper=(fc + band).round(4).tolist(),
        method=method,
    )
