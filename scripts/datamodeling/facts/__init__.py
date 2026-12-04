"""Fact-table builders.

Every builder has the signature ``(repo, dims) -> DataFrame`` and is registered
in :data:`FACT_BUILDERS`. To add a new fact table: write a builder with that
signature, add its column order to ``schemas.py``, register it here and declare
its grain in ``integrity.py``.
"""

from __future__ import annotations

from typing import Callable

import pandas as pd

from ..dimensions import Dimensions
from ..io import SourceRepository
from .matches import build_fact_matches
from .player_stats import build_fact_player_goalkeeping, build_fact_player_season
from .standings import build_fact_standings, build_fact_team_home_away
from .team_stats import build_fact_team_goalkeeping, build_fact_team_season_stats

FactBuilder = Callable[[SourceRepository, Dimensions], pd.DataFrame]

#: Output table name -> builder.
FACT_BUILDERS: dict[str, FactBuilder] = {
    "fact_matches": build_fact_matches,
    "fact_standings": build_fact_standings,
    "fact_team_home_away": build_fact_team_home_away,
    "fact_team_season_stats": build_fact_team_season_stats,
    "fact_team_goalkeeping": build_fact_team_goalkeeping,
    "fact_player_season": build_fact_player_season,
    "fact_player_goalkeeping": build_fact_player_goalkeeping,
}

__all__ = ["FACT_BUILDERS", "FactBuilder"]
