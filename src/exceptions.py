"""Custom exception hierarchy for the AI Media Buying Assistant.

A single base class (:class:`MediaBuyingError`) lets callers catch every
domain error with one ``except`` clause while still allowing fine-grained
handling of specific failure modes.
"""

from __future__ import annotations


class MediaBuyingError(Exception):
    """Base class for all application-specific errors."""


class DataValidationError(MediaBuyingError):
    """Raised when input data fails schema or value validation."""


class DataLoadError(MediaBuyingError):
    """Raised when a dataset cannot be located or parsed."""


class ModelNotTrainedError(MediaBuyingError):
    """Raised when prediction is attempted on an untrained model."""


class ModelLoadError(MediaBuyingError):
    """Raised when a persisted model artifact cannot be loaded."""


class TrainingError(MediaBuyingError):
    """Raised when the training pipeline fails."""


class PredictionError(MediaBuyingError):
    """Raised when inference fails for a valid-looking input."""
