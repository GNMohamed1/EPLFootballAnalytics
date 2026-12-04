"""Team-season facts: aggregate statistics and goalkeeping, Team vs Opponent."""

from __future__ import annotations

import logging

import pandas as pd

from .. import schemas as sch
from ..dimensions import Dimensions
from ..exceptions import IntegrityError
from ..io import SourceRepository
from ..utils import (
    assert_unique, attach_ids, select_columns, sort_rows, to_nullable_int,
)
from .standings import _resolve_team_season

logger = logging.getLogger(__name__)
KEYS = sch.TEAM_SEASON_KEYS


def _build_perspective(repo: SourceRepository, perspective: str) -> pd.DataFrame:
    """Merge the four stat files of one perspective into a wide table.

    For each file type only the mapped columns are kept and renamed, then the
    files are joined on ``(squad, season)``. A join that would drop or invent
    rows raises instead of silently shrinking the data.
    """
    prefix = sch.PERSPECTIVES[perspective]
    wide: pd.DataFrame | None = None

    for file_type, colmap in sch.TEAM_SEASON_COLUMN_MAP.items():
        stem = f"{prefix}_{file_type}"
        df = repo.read(stem, required=[*KEYS, *colmap])
        assert_unique(df, KEYS, stem)
        part = df[[*KEYS, *colmap]].rename(columns=colmap)

        if wide is None:
            wide = part
            continue
        merged = wide.merge(part, on=KEYS, how="outer", validate="1:1", indicator=True)
        unmatched = int((merged["_merge"] != "both").sum())
        if unmatched:
            raise IntegrityError(
                f"{perspective}/{file_type}: {unmatched} (squad, season) row(s) "
                "exist in only one of the files being merged"
            )
        wide = merged.drop(columns="_merge")

    assert wide is not None
    wide.insert(2, "perspective", perspective)
    return wide


def _add_pens_won(this: pd.DataFrame, other: pd.DataFrame) -> pd.DataFrame:
    """Derive ``pens_won`` from the other side's ``pens_conceded``."""
    lookup = other.set_index(KEYS)["pens_conceded"].rename(sch.DERIVED_PENS_WON)
    return this.join(lookup, on=KEYS)


def build_fact_team_season_stats(repo: SourceRepository, dims: Dimensions) -> pd.DataFrame:
    """Season statistics for each team *and* for what its opponents did to it.

    Grain: one row per ``(team, season, perspective)``.
    """
    team = _build_perspective(repo, "Team")
    opponent = _build_perspective(repo, "Opponent")
    team, opponent = _add_pens_won(team, opponent), _add_pens_won(opponent, team)

    df = pd.concat([team, opponent], ignore_index=True)
    df = sort_rows(df, ["season", "squad", "perspective"], {"perspective": sch.PERSPECTIVE_ORDER})
    df = _resolve_team_season(df, dims, "team_season_stats")
    df = select_columns(df, sch.FACT_TEAM_SEASON_COLUMNS, "fact_team_season_stats")
    return to_nullable_int(df, sch.FACT_TEAM_SEASON_INT_COLUMNS, "fact_team_season_stats")


def build_fact_team_goalkeeping(repo: SourceRepository, dims: Dimensions) -> pd.DataFrame:
    """Team-level goalkeeping, Team and Opponent perspectives stacked.

    Grain: one row per ``(team, season, perspective)``.
    """
    frames = []
    for perspective, prefix in sch.PERSPECTIVES.items():
        stem = f"{prefix}_goalkeeping"
        df = repo.read(stem, required=[*KEYS, *sch.GOALKEEPING_COLUMN_MAP])
        assert_unique(df, KEYS, stem)
        df["perspective"] = perspective
        frames.append(df)
        logger.debug("%s goalkeeping rows: %d", perspective, len(df))

    df = pd.concat(frames, ignore_index=True).rename(columns=sch.GOALKEEPING_COLUMN_MAP)
    df = sort_rows(df, ["season", "squad", "perspective"], {"perspective": sch.PERSPECTIVE_ORDER})
    df = _resolve_team_season(df, dims, "team_goalkeeping")
    return select_columns(df, sch.FACT_TEAM_GOALKEEPING_COLUMNS, "fact_team_goalkeeping")
