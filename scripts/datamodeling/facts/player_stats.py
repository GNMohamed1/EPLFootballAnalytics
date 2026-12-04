"""Player-season facts: outfield (stats + shooting) and goalkeepers."""

from __future__ import annotations

import pandas as pd

from .. import schemas as sch
from ..dimensions import Dimensions
from ..exceptions import IntegrityError
from ..io import SourceRepository
from ..utils import assert_unique, attach_ids, select_columns, sort_rows, to_nullable_int


def _resolve_player_team_season(df: pd.DataFrame, dims: Dimensions, source: str) -> pd.DataFrame:
    """Add ``player_id``, ``team_id``, ``season_id`` and ``league_id``."""
    df = attach_ids(
        df, dims.player, on={c: c for c in sch.PLAYER_NATURAL_KEY}, id_col="player_id",
        label=f"{source}.player",
    )
    df = attach_ids(
        df, dims.team, on={"squad": "team_name"}, id_col="team_id", label=f"{source}.squad"
    )
    df = attach_ids(
        df, dims.season, on={"season": "full_label"}, id_col="season_id", label=f"{source}.season"
    )
    df["league_id"] = dims.league_id
    return df


def build_fact_player_season(repo: SourceRepository, dims: Dimensions) -> pd.DataFrame:
    """Outfield player statistics for each player, club and season.

    The ``players_stats`` and ``players_shooting`` files describe the same
    player-season rows; they are joined 1:1 on ``(player_key, squad, season)``.
    Columns present in both files (identity attributes such as ``nation``,
    ``age``) are taken from ``players_stats`` only.

    Grain: one row per ``(player, team, season)``.
    """
    keys = sch.PLAYER_MERGE_KEYS
    stats = repo.read("players_stats", required=[*keys, *sch.PLAYER_NATURAL_KEY])
    shooting = repo.read("players_shooting", required=keys)
    assert_unique(stats, keys, "players_stats")
    assert_unique(shooting, keys, "players_shooting")

    shared = sorted((set(stats.columns) & set(shooting.columns)) - set(keys))
    merged = stats.merge(
        shooting.drop(columns=shared), on=keys, how="outer", validate="1:1", indicator=True
    )
    unmatched = int((merged["_merge"] != "both").sum())
    if unmatched:
        raise IntegrityError(
            f"players_stats vs players_shooting: {unmatched} row(s) present in only one file"
        )
    merged = merged.drop(columns="_merge").rename(columns=sch.PLAYER_SEASON_RENAME)

    merged = sort_rows(merged, ["season", "squad", "player"])
    merged = _resolve_player_team_season(merged, dims, "player_season")
    df = select_columns(merged, sch.FACT_PLAYER_SEASON_COLUMNS, "fact_player_season")
    return to_nullable_int(df, ["age"], "fact_player_season")


def build_fact_player_goalkeeping(repo: SourceRepository, dims: Dimensions) -> pd.DataFrame:
    """Goalkeeper statistics for each keeper, club and season.

    Grain: one row per ``(player, team, season)``.
    """
    df = repo.read(
        "keepers_stats",
        required=[*sch.PLAYER_NATURAL_KEY, "squad", "season", *sch.PLAYER_GOALKEEPING_RENAME],
    )
    df = df.rename(columns=sch.PLAYER_GOALKEEPING_RENAME)
    df = sort_rows(df, ["season", "squad", "player"])
    df = _resolve_player_team_season(df, dims, "player_goalkeeping")
    df = select_columns(df, sch.FACT_PLAYER_GOALKEEPING_COLUMNS, "fact_player_goalkeeping")
    return to_nullable_int(df, ["age"], "fact_player_goalkeeping")
