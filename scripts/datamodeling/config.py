"""Run-time configuration.

Two small frozen dataclasses describe *what* is being modelled
(:class:`LeagueInfo`) and *where* data lives (:class:`PipelineConfig`).
Nothing else in the package reads paths or league metadata from globals, so
the same code can model another league that ships files with the same layout.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_INPUT_DIR = Path("../../data/processed/clean")
DEFAULT_OUTPUT_DIR = Path("../../data/processed/modeled")


@dataclass(frozen=True)
class LeagueInfo:
    """Descriptive metadata for the league being modelled.

    Attributes
    ----------
    code:
        Short league code (e.g. ``"EPL"``). Also seeds deterministic IDs, so
        two leagues never collide on surrogate keys.
    name:
        Full league name.
    country:
        Country the league is played in.
    file_prefix:
        Prefix shared by every input file, e.g. ``"epl"`` for
        ``epl_matches.csv``.
    """

    code: str = "EPL"
    name: str = "English Premier League"
    country: str = "England"
    file_prefix: str = "epl"


@dataclass(frozen=True)
class PipelineConfig:
    """Everything a pipeline run needs to know.

    Attributes
    ----------
    input_dir:
        Directory containing the cleaned source CSVs.
    output_dir:
        Directory the modelled tables are written to (created if missing).
    league:
        League metadata, see :class:`LeagueInfo`.
    strict:
        If ``True`` (default) any model-integrity violation (duplicate grain,
        orphaned foreign key, ...) raises; if ``False`` it is only logged.
    """

    input_dir: Path = DEFAULT_INPUT_DIR
    output_dir: Path = DEFAULT_OUTPUT_DIR
    league: LeagueInfo = field(default_factory=LeagueInfo)
    strict: bool = True

    def __post_init__(self) -> None:
        # Accept plain strings from callers / CLI while storing Paths.
        object.__setattr__(self, "input_dir", Path(self.input_dir))
        object.__setattr__(self, "output_dir", Path(self.output_dir))
