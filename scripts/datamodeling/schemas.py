"""Declarative schemas: column renames and final column orders.

All "what do the columns look like" knowledge lives here, separate from the
transformation logic. Supporting a source with different column names usually
means editing this file only.

Naming convention for the source columns: FBref-style flattened headers such as
``performance_gls`` or ``per_90_minutes_ast``.
"""

from __future__ import annotations

# --------------------------------------------------------------------------- #
# Shared
# --------------------------------------------------------------------------- #
#: Join keys shared by every team-level season file.
TEAM_SEASON_KEYS = ["squad", "season"]

#: Perspective label -> file-name token. "Opponent" rows describe what the
#: team's opponents did against it.
PERSPECTIVES = {"Team": "squad", "Opponent": "opponent"}
PERSPECTIVE_ORDER = list(PERSPECTIVES)  # Team first, then Opponent

#: Rename map shared by team-level and player-level goalkeeping files.
GOALKEEPING_COLUMN_MAP = {
    "n_players": "players_used",
    "playing_time_mp": "matches_played",
    "playing_time_starts": "starts",
    "playing_time_min": "minutes",
    "playing_time_90s": "nineties",
    "performance_ga": "goals_against",
    "performance_ga90": "goals_against_per90",
    "performance_sota": "shots_on_target_against",
    "performance_saves": "saves",
    "performance_save_pct": "save_pct",
    "performance_w": "wins",
    "performance_d": "draws",
    "performance_l": "losses",
    "performance_cs": "clean_sheets",
    "performance_cs_pct": "clean_sheet_pct",
    "penalty_kicks_pkatt": "pk_attempts_faced",
    "penalty_kicks_pka": "pk_goals_allowed",
    "penalty_kicks_pksv": "pk_saved",
    "penalty_kicks_pkm": "pk_missed",
    "penalty_kicks_save_pct": "pk_save_pct",
}

# --------------------------------------------------------------------------- #
# fact_matches
# --------------------------------------------------------------------------- #
MATCH_NATURAL_KEY = ["season", "date", "home_team", "away_team"]

MATCH_MEASURES = [
    "time",
    "ft_home_goals", "ft_away_goals",
    "ft_result", "ht_result",
    "ht_home_goals", "ht_away_goals",
    "home_shots", "away_shots",
    "home_shots_on_target", "away_shots_on_target",
    "home_fouls", "away_fouls",
    "home_corners", "away_corners",
    "home_yellows", "away_yellows",
    "home_reds", "away_reds",
]
MATCH_SOURCE_COLUMNS = ["home_team", "away_team", "season", "referee", "date", *MATCH_MEASURES]

FACT_MATCHES_COLUMNS = [
    "match_id", "league_id", "season_id", "home_team_id", "away_team_id", "referee_id",
    "date", *MATCH_MEASURES,
]

# --------------------------------------------------------------------------- #
# fact_standings
# --------------------------------------------------------------------------- #
STANDINGS_RENAME = {
    "rk": "league_rank", "mp": "matches_played", "w": "won", "d": "drawn", "l": "lost",
    "gf": "goals_for", "ga": "goals_against", "gd": "goal_diff",
    "pts": "points", "pts_per_mp": "points_per_match",
    "top_scorer_name": "scorer_name", "top_scorer_goals": "scorer_goals",
}
STANDINGS_PASSTHROUGH = ["attendance", "goalkeeper"]
STANDINGS_SOURCE_COLUMNS = [*TEAM_SEASON_KEYS, *STANDINGS_RENAME, *STANDINGS_PASSTHROUGH]

FACT_STANDINGS_COLUMNS = [
    "team_id", "season_id", "league_id", "league_rank", "matches_played", "won", "drawn",
    "lost", "goals_for", "goals_against", "goal_diff", "points", "points_per_match",
    "attendance", "scorer_name", "scorer_goals", "goalkeeper",
]

# --------------------------------------------------------------------------- #
# fact_team_home_away
# --------------------------------------------------------------------------- #
HOME_AWAY_STAT_MAP = {
    "mp": "matches_played", "w": "won", "d": "drawn", "l": "lost",
    "gf": "goals_for", "ga": "goals_against", "gd": "goal_diff",
    "pts": "points", "pts_per_mp": "points_per_match",
}
VENUES = ["home", "away"]

FACT_HOME_AWAY_COLUMNS = [
    "team_id", "season_id", "league_id", "venue", *HOME_AWAY_STAT_MAP.values(),
]

# --------------------------------------------------------------------------- #
# fact_team_season_stats  (one source file per file type and perspective)
# --------------------------------------------------------------------------- #
STATS_MAP = {
    "n_players": "players_used",
    "age": "avg_age",
    "poss": "possession",
    "playing_time_mp": "matches_played",
    "playing_time_starts": "starts",
    "playing_time_min": "minutes",
    "playing_time_90s": "nineties",
    "performance_gls": "goals",
    "performance_ast": "assists",
    "performance_g_plus_a": "goals_plus_assists",
    "performance_g_minus_pk": "non_pen_goals",
    "performance_pk": "pens_scored",
    "performance_pkatt": "pens_attempted",
    "performance_crdy": "yellow_cards",
    "performance_crdr": "red_cards",
    "per_90_minutes_gls": "goals_per90",
    "per_90_minutes_ast": "assists_per90",
    "per_90_minutes_g_plus_a": "goals_plus_assists_per90",
    "per_90_minutes_g_minus_pk": "non_pen_goals_per90",
    "per_90_minutes_g_plus_a_minus_pk": "non_pen_goals_plus_assists_per90",
}

SHOOTING_MAP = {
    "standard_sh": "shots",
    "standard_sot": "shots_on_target",
    "standard_sot_pct": "shots_on_target_pct",
    "standard_sh_per_90": "shots_per90",
    "standard_sot_per_90": "shots_on_target_per90",
    "standard_g_per_sh": "goals_per_shot",
    "standard_g_per_sot": "goals_per_shot_on_target",
}

MISC_MAP = {
    "performance_2crdy": "second_yellow_cards",
    "performance_fls": "fouls_committed",
    "performance_fld": "fouls_drawn",
    "performance_off": "offsides",
    "performance_crs": "crosses",
    "performance_int": "interceptions",
    "performance_tklw": "tackles_won",
    "performance_pkcon": "pens_conceded",
    "performance_og": "own_goals",
}

PLAYINGTIME_MAP = {
    "playing_time_mn_per_mp": "minutes_per_match",
    "playing_time_min_pct": "minutes_pct",
    "starts_mn_per_start": "minutes_per_start",
    "starts_compl": "complete_matches_started",
    "subs": "sub_appearances",
    "subs_mn_per_sub": "minutes_per_sub",
    "subs_unsub": "unused_sub_count",
    "team_success_ppm": "team_points_per_match",
    "team_success_ong": "goals_scored_on_pitch",
    "team_success_onga": "goals_conceded_on_pitch",
    "team_success_plus_minus": "goal_diff_on_pitch",
    "team_success_plus_minus_90": "goal_diff_on_pitch_per90",
}

#: File type -> rename map. Order defines the merge order.
TEAM_SEASON_COLUMN_MAP = {
    "stats": STATS_MAP,
    "shooting": SHOOTING_MAP,
    "misc": MISC_MAP,
    "playingtime": PLAYINGTIME_MAP,
}

#: Derived column: a side's penalties *won* equal the penalties its opponent
#: *conceded* (not present in any source file).
DERIVED_PENS_WON = "pens_won"

FACT_TEAM_SEASON_COLUMNS = [
    "team_id", "season_id", "perspective", "league_id",
    "players_used", "avg_age", "possession", "matches_played", "starts", "minutes", "nineties",
    "goals", "assists", "goals_plus_assists", "non_pen_goals", "pens_scored", "pens_attempted",
    "yellow_cards", "red_cards", "goals_per90", "assists_per90", "goals_plus_assists_per90",
    "non_pen_goals_per90", "non_pen_goals_plus_assists_per90",
    "shots", "shots_on_target", "shots_on_target_pct", "shots_per90", "shots_on_target_per90",
    "goals_per_shot", "goals_per_shot_on_target",
    "second_yellow_cards", "fouls_committed", "fouls_drawn", "offsides", "crosses",
    "interceptions", "tackles_won", "pens_won", "pens_conceded", "own_goals",
    "minutes_per_match", "minutes_pct", "minutes_per_start", "complete_matches_started",
    "sub_appearances", "minutes_per_sub", "unused_sub_count", "team_points_per_match",
    "goals_scored_on_pitch", "goals_conceded_on_pitch", "goal_diff_on_pitch",
    "goal_diff_on_pitch_per90",
]

#: Count-like columns cast to nullable integers.
FACT_TEAM_SEASON_INT_COLUMNS = [
    "players_used", "matches_played", "starts", "minutes",
    "goals", "assists", "goals_plus_assists", "non_pen_goals", "pens_scored", "pens_attempted",
    "yellow_cards", "red_cards", "shots", "shots_on_target", "second_yellow_cards",
    "fouls_committed", "fouls_drawn", "offsides", "crosses", "interceptions", "tackles_won",
    "pens_won", "pens_conceded", "own_goals", "complete_matches_started", "sub_appearances",
    "unused_sub_count", "goals_scored_on_pitch", "goals_conceded_on_pitch", "goal_diff_on_pitch",
]

# --------------------------------------------------------------------------- #
# fact_team_goalkeeping
# --------------------------------------------------------------------------- #
FACT_TEAM_GOALKEEPING_COLUMNS = [
    "team_id", "season_id", "perspective", "league_id",
    "players_used", "matches_played", "starts", "minutes", "nineties",
    "goals_against", "goals_against_per90", "shots_on_target_against",
    "saves", "save_pct", "wins", "draws", "losses", "clean_sheets", "clean_sheet_pct",
    "pk_attempts_faced", "pk_goals_allowed", "pk_saved", "pk_missed", "pk_save_pct",
]

# --------------------------------------------------------------------------- #
# Player-level facts
# --------------------------------------------------------------------------- #
#: Identifies one player-season-club row in the player files.
PLAYER_MERGE_KEYS = ["player_key", "squad", "season"]
#: Natural key of a player in ``dim_player``.
PLAYER_NATURAL_KEY = ["player", "born"]

# Player files share the team-level stat/shooting names minus the team-only ones.
_TEAM_ONLY_STATS = {"n_players", "age", "poss"}
PLAYER_SEASON_RENAME = {
    "pos": "position",
    **{k: v for k, v in STATS_MAP.items() if k not in _TEAM_ONLY_STATS},
    **SHOOTING_MAP,
}

FACT_PLAYER_SEASON_COLUMNS = [
    "player_id", "team_id", "season_id", "league_id", "position", "age",
    "matches_played", "starts", "minutes", "nineties", "goals", "assists",
    "goals_plus_assists", "non_pen_goals", "pens_scored", "pens_attempted",
    "yellow_cards", "red_cards", "goals_per90", "assists_per90",
    "goals_plus_assists_per90", "non_pen_goals_per90",
    "non_pen_goals_plus_assists_per90", "shots", "shots_on_target",
    "shots_on_target_pct", "shots_per90", "shots_on_target_per90",
    "goals_per_shot", "goals_per_shot_on_target",
]

# Keepers have no team-level "players used" column.
PLAYER_GOALKEEPING_RENAME = {
    k: v for k, v in GOALKEEPING_COLUMN_MAP.items() if k != "n_players"
}

FACT_PLAYER_GOALKEEPING_COLUMNS = [
    "player_id", "team_id", "season_id", "league_id", "age", "matches_played",
    "starts", "minutes", "nineties", "goals_against", "goals_against_per90",
    "shots_on_target_against", "saves", "save_pct", "wins", "draws", "losses",
    "clean_sheets", "clean_sheet_pct", "pk_attempts_faced", "pk_goals_allowed",
    "pk_saved", "pk_missed", "pk_save_pct",
]
