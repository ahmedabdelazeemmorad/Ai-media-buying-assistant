"""Dataset loading utilities.

Loads a campaign dataset from CSV, falling back to on-the-fly synthetic
generation if no file exists, and validates that all required columns are
present before handing the data to downstream pipelines.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import settings
from src.data.data_generator import generate_campaign_data
from src.data.schema import ALL_TARGET_COLUMNS, FEATURE_COLUMNS
from src.exceptions import DataLoadError, DataValidationError
from src.logger import get_logger

logger = get_logger(__name__)


class DataLoader:
    """Load and validate the campaign training dataset."""

    def __init__(self, data_path: Path | str | None = None) -> None:
        self.data_path: Path = (
            Path(data_path) if data_path is not None
            else settings.data_path / "campaigns.csv"
        )

    def load(self, generate_if_missing: bool = True) -> pd.DataFrame:
        """Load the dataset, optionally generating it if absent.

        Args:
            generate_if_missing: When ``True`` and the CSV does not exist,
                generate a synthetic dataset and persist it.

        Returns:
            A validated :class:`pandas.DataFrame`.

        Raises:
            DataLoadError: If the file is missing and generation is disabled,
                or if the CSV cannot be parsed.
        """
        if not self.data_path.exists():
            if not generate_if_missing:
                raise DataLoadError(f"Dataset not found at {self.data_path}")
            logger.warning(
                "No dataset at %s — generating a synthetic one.", self.data_path
            )
            df = generate_campaign_data()
            self.data_path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(self.data_path, index=False)
        else:
            try:
                df = pd.read_csv(self.data_path)
            except Exception as exc:  # noqa: BLE001 - re-raised as domain error
                raise DataLoadError(
                    f"Failed to read dataset {self.data_path}: {exc}"
                ) from exc
            logger.info("Loaded dataset %s shape=%s", self.data_path, df.shape)

        self._validate(df)
        return df

    @staticmethod
    def _validate(df: pd.DataFrame) -> None:
        """Ensure all feature and target columns are present."""
        required = set(FEATURE_COLUMNS) | set(ALL_TARGET_COLUMNS)
        missing = required - set(df.columns)
        if missing:
            raise DataValidationError(
                f"Dataset missing required columns: {sorted(missing)}"
            )
        if df.empty:
            raise DataValidationError("Dataset is empty.")
