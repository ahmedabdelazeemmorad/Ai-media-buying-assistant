"""ETL package: extract from platforms, transform, load into the database."""

from src.etl.pipeline import ETLPipeline, ETLResult

__all__ = ["ETLPipeline", "ETLResult"]
