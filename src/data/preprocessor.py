"""Feature preprocessing.

Provides a factory that builds a scikit-learn :class:`ColumnTransformer`
encoding the categorical campaign features and scaling the numeric ones. The
same transformer definition is reused by every model so the feature contract is
identical at train and inference time. Each model embeds the preprocessor in a
:class:`~sklearn.pipeline.Pipeline`, so persisting the pipeline persists the
fitted preprocessor too.
"""

from __future__ import annotations

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.data.schema import CATEGORICAL_FEATURES, FEATURE_COLUMNS, NUMERIC_FEATURES
from src.exceptions import DataValidationError
from src.logger import get_logger

logger = get_logger(__name__)


def build_preprocessor() -> ColumnTransformer:
    """Build an (unfitted) preprocessing transformer for campaign features.

    Returns:
        A :class:`~sklearn.compose.ColumnTransformer` that one-hot encodes
        categorical columns and standard-scales numeric columns.
    """
    categorical = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    numeric = StandardScaler()

    return ColumnTransformer(
        transformers=[
            ("categorical", categorical, CATEGORICAL_FEATURES),
            ("numeric", numeric, NUMERIC_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def ensure_feature_frame(data: pd.DataFrame | dict) -> pd.DataFrame:
    """Coerce input to a feature-only DataFrame with the expected columns.

    Accepts either a single record (``dict``) or a :class:`pandas.DataFrame`
    and returns a frame containing exactly :data:`FEATURE_COLUMNS` in order.

    Raises:
        DataValidationError: If any required feature column is missing.
    """
    if isinstance(data, dict):
        df = pd.DataFrame([data])
    elif isinstance(data, pd.DataFrame):
        df = data.copy()
    else:  # pragma: no cover - defensive
        raise DataValidationError(
            f"Unsupported input type for features: {type(data)!r}"
        )

    missing = set(FEATURE_COLUMNS) - set(df.columns)
    if missing:
        raise DataValidationError(
            f"Input missing required feature columns: {sorted(missing)}"
        )
    return df[FEATURE_COLUMNS]
