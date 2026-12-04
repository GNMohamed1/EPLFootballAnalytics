"""Pipeline orchestration: load -> build dimensions -> build facts -> validate -> write."""

from __future__ import annotations

import logging
from typing import Iterable

import pandas as pd

from .config import PipelineConfig
from .dimensions import build_dimensions
from .exceptions import PipelineError
from .facts import FACT_BUILDERS
from .integrity import validate_model
from .io import SourceRepository, write_tables

logger = logging.getLogger(__name__)


def build_tables(
    config: PipelineConfig, tables: Iterable[str] | None = None
) -> dict[str, pd.DataFrame]:
    """Build the dimensional model in memory (no files written).

    Parameters
    ----------
    config:
        Run configuration.
    tables:
        Optional subset of *fact* table names to build; dimensions are always
        built because facts depend on them. ``None`` builds everything.

    Returns
    -------
    dict[str, pandas.DataFrame]
        Dimensions first, then facts, keyed by output table name.

    Raises
    ------
    PipelineError
        On an unknown table name, missing/invalid source data, or (in strict
        mode) a model-integrity violation.
    """
    selected = list(FACT_BUILDERS) if tables is None else list(tables)
    unknown = sorted(set(selected) - set(FACT_BUILDERS))
    if unknown:
        raise PipelineError(f"Unknown table(s) {unknown}; choose from {sorted(FACT_BUILDERS)}")

    repo = SourceRepository(config.input_dir, config.league.file_prefix)
    dims = build_dimensions(repo, config.league)

    built = dims.as_tables()
    for name in FACT_BUILDERS:  # fixed order regardless of selection order
        if name in selected:
            built[name] = FACT_BUILDERS[name](repo, dims)
            logger.info("built %-26s %s", name, built[name].shape)

    validate_model(built, strict=config.strict)
    return built


def run_pipeline(
    config: PipelineConfig, tables: Iterable[str] | None = None
) -> dict[str, pd.DataFrame]:
    """Build the model and write every table to ``config.output_dir``.

    See :func:`build_tables` for parameters. Nothing is written unless the
    whole build (and, in strict mode, validation) succeeds.
    """
    built = build_tables(config, tables)
    write_tables(built, config.output_dir)
    return built
