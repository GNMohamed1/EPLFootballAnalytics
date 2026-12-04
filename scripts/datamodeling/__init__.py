"""football_dwh - modular dimensional-modelling pipeline for league football data.

Quick start::

    from football_dwh import PipelineConfig, run_pipeline

    run_pipeline(PipelineConfig(input_dir="data/clean", output_dir="data/modeled"))

or from a shell::

    python -m football_dwh --input-dir data/clean --output-dir data/modeled
"""

from .config import LeagueInfo, PipelineConfig
from .exceptions import IntegrityError, PipelineError, SchemaError
from .pipeline import build_tables, run_pipeline

__version__ = "1.0.0"
__all__ = [
    "IntegrityError", "LeagueInfo", "PipelineConfig", "PipelineError",
    "SchemaError", "build_tables", "run_pipeline",
]
