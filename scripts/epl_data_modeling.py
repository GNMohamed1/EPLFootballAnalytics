import uuid
import pandas as pd
import numpy as np


# League Dim
dataset = {
    "league_id": [uuid.uuid4()],
    "code": ["EPL"],
    "name": ["English Premier League"],
    "country": ["England"]
}

dim_league = pd.DataFrame(dataset)

# Dim_Standing

ranking = pd.read_csv('../data/processed/clean/epl_rank_overall.csv')
ranking['season'].unique()

def extract_label(full_name: str) -> str:
    return(f"{full_name.split('-')[0][2:]}/{full_name.split('-')[1][2:]}")

season_names = list(ranking['season'].unique())

dataset = {
    "season_id": [uuid.uuid4() for _ in range(len(season_names))],
    "full_label": season_names,
    "label": [extract_label(season) for season in season_names]
}

dim_season = pd.DataFrame(dataset)

# Dim_team

team_names = list(ranking.squad.unique())
matches = pd.read_csv("../data/processed/clean/epl_matches.csv")
matches_team_list = list(matches["home_team"].unique())
dataset = {
    "team_id": [uuid.uuid4() for _ in range(len(team_names))],
    "team_name": team_names,
}
dim_team = pd.DataFrame(dataset)

# Dim referee

referees = list(matches['referee'].unique())
dataset = {
    "referee_id": [uuid.uuid4() for _ in referees],
    "referee_name": referees
}
dim_referee = pd.DataFrame(dataset)

# Dim Player

players_stats = pd.read_csv('../data/processed/clean/epl_players_stats.csv')
dim_player = players_stats[['player', 'born', 'nation']]
dim_player['player_id'] = [uuid.uuid4() for _ in range(len(dim_player))]

# fact_matches

fact_matches = matches.copy()
fact_matches.head()
fact_matches['match_id'] = [uuid.uuid4() for _ in range(len(fact_matches))]
# 1. Map home team
fact_matches = fact_matches.merge(
    dim_team.rename(columns={"team_id": "home_team_id", "team_name": "home_team"}),
    on="home_team",
    how="left",
)
# 2. Map away team
fact_matches = fact_matches.merge(
    dim_team.rename(columns={"team_id": "away_team_id", "team_name": "away_team"}),
    on="away_team",
    how="left",
)
# 3. Drop the original name columns
fact_matches = fact_matches.drop(columns=["home_team", "away_team"])
fact_matches = fact_matches.merge(
    dim_season.rename(columns={"season_id": "season_id", "full_label": "season"}),
    on="season",
    how="left",
)
fact_matches = fact_matches.drop(columns=["season", "label"])
fact_matches = fact_matches.merge(
    dim_referee.rename(columns={"referee_name": "referee"}),
    on="referee",
    how="left",
)
fact_matches = fact_matches.drop(columns=["referee"])
fact_matches['league_id'] = [dim_league['league_id'][0] for _ in range(len(fact_matches))]
cols = ['match_id', 'league_id', 'season_id', 'home_team_id',
        'away_team_id', 'referee_id', 'date', 'time',
        'ft_home_goals', 'ft_away_goals', 'ft_result', 'ht_home_goals',
        'ht_away_goals', 'home_shots', 'away_shots', 'home_shots_on_target',
        'away_shots_on_target', 'home_fouls', 'away_fouls', 'home_corners',
        'away_corners', 'home_yellows', 'away_yellows', 'home_reds', 'away_reds']
fact_matches = fact_matches[cols]

# Fact Standings

fact_standings = ranking.rename(columns={'rk': 'league_rank', 'mp': 'matches_played', 'w': 'won', 'l': 'lost', 'd': 'drawn', 'gf': 'goals_for', 'ga': "goals_against", 'gd': "goal_diff", 'pts': "points", 'pts_per_mp': 'points_per_match', 'top_scorer_name': 'scorer_name', 'top_scorer_goals': 'scorer_goals'})
# 1. Map team id
fact_standings = fact_standings.merge(
    dim_team.rename(columns={"team_name": "squad"}),
    on="squad",
    how="left",
)

fact_standings = fact_standings.drop(columns=['squad'])

# 2. Map season_id
fact_standings = fact_standings.merge(
    dim_season.rename(columns={"full_label": "season"}),
    on="season",
    how="left",
)
fact_standings = fact_standings.drop(columns=['season'])

# 3. league_id
fact_standings['league_id'] = [dim_league['league_id'][0] for _ in range(len(fact_standings))]

fact_standings = fact_standings[['team_id', 'season_id', 'league_id', 'league_rank', 'matches_played', 'won', 'drawn', 'lost', 'goals_for', 'goals_against', 'goal_diff', 'points', 'points_per_match', 'attendance', 'scorer_name', 'scorer_goals', 'goalkeeper']]

#### fact team_home_away ####

team_home_away = pd.read_csv('../data/processed/clean/epl_rank_home_away.csv')
fact_team_home_away = team_home_away.copy()
# remapping
stat_map = {
    "mp": "matches_played",
    "w":  "won",
    "d":  "drawn",
    "l":  "lost",
    "gf": "goals_for",
    "ga": "goals_against",
    "gd": "goal_diff",
    "pts": "points",
    "pts_per_mp": "points_per_match",
}

home_cols = {f"home_{k}": v for k, v in stat_map.items()}
away_cols = {f"away_{k}": v for k, v in stat_map.items()}

home = fact_team_home_away[["squad", "season"] + list(home_cols.keys())].copy()
home = home.rename(columns={"squad": "team_name", **home_cols})
home.insert(2, "venue", "home")

# Build the away dataframe
away = fact_team_home_away[["squad", "season"] + list(away_cols.keys())].copy()
away = away.rename(columns={"squad": "team_name", **away_cols})
away.insert(2, "venue", "away")

# Concatenate and order columns
fact_team_home_away = pd.concat([home, away], ignore_index=True)

column_order = [
    "team_name", "season", "venue",
    "matches_played", "won", "drawn", "lost",
    "goals_for", "goals_against", "goal_diff",
    "points", "points_per_match",
]
fact_team_home_away = fact_team_home_away[column_order]

# Sort (by season, team, venue)
fact_team_home_away = fact_team_home_away.sort_values(
    ["season", "team_name", "venue"],
    key=lambda s: s.map({"home": 0, "away": 1}) if s.name == "venue" else s,
).reset_index(drop=True)

fact_team_home_away['league_id'] = [dim_league['league_id'][0] for _ in range(len(fact_team_home_away))]

###
# Fact_team_season
####

from pathlib import Path

INPUT_DIR  = Path("../data/processed/clean/")            # <- folder with the CSVs

LEAGUE_ID = dim_league['league_id'][0]
KEYS      = ["squad", "season"]                        # join keys shared by every source file

PERSPECTIVES = {"Team": "squad", "Opponent": "opponent"}   # perspective label -> file prefix
FILE_TYPES   = ["stats", "shooting", "misc", "playingtime"]

COLUMN_MAP = {
    "stats": {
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
    },
    "shooting": {
        "standard_sh": "shots",
        "standard_sot": "shots_on_target",
        "standard_sot_pct": "shots_on_target_pct",
        "standard_sh_per_90": "shots_per90",
        "standard_sot_per_90": "shots_on_target_per90",
        "standard_g_per_sh": "goals_per_shot",
        "standard_g_per_sot": "goals_per_shot_on_target",
    },
    "misc": {
        "performance_2crdy": "second_yellow_cards",
        "performance_fls": "fouls_committed",
        "performance_fld": "fouls_drawn",
        "performance_off": "offsides",
        "performance_crs": "crosses",
        "performance_int": "interceptions",
        "performance_tklw": "tackles_won",
        "performance_pkcon": "pens_conceded",
        "performance_og": "own_goals",
    },
    "playingtime": {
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
    },
}

# Final column order, exactly as in the PDF (53 columns)
FINAL_COLUMNS = [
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

def load_sources() -> dict:
    """Return {(perspective, file_type): DataFrame} for all 8 files."""
    sources = {}
    for persp, prefix in PERSPECTIVES.items():
        for ftype in FILE_TYPES:
            path = INPUT_DIR / f"epl_{prefix}_{ftype}.csv"
            df = pd.read_csv(path)
            df["squad"] = df["squad"].str.strip()
            sources[(persp, ftype)] = df
            print(f"loaded {path.name:<34} {df.shape}")
    return sources

sources = load_sources()

def build_perspective(persp: str) -> pd.DataFrame:
    """Select + rename the mapped columns of each file, then merge them on (squad, season)."""
    parts = []
    for ftype in FILE_TYPES:
        df = sources[(persp, ftype)]
        part = df[KEYS + list(COLUMN_MAP[ftype])].rename(columns=COLUMN_MAP[ftype])
        parts.append(part)

    wide = parts[0]
    for part in parts[1:]:
        # validate="1:1" raises if a (squad, season) pair is duplicated in either side
        wide = wide.merge(part, on=KEYS, how="inner", validate="1:1")

    wide.insert(2, "perspective", persp)
    return wide

team_df = build_perspective("Team")
opp_df  = build_perspective("Opponent")
print("Team:", team_df.shape, "| Opponent:", opp_df.shape)

def add_pens_won(this_df: pd.DataFrame, other_df: pd.DataFrame) -> pd.DataFrame:
    lookup = other_df.set_index(KEYS)["pens_conceded"].rename("pens_won")
    return this_df.join(lookup, on=KEYS)

team_df, opp_df = add_pens_won(team_df, opp_df), add_pens_won(opp_df, team_df)

fact_team_season_stats = pd.concat([team_df, opp_df], ignore_index=True)

team_map = dict(zip(dim_team["team_name"],    dim_team["team_id"]))
season_map = dict(zip(dim_season["full_label"], dim_season["season_id"]))

fact_team_season_stats["team_id"]   = fact_team_season_stats["squad"].map(team_map)
fact_team_season_stats["season_id"] = fact_team_season_stats["season"].map(season_map)
fact_team_season_stats["league_id"] = LEAGUE_ID

INT_COLS = [
    "team_id", "season_id", "league_id", "players_used", "matches_played", "starts", "minutes",
    "goals", "assists", "goals_plus_assists", "non_pen_goals", "pens_scored", "pens_attempted",
    "yellow_cards", "red_cards", "shots", "shots_on_target", "second_yellow_cards",
    "fouls_committed", "fouls_drawn", "offsides", "crosses", "interceptions", "tackles_won",
    "pens_won", "pens_conceded", "own_goals", "complete_matches_started", "sub_appearances",
    "unused_sub_count", "goals_scored_on_pitch", "goals_conceded_on_pitch", "goal_diff_on_pitch",
]

fact_team_season_stats = (
    fact_team_season_stats[FINAL_COLUMNS]
    .sort_values(["season_id", "team_id", "perspective"], ascending=[True, True, False])  # Team before Opponent
    .reset_index(drop=True)
)

####
# Fact_team_goalkeeping
####

COLUMN_MAP = {
    "n_players":              "players_used",
    "playing_time_mp":        "matches_played",
    "playing_time_starts":    "starts",
    "playing_time_min":       "minutes",
    "playing_time_90s":       "nineties",
    "performance_ga":         "goals_against",
    "performance_ga90":       "goals_against_per90",
    "performance_sota":       "shots_on_target_against",
    "performance_saves":      "saves",
    "performance_save_pct":   "save_pct",
    "performance_w":          "wins",
    "performance_d":          "draws",
    "performance_l":          "losses",
    "performance_cs":         "clean_sheets",
    "performance_cs_pct":     "clean_sheet_pct",
    "penalty_kicks_pkatt":    "pk_attempts_faced",
    "penalty_kicks_pka":      "pk_goals_allowed",
    "penalty_kicks_pksv":     "pk_saved",
    "penalty_kicks_pkm":      "pk_missed",
    "penalty_kicks_save_pct": "pk_save_pct",
}

# Final column order exactly as in the dictionary (24 columns)
FINAL_COLUMNS = [
    "team_id", "season_id", "perspective", "league_id",
    "players_used", "matches_played", "starts", "minutes", "nineties",
    "goals_against", "goals_against_per90", "shots_on_target_against",
    "saves", "save_pct", "wins", "draws", "losses",
    "clean_sheets", "clean_sheet_pct",
    "pk_attempts_faced", "pk_goals_allowed", "pk_saved", "pk_missed", "pk_save_pct",
]

SQUAD_FILE = INPUT_DIR / "epl_squad_goalkeeping.csv"
OPPONENT_FILE = INPUT_DIR / "epl_opponent_goalkeeping.csv"

squad_raw = pd.read_csv(SQUAD_FILE)
opponent_raw = pd.read_csv(OPPONENT_FILE)

print(f"Squad    : {squad_raw.shape}")
print(f"Opponent : {opponent_raw.shape}")

squad_raw["perspective"] = "Team"
opponent_raw["perspective"] = "Opponent"

combined = pd.concat([squad_raw, opponent_raw], ignore_index=True)
print(f"Combined: {combined.shape}")

fact = (
    combined
    .merge(dim_team, left_on="squad", right_on="team_name", how="left", validate="m:1")
    .merge(dim_season, left_on="season", right_on="full_label", how="left", validate="m:1")
    .rename(columns=COLUMN_MAP)
    .assign(league_id=LEAGUE_ID)
)

fact = fact[FINAL_COLUMNS].copy()
fact_team_goalkeeping = fact.copy()

###
# Fact_player_season
####

SHOOTING_FILE = INPUT_DIR / "epl_players_shooting.csv"
STATS_FILE    = INPUT_DIR / "epl_players_stats.csv"
MERGE_KEYS = ["player_key", "squad", "season"]

shooting = pd.read_csv(SHOOTING_FILE)
stats    = pd.read_csv(STATS_FILE)
print("shooting:", shooting.shape, "| stats:", stats.shape)

# %% 3. Validate merge keys (must be unique in both files)

for name, df in [("shooting", shooting), ("stats", stats)]:
    dups = df.duplicated(MERGE_KEYS).sum()
    assert dups == 0, f"{name}: {dups} duplicate keys"
print("Keys are unique in both files")

shared_cols = ["player", "nation", "pos", "age", "born", "playing_time_90s",
               "pos_primary", "pos_secondary", "low_minutes_flag",
               "multi_club_season_flag"]
shooting_only = shooting.drop(columns=shared_cols)

merged = stats.merge(shooting_only, on=MERGE_KEYS, how="outer",
                     validate="one_to_one", indicator=True)
print(merged["_merge"].value_counts())
assert (merged["_merge"] == "both").all(), "Unmatched rows between the files"
merged = merged.drop(columns="_merge")

fact = (merged
        .merge(dim_player[["player_id", "player", "born"]], on=["player", "born"])
        .merge(dim_team.rename(columns={"team_name": "squad"}), on="squad")
        .merge(dim_season.rename(columns={"full_label": "season"}), on="season"))
fact["league_id"] = LEAGUE_ID

rename_map = {
    "pos": "position",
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
    "standard_sh": "shots",
    "standard_sot": "shots_on_target",
    "standard_sot_pct": "shots_on_target_pct",
    "standard_sh_per_90": "shots_per90",
    "standard_sot_per_90": "shots_on_target_per90",
    "standard_g_per_sh": "goals_per_shot",
    "standard_g_per_sot": "goals_per_shot_on_target",
}
fact = fact.rename(columns=rename_map)

FACT_COLUMNS = [
    "player_id", "team_id", "season_id", "league_id", "position", "age",
    "matches_played", "starts", "minutes", "nineties", "goals", "assists",
    "goals_plus_assists", "non_pen_goals", "pens_scored", "pens_attempted",
    "yellow_cards", "red_cards", "goals_per90", "assists_per90",
    "goals_plus_assists_per90", "non_pen_goals_per90",
    "non_pen_goals_plus_assists_per90", "shots", "shots_on_target",
    "shots_on_target_pct", "shots_per90", "shots_on_target_per90",
    "goals_per_shot", "goals_per_shot_on_target",
]

fact_player_season = (fact[FACT_COLUMNS]
                      .sort_values(["season_id", "team_id", "player_id"])
                      .reset_index(drop=True))
fact_player_season["age"] = fact_player_season["age"].astype("Int64")

###
# fact_keeper_season
####
INPUT_FILE = INPUT_DIR / "epl_keepers_stats.csv"

keepers    = pd.read_csv(INPUT_FILE)
print("keepers:", keepers.shape)

fact = (keepers
        .merge(dim_player[["player_id", "player", "born"]],
               on=["player", "born"], how="left")
        .merge(dim_team.rename(columns={"team_name": "squad"})[["team_id", "squad"]],
               on="squad", how="left")
        .merge(dim_season.rename(columns={"full_label": "season"}),
               on="season", how="left"))
fact["league_id"] = LEAGUE_ID

missing = fact[["player_id", "team_id", "season_id"]].isna().sum()
assert missing.sum() == 0, f"Unmatched dimension keys:\n{missing}"

rename_map = {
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
fact = fact.rename(columns=rename_map)

FACT_COLUMNS = [
    "player_id", "team_id", "season_id", "league_id", "age", "matches_played",
    "starts", "minutes", "nineties", "goals_against", "goals_against_per90",
    "shots_on_target_against", "saves", "save_pct", "wins", "draws", "losses",
    "clean_sheets", "clean_sheet_pct", "pk_attempts_faced", "pk_goals_allowed",
    "pk_saved", "pk_missed", "pk_save_pct",
]
fact_player_goalkeeping = (fact[FACT_COLUMNS]
                           .sort_values(["season_id", "team_id", "player_id"])
                           .reset_index(drop=True))

# Export

OUTPUT_DIR = Path('../data/processed/modeled')

dim_league.to_csv(OUTPUT_DIR / "dim_league.csv")
dim_player.to_csv(OUTPUT_DIR / "dim_player.csv")
dim_referee.to_csv(OUTPUT_DIR / "dim_referee.csv")
dim_season.to_csv(OUTPUT_DIR / "dim_season.csv")
dim_team.to_csv(OUTPUT_DIR / "dim_team.csv")

fact_matches.to_csv(OUTPUT_DIR / "fact_matches.csv")
fact_player_goalkeeping.to_csv(OUTPUT_DIR / "fact_player_goalkeeping.csv")
fact_player_season.to_csv(OUTPUT_DIR / "fact_player_season.csv")
fact_standings.to_csv(OUTPUT_DIR / "fact_standings.csv")
fact_team_goalkeeping.to_csv(OUTPUT_DIR / "fact_team_goalkeeping.csv")
fact_team_home_away.to_csv(OUTPUT_DIR / "fact_team_home_away.csv")
fact_team_season_stats.to_csv(OUTPUT_DIR / "fact_team_season_stats.csv")
