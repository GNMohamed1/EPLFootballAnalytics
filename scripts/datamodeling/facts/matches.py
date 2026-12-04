"""fact_matches: one row per match played."""

from __future__ import annotations

import pandas as pd

from .. import schemas as sch
from ..dimensions import Dimensions
from ..io import SourceRepository
from ..keys import make_id
from ..utils import assert_unique, attach_ids, select_columns


def build_fact_matches(repo: SourceRepository, dims: Dimensions) -> pd.DataFrame:
    """Build the match fact table.

    Grain: one row per match. ``match_id`` is derived deterministically from
    ``(season, date, home_team, away_team)``, which is verified to be unique.
    Home and away teams both resolve against ``dim_team``; a missing referee
    yields a null ``referee_id`` rather than a bogus "NaN" referee.
    """
    df = repo.read("matches", required=sch.MATCH_SOURCE_COLUMNS)
    assert_unique(df, sch.MATCH_NATURAL_KEY, "matches")

    df["match_id"] = [
        make_id(dims.namespace, "match", *row)
        for row in df[sch.MATCH_NATURAL_KEY].itertuples(index=False, name=None)
    ]
    df["league_id"] = dims.league_id

    df = attach_ids(
        df, dims.team, on={"home_team": "team_name"}, id_col="team_id",
        out_col="home_team_id", label="matches.home_team",
    )
    df = attach_ids(
        df, dims.team, on={"away_team": "team_name"}, id_col="team_id",
        out_col="away_team_id", label="matches.away_team",
    )
    df = attach_ids(
        df, dims.season, on={"season": "full_label"}, id_col="season_id",
        label="matches.season",
    )
    df = attach_ids(
        df, dims.referee, on={"referee": "referee_name"}, id_col="referee_id",
        label="matches.referee", allow_null_keys=True,
    )
    return select_columns(df, sch.FACT_MATCHES_COLUMNS, "fact_matches")
