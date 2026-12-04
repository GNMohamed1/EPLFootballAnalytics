from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent / "../../data/processed/modeled"

def load(name):
    return pd.read_csv(DATA / f"{name.lower()}.csv")

def prepare():
    m = load("fact_matches")
    m["total_goals"] = m.ft_home_goals + m.ft_away_goals
    m["total_yellows"] = m.home_yellows + m.away_yellows
    m["total_fouls"] = m.home_fouls + m.away_fouls
    m = m.merge(load("Dim_Referee"), on="referee_id", how="left", validate="m:1")

    # replaces the removed view: 2 rows per match
    sides = []
    for side, other in (("home", "away"), ("away", "home")):
        s = m[["match_id", "season_id", "date"]].copy()
        s["team_id"] = m[f"{side}_team_id"]
        s["is_home"] = int(side == "home")
        s["goals_for"] = m[f"ft_{side}_goals"]
        s["goals_against"] = m[f"ft_{other}_goals"]
        s["shots_for"] = m[f"{side}_shots"]
        s["shots_against"] = m[f"{other}_shots"]
        sides.append(s)
    tm = pd.concat(sides, ignore_index=True)
    diff = tm.goals_for - tm.goals_against
    tm["points"] = diff.gt(0) * 3 + diff.eq(0) * 1

    # one row per team per season
    keys = ["team_id", "season_id"]
    stats = load("Fact_Team_Season_stats")
    own = stats[stats.perspective == "Team"][keys + ["possession", "shots", "shots_on_target", "goals_per_shot"]]
    opp = stats[stats.perspective == "Opponent"][keys + ["shots", "shots_on_target"]]
    opp = opp.rename(columns={"shots": "opp_shots", "shots_on_target": "opp_shots_on_target"})

    ts = load("Fact_Standings")
    ts = ts.merge(own, on=keys, how="left", validate="1:1")
    ts = ts.merge(opp, on=keys, how="left", validate="1:1")
    ts["top_scorer_share"] = ts.scorer_goals / ts.goals_for

    # readable season labels, plus helper columns
    seasons = load("dim_season").set_index("season_id").full_label
    m["season"] = m.season_id.map(seasons)
    m["home_win_pct"] = m.ft_result.eq("H") * 100
    m["result_changed_pct"] = m.ft_result.ne(m.ht_result) * 100
    m["second_half_goals_pct"] = (
        (m.total_goals - m.ht_home_goals - m.ht_away_goals) / m.total_goals * 100)  # empty for 0-0
    m["goal_gap"] = m.ft_home_goals - m.ft_away_goals

    teams = load("dim_team")[["team_id", "team_name"]]
    ts["season"] = ts.season_id.map(seasons)
    ts = ts.merge(teams, on="team_id", how="left", validate="m:1")
    ts["top_scorer_share_pct"] = ts.top_scorer_share * 100

    # previous season of the same team: IDs carry no order, so use the season labels
    ordered = load("dim_season").sort_values("full_label").season_id.tolist()
    next_season = dict(zip(ordered[:-1], ordered[1:]))
    prev = ts[keys + ["league_rank", "goals_per_shot"]].copy()
    prev["season_id"] = prev.season_id.map(next_season)
    prev = prev.dropna(subset=["season_id"])  # the latest season has no next one
    prev = prev.rename(columns={"league_rank": "prev_rank", "goals_per_shot": "prev_goals_per_shot"})
    ts = ts.merge(prev, on=keys, how="left", validate="1:1")

    names = load("dim_player")[["player_id", "player"]]
    ps = load("fact_player_season")
    # one row per player per season, even after a transfer
    by_season = ps.groupby(["player_id", "season_id"], as_index=False).agg(
        age=("age", "max"), minutes=("minutes", "sum"), goals=("goals", "sum"),
        assists=("assists", "sum"))
    by_season["goals_plus_assists"] = by_season.goals + by_season.assists
    by_season = by_season.merge(names, on="player_id", how="left", validate="m:1")
    keepers = load("fact_player_goalkeeping").merge(names, on="player_id", how="left", validate="m:1")

    return {"matches": m, "team_match": tm, "team_season": ts,
            "player_season": by_season, "keepers": keepers}
