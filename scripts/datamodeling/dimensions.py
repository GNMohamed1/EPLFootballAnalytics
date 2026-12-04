"""Dimension-table builders.

Dimensions are built first; fact builders then resolve their surrogate keys.
Each dimension is derived from the *union* of every source in which its
entity appears, so no entity is lost because it is absent from one file.
"""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass

import pandas as pd

from .config import LeagueInfo
from .exceptions import SchemaError
from .io import SourceRepository
from .keys import make_id, namespace_for
from .schemas import PLAYER_NATURAL_KEY

logger = logging.getLogger(__name__)

_SEASON_RE = re.compile(r"^\s*(\d{4})\s*[-/\u2013]\s*(\d{4}|\d{2})\s*$")


@dataclass(frozen=True)
class Dimensions:
    """Container for all dimension tables plus the key namespace."""

    namespace: uuid.UUID
    league: pd.DataFrame
    season: pd.DataFrame
    team: pd.DataFrame
    referee: pd.DataFrame
    player: pd.DataFrame

    @property
    def league_id(self) -> str:
        """The single league's surrogate key (this model covers one league)."""
        return self.league["league_id"].iloc[0]

    def as_tables(self) -> dict[str, pd.DataFrame]:
        """Return the dimensions keyed by output table name."""
        return {
            "dim_league": self.league,
            "dim_player": self.player,
            "dim_referee": self.referee,
            "dim_season": self.season,
            "dim_team": self.team,
        }


def season_label(full_label: str) -> str:
    """Convert ``"2017-2018"`` (or ``"2017-18"``) to the short form ``"17/18"``.

    Raises
    ------
    SchemaError
        If ``full_label`` is not a recognisable season string.
    """
    match = _SEASON_RE.match(str(full_label))
    if not match:
        raise SchemaError(f"Unrecognised season label {full_label!r}; expected e.g. '2017-2018'")
    start, end = match.groups()
    return f"{start[2:]}/{end[-2:]}"


def _unique_values(repo: SourceRepository, sources: list[tuple[str, str]]) -> list[str]:
    """Sorted union of non-null values across ``(file stem, column)`` pairs."""
    values: set[str] = set()
    for stem, column in sources:
        df = repo.read(stem, required=[column])
        values.update(df[column].dropna().astype(str))
    return sorted(values)


def build_dim_league(league: LeagueInfo, namespace: uuid.UUID) -> pd.DataFrame:
    """Single-row league dimension."""
    return pd.DataFrame(
        {
            "league_id": [make_id(namespace, "league", league.code)],
            "code": [league.code],
            "name": [league.name],
            "country": [league.country],
        }
    )


def build_dim_season(repo: SourceRepository, namespace: uuid.UUID) -> pd.DataFrame:
    """Seasons found in the standings and match files, with short labels."""
    names = _unique_values(repo, [("rank_overall", "season"), ("matches", "season")])
    return pd.DataFrame(
        {
            "season_id": [make_id(namespace, "season", n) for n in names],
            "full_label": names,
            "label": [season_label(n) for n in names],
        }
    )


def build_dim_team(repo: SourceRepository, namespace: uuid.UUID) -> pd.DataFrame:
    """Teams found in the standings table and as home/away sides in matches."""
    names = _unique_values(
        repo,
        [("rank_overall", "squad"), ("matches", "home_team"), ("matches", "away_team")],
    )
    return pd.DataFrame(
        {"team_id": [make_id(namespace, "team", n) for n in names], "team_name": names}
    )


def build_dim_referee(repo: SourceRepository, namespace: uuid.UUID) -> pd.DataFrame:
    """Referees named in the match file (missing referee names are excluded)."""
    names = _unique_values(repo, [("matches", "referee")])
    return pd.DataFrame(
        {"referee_id": [make_id(namespace, "referee", n) for n in names], "referee_name": names}
    )


def build_dim_player(repo: SourceRepository, namespace: uuid.UUID) -> pd.DataFrame:
    """One row per distinct player, identified by ``(player, born)``.

    The original script emitted one row per player *per season*, which later
    caused duplicate keys. Here outfield, shooting and goalkeeper files are
    unioned (optional files are skipped if absent) and collapsed to a single
    row per player; ``nation`` takes the first non-null value seen.
    """
    frames = []
    for stem, required in [
        ("players_stats", True),
        ("players_shooting", False),
        ("keepers_stats", False),
    ]:
        if not required and not repo.exists(stem):
            continue
        df = repo.read(stem, required=PLAYER_NATURAL_KEY)
        if "nation" not in df.columns:
            df["nation"] = pd.NA
        frames.append(df[[*PLAYER_NATURAL_KEY, "nation"]])

    players = (
        pd.concat(frames, ignore_index=True)
        .groupby(PLAYER_NATURAL_KEY, dropna=False, as_index=False)["nation"]
        .first()
        .sort_values(PLAYER_NATURAL_KEY, kind="stable")
        .reset_index(drop=True)
    )
    players.insert(
        0,
        "player_id",
        [make_id(namespace, "player", p, b) for p, b in zip(players["player"], players["born"])],
    )
    return players[["player_id", "player", "born", "nation"]]


def build_dimensions(repo: SourceRepository, league: LeagueInfo) -> Dimensions:
    """Build every dimension for ``league`` from the available sources."""
    namespace = namespace_for(league.code)
    dims = Dimensions(
        namespace=namespace,
        league=build_dim_league(league, namespace),
        season=build_dim_season(repo, namespace),
        team=build_dim_team(repo, namespace),
        referee=build_dim_referee(repo, namespace),
        player=build_dim_player(repo, namespace),
    )
    logger.info(
        "dimensions: %d season(s), %d team(s), %d referee(s), %d player(s)",
        len(dims.season), len(dims.team), len(dims.referee), len(dims.player),
    )
    return dims
