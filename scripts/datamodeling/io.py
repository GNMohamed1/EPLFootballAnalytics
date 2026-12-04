"""Reading source CSVs and writing modelled tables."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable, Mapping

import pandas as pd

from .exceptions import SchemaError
from .utils import require_columns

logger = logging.getLogger(__name__)


class SourceRepository:
    """Cached, validated access to the league's source files.

    Files are addressed by *stem* (the part after the league prefix), e.g.
    ``repo.read("matches")`` loads ``<input_dir>/<prefix>_matches.csv``. Each
    file is read from disk at most once; callers always receive a copy, so one
    builder can never mutate what another builder sees.

    On load, column names and text values are whitespace-stripped.
    """

    def __init__(self, input_dir: Path, file_prefix: str) -> None:
        self.input_dir = Path(input_dir)
        self.file_prefix = file_prefix
        self._cache: dict[str, pd.DataFrame] = {}

    def path(self, stem: str) -> Path:
        """Return the expected path for ``stem``."""
        return self.input_dir / f"{self.file_prefix}_{stem}.csv"

    def exists(self, stem: str) -> bool:
        """Whether the file for ``stem`` is present."""
        return self.path(stem).is_file()

    def read(self, stem: str, required: Iterable[str] = ()) -> pd.DataFrame:
        """Load a source file and verify it has the ``required`` columns.

        Raises
        ------
        SchemaError
            If the file does not exist or required columns are absent.
        """
        if stem not in self._cache:
            path = self.path(stem)
            if not path.is_file():
                raise SchemaError(f"Source file not found: {path}")
            df = pd.read_csv(path)
            df.columns = df.columns.str.strip()
            for col in df.columns:
                if pd.api.types.is_string_dtype(df[col]) or pd.api.types.is_object_dtype(df[col]):
                    df[col] = df[col].str.strip()
            logger.info("loaded %-34s %s", path.name, df.shape)
            self._cache[stem] = df
        df = self._cache[stem].copy()
        require_columns(df, required, self.path(stem).name)
        return df


def write_tables(tables: Mapping[str, pd.DataFrame], output_dir: Path) -> list[Path]:
    """Write each table to ``<output_dir>/<name>.csv``.

    The directory is created if needed. Unlike the original script, the
    DataFrame index is *not* written (it was an extra, meaningless column).

    Returns
    -------
    list[pathlib.Path]
        Paths written, in input order.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, df in tables.items():
        path = output_dir / f"{name}.csv"
        df.to_csv(path, index=False)
        logger.info("wrote %-30s %s", path.name, df.shape)
        written.append(path)
    return written
