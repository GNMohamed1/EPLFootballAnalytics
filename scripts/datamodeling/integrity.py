"""Post-build validation of the dimensional model.

Three families of check run over the finished tables:

1. **Primary keys** - each dimension's key is unique and non-null.
2. **Grain** - each fact table is unique on the columns that define a row.
3. **Foreign keys** - every ``*_id`` in a fact exists in its dimension.

Only tables that were actually built are checked, so partial runs
(``--tables ...``) still validate cleanly.
"""

from __future__ import annotations

import logging
from typing import Mapping

import pandas as pd

from .exceptions import IntegrityError

logger = logging.getLogger(__name__)

#: Dimension -> primary-key column(s).
PRIMARY_KEYS: dict[str, list[str]] = {
    "dim_league": ["league_id"],
    "dim_season": ["season_id"],
    "dim_team": ["team_id"],
    "dim_referee": ["referee_id"],
    "dim_player": ["player_id"],
}

#: Fact -> columns that must be unique together (the table's grain).
GRAINS: dict[str, list[str]] = {
    "fact_matches": ["match_id"],
    "fact_standings": ["team_id", "season_id"],
    "fact_team_home_away": ["team_id", "season_id", "venue"],
    "fact_team_season_stats": ["team_id", "season_id", "perspective"],
    "fact_team_goalkeeping": ["team_id", "season_id", "perspective"],
    "fact_player_season": ["player_id", "team_id", "season_id"],
    "fact_player_goalkeeping": ["player_id", "team_id", "season_id"],
}

#: Foreign-key column name -> (dimension table, dimension key column).
FOREIGN_KEYS: dict[str, tuple[str, str]] = {
    "league_id": ("dim_league", "league_id"),
    "season_id": ("dim_season", "season_id"),
    "team_id": ("dim_team", "team_id"),
    "home_team_id": ("dim_team", "team_id"),
    "away_team_id": ("dim_team", "team_id"),
    "referee_id": ("dim_referee", "referee_id"),
    "player_id": ("dim_player", "player_id"),
}

#: (table, column) pairs allowed to contain nulls.
NULLABLE_FOREIGN_KEYS = {("fact_matches", "referee_id")}


def find_violations(tables: Mapping[str, pd.DataFrame]) -> list[str]:
    """Return a human-readable message for every integrity violation found."""
    issues: list[str] = []

    for name, keys in PRIMARY_KEYS.items():
        if name not in tables:
            continue
        df = tables[name]
        if df[keys].isna().any().any():
            issues.append(f"{name}: null value(s) in primary key {keys}")
        if df.duplicated(keys).any():
            issues.append(f"{name}: duplicate primary key {keys}")

    for name, grain in GRAINS.items():
        if name not in tables:
            continue
        dupes = int(tables[name].duplicated(grain).sum())
        if dupes:
            issues.append(f"{name}: {dupes} row(s) violate the grain {grain}")

    for name, df in tables.items():
        if name not in GRAINS:
            continue
        for column, (dim_name, dim_key) in FOREIGN_KEYS.items():
            if column not in df.columns or dim_name not in tables:
                continue
            values = df[column]
            if (name, column) in NULLABLE_FOREIGN_KEYS:
                values = values.dropna()
            elif values.isna().any():
                issues.append(f"{name}.{column}: null foreign key(s)")
                values = values.dropna()
            orphans = int((~values.isin(tables[dim_name][dim_key])).sum())
            if orphans:
                issues.append(f"{name}.{column}: {orphans} value(s) not found in {dim_name}")
    return issues


def validate_model(tables: Mapping[str, pd.DataFrame], strict: bool = True) -> list[str]:
    """Check the model and either raise or log what is wrong.

    Parameters
    ----------
    tables:
        Built tables keyed by name.
    strict:
        If ``True`` raise :class:`IntegrityError` listing all violations;
        otherwise log each violation as a warning.

    Returns
    -------
    list[str]
        The violations found (empty when the model is sound).
    """
    issues = find_violations(tables)
    if issues and strict:
        raise IntegrityError("Model validation failed:\n  - " + "\n  - ".join(issues))
    for issue in issues:
        logger.warning("integrity: %s", issue)
    if not issues:
        logger.info("model validation passed (%d tables)", len(tables))
    return issues
