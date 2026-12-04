"""League-table facts: overall standings and the home/away split."""

from __future__ import annotations

import pandas as pd

from .. import schemas as sch
from ..dimensions import Dimensions
from ..io import SourceRepository
from ..utils import assert_unique, attach_ids, select_columns, sort_rows


def _resolve_team_season(df: pd.DataFrame, dims: Dimensions, source: str) -> pd.DataFrame:
    """Add ``team_id``, ``season_id`` and ``league_id`` to a squad/season table."""
    df = attach_ids(
        df, dims.team, on={"squad": "team_name"}, id_col="team_id", label=f"{source}.squad"
    )
    df = attach_ids(
        df, dims.season, on={"season": "full_label"}, id_col="season_id", label=f"{source}.season"
    )
    df["league_id"] = dims.league_id
    return df


def build_fact_standings(repo: SourceRepository, dims: Dimensions) -> pd.DataFrame:
    """Final league table per team and season.

    Grain: one row per ``(team, season)``. Rows are ordered by season and rank.
    """
    df = repo.read("rank_overall", required=sch.STANDINGS_SOURCE_COLUMNS)
    assert_unique(df, sch.TEAM_SEASON_KEYS, "rank_overall")
    df = df.rename(columns=sch.STANDINGS_RENAME)
    df = sort_rows(df, ["season", "league_rank"])
    df = _resolve_team_season(df, dims, "standings")
    return select_columns(df, sch.FACT_STANDINGS_COLUMNS, "fact_standings")


def build_fact_team_home_away(repo: SourceRepository, dims: Dimensions) -> pd.DataFrame:
    """Home and away records in long format.

    The wide source (``home_w``, ``away_w``, ...) is unpivoted so each team-season
    yields one ``home`` and one ``away`` row. Unlike the original, surrogate
    keys replace team and season names, consistent with every other fact.

    Grain: one row per ``(team, season, venue)``.
    """
    source_cols = [
        f"{venue}_{col}" for venue in sch.VENUES for col in sch.HOME_AWAY_STAT_MAP
    ]
    wide = repo.read("rank_home_away", required=[*sch.TEAM_SEASON_KEYS, *source_cols])
    assert_unique(wide, sch.TEAM_SEASON_KEYS, "rank_home_away")

    parts = []
    for venue in sch.VENUES:
        rename = {f"{venue}_{k}": v for k, v in sch.HOME_AWAY_STAT_MAP.items()}
        part = wide[[*sch.TEAM_SEASON_KEYS, *rename]].rename(columns=rename)
        part["venue"] = venue
        parts.append(part)

    long = pd.concat(parts, ignore_index=True)
    long = sort_rows(long, ["season", "squad", "venue"], {"venue": sch.VENUES})
    long = _resolve_team_season(long, dims, "home_away")
    return select_columns(long, sch.FACT_HOME_AWAY_COLUMNS, "fact_team_home_away")
