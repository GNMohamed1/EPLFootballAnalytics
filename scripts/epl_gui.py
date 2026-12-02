#!/usr/bin/env python3
"""
EPL Data Pipeline — GUI Edition
===============================
Premier League styled desktop interface for the EPL data-cleaning pipeline
(seasons 2021-22 ... 2025-26).

The cleaning logic is identical to epl_clean.py. The GUI is a thin wrapper that:
  * collects the three paths,
  * runs the pipeline in a worker thread (UI never freezes),
  * streams step status + log messages back to the interface,
  * surfaces warnings / errors in a styled status bar.

Run:
    python epl_pipeline_gui.py
"""
from __future__ import annotations

import queue
import re
import subprocess
import sys
import threading
import traceback
from pathlib import Path

try:
    import customtkinter as ctk
    import tkinter as tk
    from tkinter import filedialog, messagebox
except ImportError:
    print("This app requires customtkinter. Install with:\n    pip install customtkinter")
    sys.exit(1)

import numpy as np
import pandas as pd

# =============================================================================
# PREMIER LEAGUE PALETTE
# =============================================================================
PL_PURPLE = "#37003C"        # brand purple
PL_PINK   = "#FF2882"        # brand accent
PL_GREEN  = "#00FF87"        # success / live accent
PL_BG     = "#12001A"        # window background
PL_CARD   = "#1F0028"        # card surface
PL_SOFT   = "#2A0033"        # softer surface (entries, log)
PL_TEXT   = "#F3E9F5"        # primary text
PL_MUTED  = "#8B7A8F"        # secondary text
PL_ERROR  = "#FF5C7A"        # error
PL_HOVER  = "#E01B6E"        # button hover


# =============================================================================
# 1. PIPELINE CORE  (logic identical to epl_clean.py)
# =============================================================================
RAW_FILES = {
    "players_stats": "epl_players_stats_2021_2026.csv",
    "players_shooting": "epl_players_shooting_2021_2026.csv",
    "keepers_stats": "epl_keepers_stats_2021_2026.csv",
    "squad_stats": "epl_squad_stats_2021_2026.csv",
    "squad_shooting": "epl_squad_shooting_2021_2026.csv",
    "squad_goalkeeping": "epl_squad_goalkeeping_2021_2026.csv",
    "squad_misc": "epl_squad_misc_2021_2026.csv",
    "squad_playingtime": "epl_squad_playingtime_2021_2026.csv",
    "opponent_stats": "epl_opponent_stats_2021_2026.csv",
    "opponent_shooting": "epl_oppenent_shooting_2021_2026.csv",
    "opponent_goalkeeping": "epl_oppenent_goalkeeping_2021_2026.csv",
    "opponent_misc": "epl_oppenent_misc_2021_2026.csv",
    "opponent_playingtime": "epl_oppenent_playingtime_2021_2026.csv",
    "rank_overall": "epl_rank_overall_2021_2026.csv",
    "rank_home_away": "epl_rank_home_away_2021_2026.csv",
}
MATCHES_OUT = "epl_matches_2021_2026.csv"
MATCHES_ODDS_OUT = "epl_matches_odds_extra_2021_2026.csv"

PEOPLE = ["players_stats", "players_shooting", "keepers_stats"]
TEAM_TABLES = [k for k in RAW_FILES if k not in PEOPLE]
OPPONENT_TABLES = [k for k in RAW_FILES if k.startswith("opponent_")]
EXPECTED_TEAMS_PER_SEASON = 20
ODDS_MIN_FILL = 0.95

MATCHES_TEAM_MAP = {
    "Man City": "Manchester City", "Man United": "Manchester Utd", "Nott'm Forest": "Nottingham",
    "Leeds": "Leeds United", "Leicester": "Leicester City", "Norwich": "Norwich City",
    "Ipswich": "Ipswich Town", "Luton": "Luton Town",
}
MATCHES_RENAME = {
    "HomeTeam": "home_team", "AwayTeam": "away_team",
    "FTHG": "ft_home_goals", "FTAG": "ft_away_goals", "FTR": "ft_result",
    "HTHG": "ht_home_goals", "HTAG": "ht_away_goals", "HTR": "ht_result",
    "HS": "home_shots", "AS": "away_shots", "HST": "home_shots_on_target", "AST": "away_shots_on_target",
    "HF": "home_fouls", "AF": "away_fouls", "HC": "home_corners", "AC": "away_corners",
    "HY": "home_yellows", "AY": "away_yellows", "HR": "home_reds", "AR": "away_reds",
}
MATCH_CORE = ["Season", "Date", "Time", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "HTHG", "HTAG",
              "HTR", "Referee", "HS", "AS", "HST", "AST", "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR"]


# ----------------------------- helpers ---------------------------------------
def clean_header(c: str) -> str:
    return c.replace("﻿", "").replace("ï»¿", "").strip()


def snake(col: str) -> str:
    special = {"# Pl": "n_players", "90s": "playing_time_90s"}
    if col in special:
        return special[col]
    s = col.strip()
    s = s.replace("+/-", " plus_minus ").replace("+", " plus ").replace("-", " minus ")
    s = s.replace("%", " pct ").replace("/", " per ").replace(">", " over ").replace("<", " under ").replace(".", "_")
    s = re.sub(r"[^0-9a-zA-Z]+", "_", s).strip("_").lower()
    return ("x_" + s) if s[0].isdigit() else s


def season_start(season: pd.Series) -> pd.Series:
    return season.str[:4].astype(int)


class Ctx:
    """Holds data frames + the audit trail. `on_log` streams messages to the GUI."""

    def __init__(self, on_log=None) -> None:
        self.frames: dict[str, pd.DataFrame] = {}
        self.orig_cols: dict[str, list[str]] = {}
        self.dropped: dict[str, list[tuple[str, str]]] = {}
        self.log: list[dict] = []
        self.canonical_teams: set[str] = set()
        self.on_log = on_log or (lambda *_: None)

    def note(self, step: int, dataset: str, action: str, n: int | None = None, detail: str = "") -> None:
        self.log.append({"step": step, "dataset": dataset, "action": action,
                         "rows_affected": n, "detail": detail})
        msg = f"[{step:>2}] {dataset:<18} {action}"
        if n is not None:
            msg += f"  ({n})"
        if detail:
            msg += f"  — {detail}"
        self.on_log(msg)

    def drop(self, name: str, cols: list[str], reason: str) -> None:
        df = self.frames[name]
        present = [c for c in cols if c in df.columns]
        self.frames[name] = df.drop(columns=present)
        for c in present:
            self.dropped.setdefault(name, []).append((c, reason))


# ----------------------------- steps -----------------------------------------
def read_text_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def coalesce_duplicate_headers(df: pd.DataFrame, ctx: Ctx, name: str) -> pd.DataFrame:
    cleaned = [clean_header(c) for c in df.columns]
    out: dict[str, pd.Series] = {}
    for raw, new in zip(df.columns, cleaned):
        s = df[raw]
        if new not in out:
            out[new] = s
            continue
        both = (out[new] != "") & (s != "")
        if (out[new][both] != s[both]).any():
            raise ValueError(f"{name}: duplicate columns {new!r} disagree")
        merged = out[new].where(out[new] != "", s)
        ctx.note(1, name, f"merged duplicate column '{new}'", int((s != "").sum()),
                 f"second copy supplied {int(((out[new] == '') & (s != '')).sum())} values")
        out[new] = merged
    return pd.DataFrame(out)


def normalise_cells(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    changed = 0
    for c in df.columns:
        s = df[c]
        t = s.str.strip()
        changed += int((s != t).sum())
        df[c] = t.where(t != "", np.nan)
    return df, changed


def step1_load(ctx: Ctx, raw_dir: Path, matches_path: Path) -> None:
    for name, fn in RAW_FILES.items():
        df = read_text_csv(raw_dir / fn)
        ctx.orig_cols[name] = list(df.columns)
        df, changed = normalise_cells(df)
        ctx.frames[name] = df
        ctx.note(1, name, "loaded", len(df), f"{df.shape[1]} columns; {changed} cells trimmed")
    m = read_text_csv(matches_path)
    ctx.orig_cols["matches"] = list(m.columns)
    m = coalesce_duplicate_headers(m, ctx, "matches")
    m, changed = normalise_cells(m)
    ctx.frames["matches"] = m
    ctx.note(1, "matches", "loaded", len(m), f"{m.shape[1]} columns; {changed} cells trimmed")


def step2_structure(ctx: Ctx) -> None:
    for name in PEOPLE:
        df = ctx.frames[name]
        hdr = df["Player"] == "Player"
        ctx.note(2, name, "dropped repeated header rows", int(hdr.sum()))
        df = df[~hdr].reset_index(drop=True)
        ctx.frames[name] = df
        ctx.drop(name, ["Rk"], "row counter, not data")
        ctx.drop(name, ["Matches"], "hyperlink text, constant 'Matches'")


def step3_team_names(ctx: Ctx) -> None:
    for name in OPPONENT_TABLES:
        df = ctx.frames[name]
        if not df["Squad"].str.startswith("vs ").all():
            raise ValueError(f"{name}: expected every Squad to start with 'vs '")
        df["Squad"] = df["Squad"].str.removeprefix("vs ")
        ctx.note(3, name, "removed 'vs ' prefix from Squad", len(df))
    ctx.canonical_teams = set(ctx.frames["squad_stats"]["Squad"])
    for name in TEAM_TABLES:
        df = ctx.frames[name]
        if set(df["Squad"]) != ctx.canonical_teams:
            raise ValueError(f"{name}: club names differ from canonical set")
        per_season = df.groupby("Season")["Squad"].nunique()
        if not (per_season == EXPECTED_TEAMS_PER_SEASON).all():
            raise ValueError(f"{name}: not 20 clubs in every season")
        if df.duplicated(["Squad", "Season"]).any():
            raise ValueError(f"{name}: duplicate (Squad, Season)")
    for name in PEOPLE:
        extra = set(ctx.frames[name]["Squad"]) - ctx.canonical_teams
        if extra:
            raise ValueError(f"{name}: unknown clubs {extra}")
        ctx.frames[name]["Squad"] = ctx.frames[name]["Squad"].str.replace(r"\s+", " ", regex=True)
        ctx.frames[name]["Player"] = ctx.frames[name]["Player"].str.replace(r"\s+", " ", regex=True)
    ctx.note(3, "all team tables", "club names verified", None,
             f"{len(ctx.canonical_teams)} canonical clubs, 20/season, (Squad, Season) unique")


def cast_numeric(df: pd.DataFrame, skip: set[str] = frozenset()) -> int:
    n = 0
    for c in df.columns:
        if c in skip:
            continue
        s = df[c]
        nn = s.dropna()
        if nn.empty or pd.to_numeric(nn, errors="coerce").isna().any():
            continue
        if nn.str.fullmatch(r"-?\d+").all():
            df[c] = pd.to_numeric(s).astype("Int64")
        else:
            df[c] = pd.to_numeric(s).astype("float64")
        n += 1
    return n


def step4_types(ctx: Ctx) -> None:
    for name in PEOPLE + TEAM_TABLES:
        n = cast_numeric(ctx.frames[name])
        ctx.note(4, name, "text -> numeric", n, "columns converted")


def step5_people(ctx: Ctx) -> None:
    for name in PEOPLE:
        df = ctx.frames[name]
        nat = df["Nation"].str.extract(r"^[a-z\-]+\s+([A-Z]{3})$")[0]
        if (nat.isna() != df["Nation"].isna()).any():
            raise ValueError(f"{name}: unexpected Nation format")
        ctx.note(5, name, "Nation -> 3-letter code", int(nat.notna().sum()),
                 f"{int(nat.isna().sum())} blank Nation stay NULL")
        df["Nation"] = nat
        parts = df["Pos"].str.split(",", expand=True)
        df["pos_primary"] = parts[0]
        df["pos_secondary"] = parts[1] if parts.shape[1] > 1 else np.nan
        ctx.note(5, name, "Pos split -> pos_primary / pos_secondary",
                 int(df["pos_secondary"].notna().sum()))
        df["player_key"] = df["Player"] + "|" + df["Born"].astype("string").fillna("NA")
        if df.duplicated(["player_key", "Squad", "Season"]).any():
            raise ValueError(f"{name}: duplicate (player_key, Squad, Season)")
        nat_per_key = df.dropna(subset=["Nation"]).groupby("player_key")["Nation"].nunique()
        if (nat_per_key > 1).any():
            raise ValueError(f"{name}: one player_key with several nationalities")
        c90 = "Playing Time_90s" if "Playing Time_90s" in df.columns else "90s"
        df["low_minutes_flag"] = (df[c90] < 1).astype(int)
        df["multi_club_season_flag"] = (
            df.groupby(["Season", "player_key"])["Squad"].transform("nunique") > 1
        ).astype(int)
        ctx.note(5, name, "added low_minutes_flag", int(df["low_minutes_flag"].sum()))
        ctx.note(5, name, "added multi_club_season_flag", int(df["multi_club_season_flag"].sum()))
        ctx.frames[name] = df
    a, b = ctx.frames["players_stats"], ctx.frames["players_shooting"]
    k = ["Player", "Squad", "Season", "Born"]
    if not a[k].astype("string").fillna("NA").equals(b[k].astype("string").fillna("NA")):
        raise ValueError("players_shooting not row-aligned with players_stats")
    ctx.note(5, "players_shooting", "row alignment with players_stats", len(b), "identical keys")


def rebuild_pkcon(misc: pd.DataFrame, pkatt_source: pd.DataFrame, label: str, ctx: Ctx) -> pd.DataFrame:
    m = misc.merge(
        pkatt_source.rename(columns={"Performance_PKatt": "_pkatt"}),
        on=["Squad", "Season"], how="left", validate="1:1",
    )
    missing = m["Performance_PKcon"].isna()
    if m["_pkatt"].isna().any():
        raise ValueError(f"{label}: PKatt source incomplete")
    if (m.loc[~missing, "Performance_PKcon"] != m.loc[~missing, "_pkatt"]).any():
        raise ValueError(f"{label}: reported PKcon disagrees with PKatt")
    m["pkcon_source"] = np.where(missing, "derived_from_pkatt", "reported")
    m["Performance_PKcon"] = m["Performance_PKcon"].fillna(m["_pkatt"]).astype("Int64")
    ctx.note(6, label, "rebuilt Performance_PKcon", int(missing.sum()),
             f"seasons: {sorted(m.loc[missing, 'Season'].unique())}")
    return m.drop(columns="_pkatt")


def step6_penalties(ctx: Ctx) -> None:
    f = ctx.frames
    pk = lambda n: f[n][["Squad", "Season", "Performance_PKatt"]]
    f["squad_misc"] = rebuild_pkcon(f["squad_misc"], pk("opponent_stats"), "squad_misc", ctx)
    f["opponent_misc"] = rebuild_pkcon(f["opponent_misc"], pk("squad_stats"), "opponent_misc", ctx)
    for n in ("squad_misc", "opponent_misc"):
        ctx.drop(n, ["Performance_PKwon"], "unreliable (under-counted) and blank for 2025-26")


def step7_league_tables(ctx: Ctx) -> None:
    f = ctx.frames
    ro = f["rank_overall"]

    notes = ro["Notes"]
    ro["points_deduction"] = (
        pd.to_numeric(notes.str.extract(r"(\d+)-point deduction")[0]).fillna(0).astype("Int64")
    )
    clean = notes.str.replace(r"\s+\d+$", "", regex=True).str.replace(
        "Europa Conference League", "Conference League"
    )
    c = clean.fillna("")
    ro["qualification"] = np.select(
        [c.str.contains("Champions League"), c.str.contains("Conference League"),
         c.str.contains("Europa League"), c.str.contains("Relegated")],
        ["Champions League", "Conference League", "Europa League", "Relegated"], default="")
    ro["qualification_route"] = np.select(
        [c.str.contains("via league finish"), c.str.contains("via cup win")],
        ["league finish", "cup win"], default="")
    for col in ("qualification", "qualification_route"):
        ro[col] = ro[col].replace("", np.nan)
    ro["Notes"] = clean
    ctx.note(7, "rank_overall", "parsed Notes", int((ro["points_deduction"] > 0).sum()),
             "deductions parsed")
    ro["pts_before_deduction"] = (ro["Pts"] + ro["points_deduction"]).astype("Int64")

    ts = ro["Top Team Scorer"].str.extract(r"^(.*\S)\s+-\s+(\d+)$")
    if ts.isna().any().any():
        raise ValueError("Top Team Scorer: unexpected format")
    ro["top_scorer_name"], ro["top_scorer_goals"] = ts[0], ts[1].astype("Int64")
    ro["top_scorer_joint"] = ro["top_scorer_name"].str.contains(r",|\.\.\.$").astype(int)
    ro = ro.drop(columns="Top Team Scorer")
    ctx.dropped.setdefault("rank_overall", []).append(
        ("Top Team Scorer", "split into top_scorer_name / top_scorer_goals"))
    ctx.note(7, "rank_overall", "split Top Team Scorer",
             int(ro["top_scorer_joint"].sum()), "tied scorers flagged")

    sq = f["squad_stats"][["Squad", "Season", "Performance_Gls"]].rename(
        columns={"Performance_Gls": "_gls"})
    op = f["opponent_stats"][["Squad", "Season", "Performance_Gls"]].rename(
        columns={"Performance_Gls": "_opp_gls"})
    ro = ro.merge(sq, on=["Squad", "Season"], how="left", validate="1:1") \
           .merge(op, on=["Squad", "Season"], how="left", validate="1:1")
    ro["og_for"] = (ro["GF"] - ro["_gls"]).astype("Int64")
    ro["og_against"] = (ro["GA"] - ro["_opp_gls"]).astype("Int64")
    if (ro[["og_for", "og_against"]] < 0).any().any():
        raise ValueError("negative own-goal difference")
    ro = ro.drop(columns=["_gls", "_opp_gls"])
    ctx.note(7, "rank_overall", "added og_for / og_against", len(ro),
             "GF = Gls + og_for ; GA = opp_Gls + og_against")
    f["rank_overall"] = ro

    ha = f["rank_home_away"].merge(
        ro[["Squad", "Season", "points_deduction"]],
        on=["Squad", "Season"], how="left", validate="1:1")
    f["rank_home_away"] = ha
    ctx.note(7, "rank_home_away", "added points_deduction",
             int((ha["points_deduction"] > 0).sum()))


def step8_matches(ctx: Ctx) -> None:
    m = ctx.frames["matches"]

    # Check E0 safely
    for col in ["League", "Div"]:
        if col in m.columns:
            if set(m[col].dropna()) != {"E0"}:
                raise ValueError(f"Matches.csv is not purely E0 (found in {col})")

    ctx.drop("matches", ["League", "Div"], "constant 'E0'")
    m = ctx.frames["matches"]

    ctx.note(8, "matches", "verified all rows are E0", len(m))

    if "Date" in m.columns:
        m["Date"] = pd.to_datetime(m["Date"], format="%d/%m/%Y", errors="raise").dt.strftime("%Y-%m-%d")
    if "Referee" in m.columns:
        m["Referee"] = m["Referee"].str.replace(r"\s+", " ", regex=True)

    for col in ("HomeTeam", "AwayTeam"):
        if col in m.columns:
            m[col] = m[col].replace(MATCHES_TEAM_MAP)
            unknown = set(m[col]) - ctx.canonical_teams
            if unknown:
                raise ValueError(f"Matches {col}: unmapped clubs {unknown}")
    ctx.note(8, "matches", "dates -> ISO; team names mapped", len(m),
             f"{len(MATCHES_TEAM_MAP)} clubs renamed")

    cast_numeric(m)
    m = m.copy()

    for side in ("H", "A"):
        if f"{side}ST" in m.columns and f"{side}S" in m.columns:
            bad = m[f"{side}ST"] > m[f"{side}S"]
            for r in m[bad].itertuples():
                ctx.note(8, "matches", f"{side} shots set to NULL (SoT > shots)", 1,
                         f"{r.Date} {r.HomeTeam} v {r.AwayTeam}")
            m.loc[bad, [f"{side}S", f"{side}ST"]] = pd.NA

    odds = [c for c in m.columns if c not in MATCH_CORE]
    if odds:
        fill = m[odds].notna().groupby(m["Season"]).mean().min()
        keep = [c for c in odds if fill[c] >= ODDS_MIN_FILL]
        sparse = [c for c in odds if c not in keep]
    else:
        keep, sparse = [], []

    ctx.note(8, "matches", "odds kept in main file", len(keep))
    ctx.note(8, "matches", "odds moved to side file", len(sparse))

    sort_cols = [c for c in ["Date", "Time", "HomeTeam"] if c in m.columns]
    m = m.sort_values(sort_cols, kind="stable").reset_index(drop=True)
    m.insert(0, "match_id", season_start(m["Season"]).astype(str) + "-" +
             (m.groupby("Season").cumcount() + 1).astype(str).str.zfill(3))

    valid_core = [c for c in MATCH_CORE if c in m.columns]
    ctx.frames["matches"] = m[["match_id"] + valid_core + keep]
    ctx.frames["matches_odds_extra"] = m[["match_id"] + sparse].copy()

    ctx.dropped.setdefault("matches", [])
    ctx.dropped["matches"] += [(c, f"moved to {MATCHES_ODDS_OUT} (sparse odds)") for c in sparse]
    ctx.orig_cols["matches_odds_extra"] = ["match_id"] + sparse


def step9_rename(ctx: Ctx) -> list[dict]:
    rows = []
    for name, df in ctx.frames.items():
        new_cols = [MATCHES_RENAME.get(c, snake(c)) if name == "matches" else snake(c) for c in df.columns]
        if len(set(new_cols)) != len(new_cols):
            raise ValueError(f"{name}: snake_case produced duplicate column names")
        mapping = dict(zip(df.columns, new_cols))
        orig = ctx.orig_cols.get(name, [])
        dropped = dict(ctx.dropped.get(name, []))
        for raw in orig:
            raw_clean = clean_header(raw)
            if raw_clean in mapping:
                rows.append({"dataset": name, "raw_column": raw,
                             "clean_column": mapping[raw_clean], "status": "kept"})
            elif raw_clean in dropped:
                rows.append({"dataset": name, "raw_column": raw, "clean_column": "",
                             "status": "dropped/moved: " + dropped[raw_clean]})
            elif name == "matches" and raw != raw_clean:
                continue
            else:
                raise ValueError(f"{name}: raw column {raw!r} unaccounted for")
        for c in df.columns:
            if c not in [clean_header(r) for r in orig]:
                rows.append({"dataset": name, "raw_column": "",
                             "clean_column": mapping[c], "status": "derived"})
        ctx.frames[name] = df.rename(columns=mapping)
    return rows


NULL_REASON_RULES = {
    "players_stats": {"nation": "blank in source (3 players)", "age": "blank in source",
                      "born": "blank in source", "pos_secondary": "single-position player"},
    "players_shooting": {"nation": "blank in source", "age": "blank in source",
                         "born": "blank in source", "pos_secondary": "single-position player",
                         "standard_sot_pct": "player took no shots",
                         "standard_g_per_sh": "player took no shots",
                         "standard_g_per_sot": "player had no shots on target"},
    "keepers_stats": {"performance_save_pct": "no shots on target faced",
                      "performance_cs_pct": "played < 60 minutes",
                      "penalty_kicks_save_pct": "no penalty on target faced",
                      "pos_secondary": "single-position player"},
    "squad_goalkeeping": {"penalty_kicks_save_pct": "no penalty on target faced"},
    "opponent_goalkeeping": {"penalty_kicks_save_pct": "no penalty on target faced"},
    "rank_overall": {"notes": "no European place / relegation / deduction",
                     "qualification": "no European place or relegation",
                     "qualification_route": "route not stated"},
    "matches": {"away_shots": "SoT > shots, nulled", "away_shots_on_target": "SoT > shots, nulled",
                "home_shots": "SoT > shots, nulled", "home_shots_on_target": "SoT > shots, nulled"},
}


def null_report(ctx: Ctx) -> pd.DataFrame:
    rows = []
    core_clean = {MATCHES_RENAME.get(c, snake(c)) for c in MATCH_CORE} | {"match_id"}
    for name, df in ctx.frames.items():
        if name == "matches_odds_extra":
            continue
        for c in df.columns:
            n = int(df[c].isna().sum())
            if not n:
                continue
            reason = NULL_REASON_RULES.get(name, {}).get(c)
            if reason is None and name == "matches" and c not in core_clean:
                reason = "bookmaker did not quote this match (<=5% of rows)"
            rows.append({"dataset": name, "column": c, "null_count": n,
                         "reason": reason or "UNEXPECTED"})
    return pd.DataFrame(rows)


def out_name(name: str) -> str:
    if name == "matches":
        return MATCHES_OUT
    if name == "matches_odds_extra":
        return MATCHES_ODDS_OUT
    return RAW_FILES[name].replace("oppenent", "opponent")


def step10_write(ctx: Ctx, out: Path, colmap: list[dict]) -> pd.DataFrame | None:
    (out / "clean").mkdir(parents=True, exist_ok=True)
    (out / "reports").mkdir(parents=True, exist_ok=True)
    for name, df in ctx.frames.items():
        df.to_csv(out / "clean" / out_name(name), index=False, encoding="utf-8")
        ctx.note(10, name, "written", len(df), f"{out_name(name)}  ({df.shape[1]} columns)")
    pd.DataFrame(colmap).to_csv(out / "reports" / "column_map.csv", index=False)
    nr = null_report(ctx)
    nr.to_csv(out / "reports" / "remaining_nulls.csv", index=False)
    pd.DataFrame(ctx.log).to_csv(out / "reports" / "cleaning_log.csv", index=False)
    bad = nr[nr["reason"] == "UNEXPECTED"]
    return bad if len(bad) else None


# =============================================================================
# 2. PREMIER LEAGUE STYLED GUI
# =============================================================================
class PipelineApp(ctk.CTk):
    STEPS = [
        "Load raw CSVs",
        "Clean structure",
        "Verify team names",
        "Cast data types",
        "Players & keepers",
        "Rebuild penalties",
        "Parse league tables",
        "Enrich matches",
        "Snake-case columns",
        "Write outputs",
    ]

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("EPL Data Pipeline")
        self.geometry("1100x800")
        self.minsize(980, 700)
        self.configure(fg_color=PL_BG)

        self.raw_dir_var = ctk.StringVar()
        self.matches_var = ctk.StringVar()
        self.out_var = ctk.StringVar()
        self.running = False
        self.cancel_event = threading.Event()
        self.q: queue.Queue = queue.Queue()
        self.current_step = 0
        self.step_dots: list[ctk.CTkLabel] = []
        self.last_out: Path | None = None

        self._build()
        self._poll()

    # -------------------------------- build ---------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1) # Split view gets the space

        self._build_header()
        self._build_inputs()
        self._build_split_view()
        self._build_footer()

    def _build_header(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color=PL_PURPLE, corner_radius=0, height=104)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(2, weight=1)

        badge = tk.Canvas(hdr, width=64, height=64, bg=PL_PURPLE, highlightthickness=0)
        badge.grid(row=0, column=0, rowspan=2, padx=(28, 18), pady=20)
        badge.create_oval(2, 2, 62, 62, fill=PL_PINK, outline="")
        badge.create_oval(8, 8, 56, 56, fill=PL_PURPLE, outline="")
        badge.create_text(32, 33, text="PL", fill="white",
                          font=("Helvetica", 20, "bold italic"))

        ctk.CTkLabel(
            hdr, text="EPL DATA PIPELINE",
            font=ctk.CTkFont(family="Helvetica", size=24, weight="bold", slant="italic"),
            text_color="#FFFFFF",
        ).grid(row=0, column=1, columnspan=2, sticky="sw", pady=(24, 0))

        ctk.CTkLabel(
            hdr, text="2021-22  →  2025-26   ·   clean  ·  type  ·  ship",
            font=ctk.CTkFont(size=12),
            text_color=PL_PINK,
        ).grid(row=1, column=1, columnspan=2, sticky="nw", pady=(0, 22))

    def _build_inputs(self) -> None:
        wrap = ctk.CTkFrame(self, fg_color="transparent")
        wrap.grid(row=1, column=0, sticky="ew", padx=24, pady=(18, 0))
        wrap.grid_columnconfigure(0, weight=1)

        card = ctk.CTkFrame(wrap, fg_color=PL_CARD, corner_radius=12)
        card.grid(row=0, column=0, sticky="ew")
        card.grid_columnconfigure(1, weight=1)

        rows = [
            ("Raw CSV folder", self.raw_dir_var, "folder"),
            ("Matches.csv", self.matches_var, "file"),
            ("Output folder", self.out_var, "folder"),
        ]
        for r, (label, var, kind) in enumerate(rows):
            ctk.CTkLabel(
                card, text=label, font=ctk.CTkFont(size=12, weight="bold"),
                text_color=PL_MUTED, width=130, anchor="w",
            ).grid(row=r, column=0, padx=(18, 6), pady=(14 if r == 0 else 6, 14 if r == 2 else 6), sticky="w")
            ctk.CTkEntry(
                card, textvariable=var,
                fg_color=PL_SOFT, border_color="#3A0A47", border_width=1,
                text_color=PL_TEXT, corner_radius=8, height=34,
            ).grid(row=r, column=1, sticky="ew", padx=(0, 8),
                   pady=(14 if r == 0 else 6, 14 if r == 2 else 6))
            ctk.CTkButton(
                card, text="Browse", width=90, height=34, corner_radius=8,
                fg_color="#33003B", hover_color="#4A0054",
                text_color=PL_TEXT, border_color=PL_PINK, border_width=1,
                command=lambda v=var, k=kind: self._pick(v, k),
            ).grid(row=r, column=2, padx=(0, 16),
                   pady=(14 if r == 0 else 6, 14 if r == 2 else 6))

        self.run_btn = ctk.CTkButton(
            wrap, text="▶   RUN PIPELINE", height=46, corner_radius=10,
            fg_color=PL_PINK, hover_color=PL_HOVER, text_color="#FFFFFF",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._on_run,
        )
        self.run_btn.grid(row=1, column=0, sticky="ew", pady=(12, 0))

    def _build_split_view(self) -> None:
        # Main container for split view
        split = ctk.CTkFrame(self, fg_color="transparent")
        split.grid(row=2, column=0, sticky="nsew", padx=24, pady=(16, 0))
        split.grid_columnconfigure(0, weight=0, minsize=280) # Steps fixed width
        split.grid_columnconfigure(1, weight=1)             # Log expands
        split.grid_rowconfigure(0, weight=1)

        # --- Left: Steps ---
        steps_card = ctk.CTkFrame(split, fg_color=PL_CARD, corner_radius=12)
        steps_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        steps_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            steps_card, text="PIPELINE STEPS",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=PL_MUTED,
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=18, pady=(16, 8))

        for i, name in enumerate(self.STEPS, start=1):
            num = ctk.CTkLabel(steps_card, text=f"{i:02d}",
                               font=ctk.CTkFont(family="Consolas", size=12, weight="bold"),
                               text_color=PL_MUTED, width=28, anchor="w")
            num.grid(row=i, column=0, padx=(18, 6), pady=4, sticky="w")

            lbl = ctk.CTkLabel(steps_card, text=name, anchor="w",
                               font=ctk.CTkFont(size=12), text_color=PL_TEXT)
            lbl.grid(row=i, column=1, sticky="ew", pady=4)

            dot = ctk.CTkLabel(steps_card, text="○", width=24,
                               font=ctk.CTkFont(size=14), text_color=PL_MUTED)
            dot.grid(row=i, column=2, padx=(6, 18), pady=4, sticky="e")
            self.step_dots.append(dot)

        # --- Right: Log ---
        log_card = ctk.CTkFrame(split, fg_color=PL_CARD, corner_radius=12)
        log_card.grid(row=0, column=1, sticky="nsew")
        log_card.grid_columnconfigure(0, weight=1)
        log_card.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            log_card, text="LOG OUTPUT",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=PL_MUTED,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 8))

        self.log = ctk.CTkTextbox(
            log_card, fg_color="#0F0014", text_color="#CFE9D8",
            corner_radius=8, border_width=1, border_color="#2A0033",
            font=ctk.CTkFont(family="Consolas", size=11),
            wrap="word",
        )
        self.log.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.log._textbox.tag_config("info", foreground="#CFE9D8")
        self.log._textbox.tag_config("step", foreground=PL_PINK)
        self.log._textbox.tag_config("ok", foreground=PL_GREEN)
        self.log._textbox.tag_config("warn", foreground="#FFC94A")
        self.log._textbox.tag_config("err", foreground=PL_ERROR)
        self.log._textbox.tag_config("dim", foreground=PL_MUTED)

    def _build_footer(self) -> None:
        foot = ctk.CTkFrame(self, fg_color="#0F0014", corner_radius=0, height=40)
        foot.grid(row=3, column=0, sticky="ew")
        foot.grid_propagate(False)
        foot.grid_columnconfigure(1, weight=1)

        self.status_dot = ctk.CTkLabel(foot, text="●", text_color=PL_MUTED,
                                       font=ctk.CTkFont(size=14), width=18)
        self.status_dot.grid(row=0, column=0, padx=(20, 4), pady=10)

        self.status_lbl = ctk.CTkLabel(foot, text="Ready",
                                       font=ctk.CTkFont(size=12), text_color=PL_MUTED,
                                       anchor="w")
        self.status_lbl.grid(row=0, column=1, sticky="ew")

        self.open_btn = ctk.CTkButton(
            foot, text="Open output", width=110, height=26, corner_radius=6,
            fg_color="transparent", hover_color="#2A0033", text_color=PL_PINK,
            border_color=PL_PINK, border_width=1, state="disabled",
            command=self._open_output,
        )
        self.open_btn.grid(row=0, column=2, padx=16, pady=7)

    # ------------------------------- actions --------------------------------
    def _pick(self, var: ctk.StringVar, kind: str) -> None:
        if kind == "folder":
            path = filedialog.askdirectory()
        else:
            path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv"), ("All files", "*.*")])
        if path:
            var.set(path)

    def _on_run(self) -> None:
        if self.running:
            return
        raw = Path(self.raw_dir_var.get().strip())
        matches = Path(self.matches_var.get().strip())
        out = Path(self.out_var.get().strip())
        if not raw.is_dir():
            messagebox.showerror("Invalid path", f"Raw CSV folder not found:\n{raw}")
            return
        if not matches.is_file():
            messagebox.showerror("Invalid path", f"Matches.csv not found:\n{matches}")
            return
        if not str(out):
            messagebox.showerror("Invalid path", "Please choose an output folder.")
            return

        self._reset_steps()
        self.log.delete("1.0", "end")
        self._append("Starting pipeline…\n", "step")
        self._set_status("Running…", PL_PINK, running=True)
        self.running = True
        self.cancel_event.clear()
        self.run_btn.configure(state="disabled", text="RUNNING…", fg_color="#7A0F47")
        self.open_btn.configure(state="disabled")

        threading.Thread(
            target=self._worker, args=(raw, matches, out), daemon=True
        ).start()

    def _worker(self, raw: Path, matches: Path, out: Path) -> None:
        try:
            ctx = Ctx(on_log=lambda m: self.q.put(("log", ("info", m))))

            steps = [
                (1, lambda: step1_load(ctx, raw, matches)),
                (2, lambda: step2_structure(ctx)),
                (3, lambda: step3_team_names(ctx)),
                (4, lambda: step4_types(ctx)),
                (5, lambda: step5_people(ctx)),
                (6, lambda: step6_penalties(ctx)),
                (7, lambda: step7_league_tables(ctx)),
                (8, lambda: step8_matches(ctx)),
            ]
            for num, fn in steps:
                if self.cancel_event.is_set():
                    self.q.put(("cancelled", None))
                    return
                self.q.put(("step_start", num))
                fn()
                self.q.put(("step_end", num))

            if self.cancel_event.is_set():
                self.q.put(("cancelled", None))
                return
            self.q.put(("step_start", 9))
            colmap = step9_rename(ctx)
            self.q.put(("step_end", 9))

            if self.cancel_event.is_set():
                self.q.put(("cancelled", None))
                return
            self.q.put(("step_start", 10))
            bad = step10_write(ctx, out, colmap)
            self.q.put(("step_end", 10))

            self.q.put(("done", (out, bad)))
        except Exception:
            self.q.put(("error", traceback.format_exc()))

    def _open_output(self) -> None:
        if not self.last_out or not self.last_out.exists():
            return
        path = str(self.last_out / "clean")
        if sys.platform == "darwin":
            subprocess.Popen(["open", path])
        elif sys.platform == "win32":
            subprocess.Popen(["explorer", path])
        else:
            subprocess.Popen(["xdg-open", path])

    # --------------------------- queue polling -------------------------------
    def _poll(self) -> None:
        try:
            while True:
                kind, payload = self.q.get_nowait()
                self._handle(kind, payload)
        except queue.Empty:
            pass
        self.after(40, self._poll)

    def _handle(self, kind: str, payload) -> None:
        if kind == "log":
            tag, msg = payload
            self._append(msg + "\n", tag)
        elif kind == "step_start":
            self.current_step = payload
            self._set_step(payload, "running")
        elif kind == "step_end":
            self._set_step(payload, "done")
        elif kind == "done":
            out, bad = payload
            self.running = False
            self.last_out = out
            self.run_btn.configure(state="normal", text="▶   RUN PIPELINE",
                                   fg_color=PL_PINK)
            self.open_btn.configure(state="normal")
            self._set_status("Complete  ·  outputs written to " + str(out), PL_GREEN)
            self._append("\n✓ Pipeline complete.\n", "ok")
            if bad is not None:
                self._append("⚠ WARNING — unexplained NULLs:\n", "warn")
                for r in bad.itertuples():
                    self._append(f"   {r.dataset}.{r.column}  ({r.null_count})\n", "warn")
        elif kind == "cancelled":
            self.running = False
            self.run_btn.configure(state="normal", text="▶   RUN PIPELINE",
                                   fg_color=PL_PINK)
            self._set_status("Cancelled", PL_ERROR)
            self._append("\n✗ Cancelled.\n", "err")
        elif kind == "error":
            self.running = False
            self.run_btn.configure(state="normal", text="▶   RUN PIPELINE",
                                   fg_color=PL_PINK)
            self._set_status("Error — see log", PL_ERROR)

            # Highlight the failed step in red
            if 1 <= self.current_step <= len(self.STEPS):
                self.step_dots[self.current_step - 1].configure(text="✗", text_color=PL_ERROR)

            # Print to log
            error_msg = str(payload)
            self._append("\n✗ ERROR\n", "err")
            for line in error_msg.splitlines():
                self._append("   " + line + "\n", "dim")

            # Immediate popup so the user doesn't miss the error
            short_msg = error_msg.strip().split("\n")[-1]
            messagebox.showerror(
                "Pipeline Error",
                f"An error occurred at Step {self.current_step} ({self.STEPS[self.current_step-1]}):\n\n{short_msg}\n\nSee the log output for the full traceback."
            )

    # ------------------------------ helpers ---------------------------------
    def _append(self, text: str, tag: str = "info") -> None:
        self.log.insert("end", text, tag)
        self.log.see("end")

    def _set_status(self, text: str, color: str, running: bool = False) -> None:
        self.status_lbl.configure(text=text, text_color=color)
        self.status_dot.configure(text_color=color)

    def _reset_steps(self) -> None:
        self.current_step = 0
        for dot in self.step_dots:
            dot.configure(text="○", text_color=PL_MUTED)

    def _set_step(self, idx: int, state: str) -> None:
        if not (1 <= idx <= len(self.STEPS)):
            return
        dot = self.step_dots[idx - 1]
        if state == "running":
            dot.configure(text="◉", text_color=PL_PINK)
            self._set_status(f"Step {idx}/{len(self.STEPS)} — {self.STEPS[idx-1]}", PL_PINK)
        elif state == "done":
            dot.configure(text="✓", text_color=PL_GREEN)


# =============================================================================
# 3. ENTRY POINT
# =============================================================================
def main() -> None:
    app = PipelineApp()
    app.mainloop()


if __name__ == "__main__":
    main()
