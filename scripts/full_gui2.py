#!/usr/bin/env python3
"""
Pitchside — Premier League Data Studio
======================================
A modular desktop "lab" for Premier League data.

Modules (sidebar pages)
    Overview   status of your datasets and shortcuts
    Pipeline   scrape FBref + football-data.co.uk, then clean the files
    Modeling   turn the clean files into a star schema (dimensions + facts)
    Analysis   run statistical tests, generate charts and build the PDF report

Add a module
    1. Subclass ``Page`` and build your widgets in ``build()``.
    2. Append the class to ``PAGES`` (near the bottom of this file).
    The sidebar entry, header and navigation are created for you.

Requires:
    pip install customtkinter pillow selenium undetected-chromedriver pandas requests lxml numpy

Place this file next to ``epl_scrap.py`` and the ``football_dwh`` folder, then run:
    python full_gui.py
"""
from __future__ import annotations

import importlib
import json
import logging
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageTk

try:
    import epl_scrap as core
    SCRAPER_AVAILABLE = True
except ImportError:
    SCRAPER_AVAILABLE = False
    core = None  # type: ignore

try:
    import datamodeling as dwh
    from datamodeling.facts import FACT_BUILDERS
    from datamodeling.integrity import PRIMARY_KEYS, find_violations
    DWH_AVAILABLE = True
except ImportError:
    DWH_AVAILABLE = False
    FACT_BUILDERS, PRIMARY_KEYS = {}, {}

DATAANALYSIS_DIR = Path(__file__).resolve().parent / "dataanalysis"
try:
    import yaml  # type: ignore
    _parent_dir = str(Path(__file__).resolve().parent)
    if _parent_dir not in sys.path:
        sys.path.insert(0, _parent_dir)
    if DATAANALYSIS_DIR.is_dir() and str(DATAANALYSIS_DIR) not in sys.path:
        sys.path.insert(0, str(DATAANALYSIS_DIR))
    import data as da_data  # type: ignore
    import tests as da_tests  # type: ignore
    import charts as da_charts  # type: ignore
    import pdf_report as da_pdf_report  # type: ignore
    import report as da_report  # type: ignore
    da_main = importlib.import_module("dataanalysis.__main__")
    ANALYSIS_AVAILABLE = True
except Exception:
    ANALYSIS_AVAILABLE = False
    yaml = None  # type: ignore
    da_data = da_tests = da_charts = da_pdf_report = da_report = da_main = None  # type: ignore


# =============================================================================
# THEME  —  colours sampled from the Pitchside brand sheet
# =============================================================================
BRAND_NAVY = "#0A333F"   # logo background
BRAND_TEAL = "#14A3B5"
BRAND_GOLD = "#D6A51F"

BG        = "#07181F"    # app background
SIDEBAR   = BRAND_NAVY
CARD      = "#0C242E"
FIELD     = "#102F3B"
BORDER    = "#1B404D"
TEXT      = "#EEF5F7"
MUTED     = "#7F9DA8"
TEAL      = BRAND_TEAL
TEAL_DARK = "#0F8595"
GOLD      = BRAND_GOLD
ERROR     = "#FF6B7A"
AMBER     = "#F0902C"
CONSOLE   = "#05131A"

if sys.platform == "win32":
    UI_FONT, MONO_FONT = "Segoe UI", "Consolas"
elif sys.platform == "darwin":
    UI_FONT, MONO_FONT = "Helvetica Neue", "Menlo"
else:
    UI_FONT, MONO_FONT = "DejaVu Sans", "DejaVu Sans Mono"


def font(size: int = 12, bold: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(family=UI_FONT, size=size, weight="bold" if bold else "normal")


# =============================================================================
# LOGO  —  drawn from the brand sheet, anti-aliased at any size
# =============================================================================
def render_logo(size: int, background: str | None = None) -> Image.Image:
    """Return the Pitchside 'P' mark as a square RGBA image of ``size`` px.

    Coordinates are in a 720 x 720 design grid; the image is drawn large and
    scaled down so that the edges stay smooth.
    """
    ss = 2048
    k = ss / 720.0
    img = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # design grid origin: the mark spans x 72..765, y 135..765 in the reference
    ox, oy = 58.5, 90.0

    def box(x0, y0, x1, y1):
        return [(x0 - ox) * k, (y0 - oy) * k, (x1 - ox) * k, (y1 - oy) * k]

    def rect(x0, y0, x1, y1, fill):
        d.rectangle(box(x0, y0, x1, y1), fill=fill)

    clear = (0, 0, 0, 0)

    # --- gold bowl of the P (outer half-ellipse minus inner half-ellipse) ---
    bowl = Image.new("RGBA", (ss, ss), clear)
    b = ImageDraw.Draw(bowl)
    b.pieslice(box(305, 135, 765, 668), -90, 90, fill=BRAND_GOLD)
    b.pieslice(box(354, 176, 716, 628), -90, 90, fill=clear)
    b.rectangle(box(0, 0, 535, 810), fill=clear)
    img.alpha_composite(bowl)
    rect(487, 135, 536, 176, BRAND_GOLD)
    rect(487, 628, 536, 668, BRAND_GOLD)

    # --- teal pitch outline ---
    rect(72, 135, 488, 176, BRAND_TEAL)      # top touchline
    rect(72, 725, 488, 765, BRAND_TEAL)      # bottom touchline
    rect(72, 135, 111, 765, BRAND_TEAL)      # spine

    # --- penalty boxes ---
    for y0, y1, iy0, iy1 in ((135, 265, 176, 227), (626, 765, 663, 725)):
        rect(197, y0, 488, y1, BRAND_TEAL)
        rect(234, iy0, 452, iy1, clear)

    # --- halfway line: teal, then gold towards the bowl ---
    rect(110, 427, 540, 458, BRAND_TEAL)
    rect(540, 427, 720, 458, BRAND_GOLD)

    # --- centre circle (ring) and kick-off dot ---
    d.ellipse(box(240, 338, 444, 546), outline=BRAND_TEAL, width=round(34 * k))
    d.ellipse(box(534, 388, 642, 496), fill=BRAND_GOLD)

    if background:
        base = Image.new("RGBA", (ss, ss), background)
        pad = int(ss * 0.1)
        base.alpha_composite(img.resize((ss - 2 * pad,) * 2, Image.LANCZOS), (pad, pad))
        img = base
    return img.resize((size, size), Image.LANCZOS)


# =============================================================================
# CLEANING CORE
# -----------------------------------------------------------------------------
# Identical to epl_gui.py EXCEPT:
#   * RAW_FILES values have no `_2021_2026` suffix  (span-free filenames)
#   * the `oppenent` typo is fixed so filenames match scraped output
#   * MATCHES_OUT / MATCHES_ODDS_OUT have no span
#   * out_name() is now a plain lookup
# =============================================================================
RAW_FILES = {
    "players_stats":       "epl_players_stats.csv",
    "players_shooting":    "epl_players_shooting.csv",
    "keepers_stats":       "epl_keepers_stats.csv",
    "squad_stats":         "epl_squad_stats.csv",
    "squad_shooting":      "epl_squad_shooting.csv",
    "squad_goalkeeping":   "epl_squad_goalkeeping.csv",
    "squad_misc":          "epl_squad_misc.csv",
    "squad_playingtime":   "epl_squad_playingtime.csv",
    "opponent_stats":      "epl_opponent_stats.csv",
    "opponent_shooting":   "epl_opponent_shooting.csv",
    "opponent_goalkeeping": "epl_opponent_goalkeeping.csv",
    "opponent_misc":       "epl_opponent_misc.csv",
    "opponent_playingtime": "epl_opponent_playingtime.csv",
    "rank_overall":        "epl_rank_overall.csv",
    "rank_home_away":      "epl_rank_home_away.csv",
}
MATCHES_OUT       = "epl_matches.csv"
MATCHES_ODDS_OUT  = "epl_matches_odds_extra.csv"
MATCHES_RAW_NAME  = "epl_matches_raw.csv"   # scraped matches file (span-free)

PEOPLE = ["players_stats", "players_shooting", "keepers_stats"]
TEAM_TABLES = [k for k in RAW_FILES if k not in PEOPLE]
OPPONENT_TABLES = [k for k in RAW_FILES if k.startswith("opponent_")]
EXPECTED_TEAMS_PER_SEASON = 20
ODDS_MIN_FILL = 0.95

MATCHES_TEAM_MAP = {
    "Man City": "Manchester City", "Man United": "Manchester Utd",
    "Nott'm Forest": "Nottingham", "Leeds": "Leeds United",
    "Leicester": "Leicester City", "Norwich": "Norwich City",
    "Ipswich": "Ipswich Town", "Luton": "Luton Town",
}
MATCHES_RENAME = {
    "HomeTeam": "home_team", "AwayTeam": "away_team",
    "FTHG": "ft_home_goals", "FTAG": "ft_away_goals", "FTR": "ft_result",
    "HTHG": "ht_home_goals", "HTAG": "ht_away_goals", "HTR": "ht_result",
    "HS": "home_shots", "AS": "away_shots",
    "HST": "home_shots_on_target", "AST": "away_shots_on_target",
    "HF": "home_fouls", "AF": "away_fouls",
    "HC": "home_corners", "AC": "away_corners",
    "HY": "home_yellows", "AY": "away_yellows",
    "HR": "home_reds", "AR": "away_reds",
}
MATCH_CORE = ["Season", "Date", "Time", "HomeTeam", "AwayTeam", "FTHG", "FTAG",
              "FTR", "HTHG", "HTAG", "HTR", "Referee", "HS", "AS", "HST", "AST",
              "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR"]


# ----------------------------- helpers ---------------------------------------
def clean_header(c: str) -> str:
    return c.replace("\ufeff", "").replace("ï»¿", "").strip()


def snake(col: str) -> str:
    special = {"# Pl": "n_players", "90s": "playing_time_90s"}
    if col in special:
        return special[col]
    s = col.strip()
    s = s.replace("+/-", " plus_minus ").replace("+", " plus ").replace("-", " minus ")
    s = s.replace("%", " pct ").replace("/", " per ").replace(">", " over ")
    s = s.replace("<", " under ").replace(".", "_")
    s = re.sub(r"[^0-9a-zA-Z]+", "_", s).strip("_").lower()
    return ("x_" + s) if s and s[0].isdigit() else s


def season_start(season: pd.Series) -> pd.Series:
    return season.str[:4].astype(int)


class Ctx:
    def __init__(self, on_log=None) -> None:
        self.frames: dict[str, pd.DataFrame] = {}
        self.orig_cols: dict[str, list[str]] = {}
        self.dropped: dict[str, list[tuple[str, str]]] = {}
        self.log: list[dict] = []
        self.canonical_teams: set[str] = set()
        self.on_log = on_log or (lambda *_: None)

    def note(self, step, dataset, action, n=None, detail="") -> None:
        self.log.append({"step": step, "dataset": dataset, "action": action,
                         "rows_affected": n, "detail": detail})
        msg = f"[{step:>2}] {dataset:<18} {action}"
        if n is not None:
            msg += f"  ({n})"
        if detail:
            msg += f"  — {detail}"
        self.on_log(msg)

    def drop(self, name: str, cols, reason: str) -> None:
        df = self.frames[name]
        present = [c for c in cols if c in df.columns]
        self.frames[name] = df.drop(columns=present)
        for c in present:
            self.dropped.setdefault(name, []).append((c, reason))


def read_text_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def coalesce_duplicate_headers(df, ctx, name):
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
        ctx.note(1, name, f"merged duplicate column '{new}'",
                 int((s != "").sum()))
        out[new] = merged
    return pd.DataFrame(out)


def normalise_cells(df):
    changed = 0
    for c in df.columns:
        s = df[c]
        t = s.str.strip()
        changed += int((s != t).sum())
        df[c] = t.where(t != "", np.nan)
    return df, changed


def step1_load(ctx, raw_dir, matches_path):
    for name, fn in RAW_FILES.items():
        df = read_text_csv(raw_dir / fn)
        ctx.orig_cols[name] = list(df.columns)
        df, changed = normalise_cells(df)
        ctx.frames[name] = df
        season_info = ""
        if "Season" in df.columns:
            season_info = f"; seasons {df['Season'].min()}–{df['Season'].max()}"
        ctx.note(1, name, "loaded", len(df),
                 f"{df.shape[1]} columns{season_info}; {changed} cells trimmed")
    m = read_text_csv(matches_path)
    ctx.orig_cols["matches"] = list(m.columns)
    m = coalesce_duplicate_headers(m, ctx, "matches")
    m, changed = normalise_cells(m)
    ctx.frames["matches"] = m
    ctx.note(1, "matches", "loaded", len(m),
             f"{m.shape[1]} columns; {changed} cells trimmed")


def step2_structure(ctx):
    for name in PEOPLE:
        df = ctx.frames[name]
        hdr = df["Player"] == "Player"
        ctx.note(2, name, "dropped repeated header rows", int(hdr.sum()))
        df = df[~hdr].reset_index(drop=True)
        ctx.frames[name] = df
        ctx.drop(name, ["Rk"], "row counter, not data")
        ctx.drop(name, ["Matches"], "hyperlink text, constant 'Matches'")


def step3_team_names(ctx):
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
             f"{len(ctx.canonical_teams)} canonical clubs, 20/season")


def cast_numeric(df, skip=frozenset()):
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


def step4_types(ctx):
    for name in PEOPLE + TEAM_TABLES:
        n = cast_numeric(ctx.frames[name])
        ctx.note(4, name, "text -> numeric", n, "columns converted")


def step5_people(ctx):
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
        ctx.note(5, name, "added multi_club_season_flag",
                 int(df["multi_club_season_flag"].sum()))
        ctx.frames[name] = df
    a, b = ctx.frames["players_stats"], ctx.frames["players_shooting"]
    k = ["Player", "Squad", "Season", "Born"]
    if not a[k].astype("string").fillna("NA").equals(b[k].astype("string").fillna("NA")):
        raise ValueError("players_shooting not row-aligned with players_stats")
    ctx.note(5, "players_shooting", "row alignment with players_stats", len(b),
             "identical keys")


def rebuild_pkcon(misc, pkatt_source, label, ctx):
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


def step6_penalties(ctx):
    f = ctx.frames
    pk = lambda n: f[n][["Squad", "Season", "Performance_PKatt"]]
    f["squad_misc"] = rebuild_pkcon(f["squad_misc"], pk("opponent_stats"), "squad_misc", ctx)
    f["opponent_misc"] = rebuild_pkcon(f["opponent_misc"], pk("squad_stats"), "opponent_misc", ctx)
    for n in ("squad_misc", "opponent_misc"):
        ctx.drop(n, ["Performance_PKwon"],
                 "unreliable (under-counted) and blank for 2025-26")


def step7_league_tables(ctx):
    f = ctx.frames
    ro = f["rank_overall"]
    notes = ro["Notes"]
    ro["points_deduction"] = (
        pd.to_numeric(notes.str.extract(r"(\d+)-point deduction")[0]).fillna(0).astype("Int64")
    )
    clean = notes.str.replace(r"\s+\d+$", "", regex=True).str.replace(
        "Europa Conference League", "Conference League")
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
    ctx.note(7, "rank_overall", "parsed Notes",
             int((ro["points_deduction"] > 0).sum()), "deductions parsed")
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


def step8_matches(ctx):
    m = ctx.frames["matches"]
    for col in ["League", "Div"]:
        if col in m.columns:
            if set(m[col].dropna()) != {"E0"}:
                raise ValueError(f"Matches.csv is not purely E0 (found in {col})")
    ctx.drop("matches", ["League", "Div"], "constant 'E0'")
    m = ctx.frames["matches"]
    ctx.note(8, "matches", "verified all rows are E0", len(m))

    if "Date" in m.columns:
        m["Date"] = pd.to_datetime(m["Date"], format="%d/%m/%Y",
                                   errors="raise").dt.strftime("%Y-%m-%d")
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
    ctx.dropped["matches"] += [(c, f"moved to {MATCHES_ODDS_OUT} (sparse odds)")
                               for c in sparse]
    ctx.orig_cols["matches_odds_extra"] = ["match_id"] + sparse


def step9_rename(ctx):
    rows = []
    for name, df in ctx.frames.items():
        new_cols = [
            MATCHES_RENAME.get(c, snake(c)) if name == "matches" else snake(c)
            for c in df.columns
        ]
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
    "matches": {"away_shots": "SoT > shots, nulled",
                "away_shots_on_target": "SoT > shots, nulled",
                "home_shots": "SoT > shots, nulled",
                "home_shots_on_target": "SoT > shots, nulled"},
}


def null_report(ctx):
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
    return RAW_FILES[name]


def step10_write(ctx, out, colmap):
    (out / "clean").mkdir(parents=True, exist_ok=True)
    (out / "reports").mkdir(parents=True, exist_ok=True)
    for name, df in ctx.frames.items():
        df.to_csv(out / "clean" / out_name(name), index=False, encoding="utf-8")
        ctx.note(10, name, "written", len(df),
                 f"{out_name(name)}  ({df.shape[1]} columns)")
    pd.DataFrame(colmap).to_csv(out / "reports" / "column_map.csv", index=False)
    nr = null_report(ctx)
    nr.to_csv(out / "reports" / "remaining_nulls.csv", index=False)
    pd.DataFrame(ctx.log).to_csv(out / "reports" / "cleaning_log.csv", index=False)
    bad = nr[nr["reason"] == "UNEXPECTED"]
    return bad if len(bad) else None


# =============================================================================
# LOG BRIDGE  (worker thread → queue → Tk main loop)
# =============================================================================
class QueueLogHandler(logging.Handler):
    def __init__(self, q: queue.Queue) -> None:
        super().__init__()
        self.q = q

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
        except Exception:
            msg = record.getMessage()
        tag = "err" if record.levelno >= logging.ERROR else \
              "warn" if record.levelno >= logging.WARNING else "info"
        self.q.put(("log", tag, msg))


# =============================================================================
# REUSABLE WIDGETS  —  use these in new modules for a consistent look
# =============================================================================
class Card(ctk.CTkFrame):
    """Bordered surface with a title. Put content inside ``self.body``."""

    def __init__(self, parent, title: str, subtitle: str = "") -> None:
        super().__init__(parent, fg_color=CARD, corner_radius=14,
                         border_width=1, border_color=BORDER)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(self, text=title, font=font(15, True), text_color=TEXT,
                     anchor="w", height=22).grid(
            row=0, column=0, sticky="ew", padx=18, pady=(14, 0))
        if subtitle:
            ctk.CTkLabel(self, text=subtitle, font=font(11), text_color=MUTED,
                         anchor="w", height=18).grid(
                row=1, column=0, sticky="ew", padx=18)
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=2, column=0, sticky="nsew", padx=18, pady=(10, 16))
        self.body.grid_columnconfigure(0, weight=1)


def primary_button(parent, text, command, **kw):
    return ctk.CTkButton(parent, text=text, command=command, height=40,
                         corner_radius=10, fg_color=TEAL, hover_color=TEAL_DARK,
                         text_color="#FFFFFF", text_color_disabled="#9DB8C0",
                         font=font(13, True), **kw)


def ghost_button(parent, text, command, **kw):
    opts = dict(height=32, corner_radius=8, fg_color="transparent",
                hover_color=FIELD, text_color=TEXT, border_width=1,
                border_color=BORDER, font=font(12))
    opts.update(kw)
    return ctk.CTkButton(parent, text=text, command=command, **opts)


def console_card(parent, app: "PitchsideLab") -> Card:
    """A view of the shared log. Every console receives the same messages."""
    card = Card(parent, "Console")
    body = card.body
    body.grid_rowconfigure(0, weight=1)

    holder = ctk.CTkFrame(body, fg_color=CONSOLE, corner_radius=10)
    holder.grid(row=0, column=0, sticky="nsew")
    holder.grid_rowconfigure(0, weight=1)
    holder.grid_columnconfigure(0, weight=1)
    text = tk.Text(holder, bg=CONSOLE, fg=TEXT, insertbackground=TEAL,
                   relief="flat", bd=0, highlightthickness=0, wrap="word",
                   width=20, height=8, padx=8, pady=6,
                   font=(MONO_FONT, 10), selectbackground=TEAL,
                   state="disabled", spacing1=1, spacing3=2)
    text.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
    for tag, colour in (("info", "#C9E0E8"), ("step", TEAL), ("warn", AMBER),
                        ("err", ERROR), ("ok", GOLD), ("dim", MUTED)):
        text.tag_config(tag, foreground=colour)
    bar = ctk.CTkScrollbar(holder, command=text.yview, width=10,
                           fg_color="transparent", button_color=BORDER,
                           button_hover_color=TEAL)
    bar.grid(row=0, column=1, sticky="ns", padx=4, pady=8)
    text.configure(yscrollcommand=bar.set)
    app.consoles.append(text)

    ghost_button(card, "Clear", app._clear_log, width=64, height=26).place(
        relx=1.0, x=-18, y=12, anchor="ne")
    return card


def switch(parent, text, variable):
    return ctk.CTkSwitch(parent, text=text, variable=variable, font=font(12),
                         text_color=TEXT, progress_color=TEAL, fg_color=BORDER,
                         button_color=TEXT, button_hover_color=TEAL)


class Page(ctk.CTkFrame):
    """Base class for a lab module. Override the attributes and ``build``."""

    key = "page"
    title = "Page"
    description = ""

    def __init__(self, parent, app: "PitchsideLab") -> None:
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.build()

    def build(self) -> None:
        raise NotImplementedError

    def on_show(self) -> None:
        """Called every time the page becomes visible."""


# =============================================================================
# MODULE: OVERVIEW
# =============================================================================
class OverviewPage(Page):
    key = "overview"
    title = "Overview"
    description = "The state of your data at a glance"

    def build(self) -> None:
        self.grid_columnconfigure((0, 1, 2, 3, 4), weight=1, uniform="stat")
        self.stats: dict[str, tuple[ctk.CTkLabel, ctk.CTkLabel]] = {}
        for col, (key, title) in enumerate((("raw", "Raw tables"),
                                            ("matches", "Matches file"),
                                            ("clean", "Clean outputs"),
                                            ("model", "Model tables"),
                                            ("analysis", "Analysis report"))):
            card = Card(self, title)
            card.grid(row=0, column=col, sticky="nsew",
                      padx=(0 if col == 0 else 6, 0 if col == 4 else 6))
            value = ctk.CTkLabel(card.body, text="—", font=font(30, True),
                                 text_color=TEXT, anchor="w")
            value.grid(row=0, column=0, sticky="ew")
            note = ctk.CTkLabel(card.body, text="", font=font(11),
                                text_color=MUTED, anchor="w")
            note.grid(row=1, column=0, sticky="ew")
            self.stats[key] = (value, note)

        start = Card(self, "Start here",
                     "Scrape the seasons you need, clean them, model them into "
                     "dimension and fact tables, then run statistical analysis.")
        start.grid(row=1, column=0, columnspan=5, sticky="ew", pady=(12, 0))
        start.body.grid_columnconfigure(0, weight=0)
        primary_button(start.body, "Open pipeline",
                       lambda: self.app.show("pipeline"), width=180).grid(
            row=0, column=0, sticky="w")

    def _set(self, key: str, value: str, note: str, ready: bool) -> None:
        v, n = self.stats[key]
        v.configure(text=value, text_color=GOLD if ready else TEXT)
        n.configure(text=note)

    def on_show(self) -> None:
        """Count the files in the folders currently set on the Pipeline page."""
        raw = self.app.raw_dir_var.get().strip()
        matches = self.app.matches_var.get().strip()
        out = self.app.out_var.get().strip()
        total = len(RAW_FILES)

        found = sum((Path(raw) / f).is_file() for f in RAW_FILES.values()) if raw else 0
        self._set("raw", f"{found}/{total}",
                  "files found" if raw else "no folder selected", found == total)

        ok = bool(matches) and Path(matches).is_file()
        self._set("matches", "Ready" if ok else "—",
                  Path(matches).name if ok else "no file selected", ok)

        names = list(RAW_FILES.values()) + [MATCHES_OUT, MATCHES_ODDS_OUT]
        done = sum((Path(out) / "clean" / f).is_file() for f in names) if out else 0
        self._set("clean", f"{done}/{len(names)}",
                  "files written" if out else "no folder selected", done == len(names))

        model = self.app.model_out_var.get().strip()
        tables = DIMENSIONS + FACTS
        built = sum((Path(model) / f"{t}.csv").is_file() for t in tables) if model else 0
        self._set("model", f"{built}/{len(tables)}" if tables else "—",
                  "tables written" if model else "no folder selected",
                  bool(tables) and built == len(tables))

        a_out = self.app.analysis_out_var.get().strip()
        pdf_ok = bool(a_out) and (Path(a_out) / "report.pdf").is_file()
        json_ok = bool(a_out) and (Path(a_out) / "results.json").is_file()
        if pdf_ok:
            self._set("analysis", "Ready", "report.pdf", True)
        elif json_ok:
            self._set("analysis", "Tests", "results.json only", False)
        else:
            self._set("analysis", "—",
                      "no report yet" if a_out else "no folder selected", False)


# =============================================================================
# MODULE: PIPELINE
# =============================================================================
class PipelinePage(Page):
    key = "pipeline"
    title = "Collect & clean"
    description = "Collect Premier League data, then clean it"

    def build(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=450)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0, width=430,
            scrollbar_button_color=BORDER, scrollbar_button_hover_color=TEAL)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.grid_columnconfigure(0, weight=1)
        self._scrape_card(left).grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._clean_card(left).grid(row=1, column=0, sticky="ew")

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        self._steps_card(right).grid(row=0, column=0, sticky="ew", pady=(0, 12))
        console_card(right, self.app).grid(row=1, column=0, sticky="nsew")

    def _scrape_card(self, parent) -> Card:
        app = self.app
        card = Card(parent, "1 · Acquire", "FBref and football-data.co.uk")
        body = card.body

        seasons = ctk.CTkFrame(body, fg_color="transparent")
        seasons.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        seasons.grid_columnconfigure((0, 2), weight=1)
        self._menu(seasons, [str(y) for y in range(2017, 2027)],
                   app.start_var).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(seasons, text="to", text_color=MUTED, font=font(11)).grid(
            row=0, column=1, padx=10)
        self._menu(seasons, [str(y) for y in range(2018, 2028)],
                   app.end_var).grid(row=0, column=2, sticky="ew")

        for i, (label, var) in enumerate((
                ("FBref team + player stats", app.do_fbref),
                ("football-data.co.uk matches", app.do_matches),
                ("Headless browser", app.headless)), start=1):
            ctk.CTkSwitch(body, text=label, variable=var, font=font(12),
                          text_color=TEXT, progress_color=TEAL, fg_color=BORDER,
                          button_color=TEXT, button_hover_color=TEAL).grid(
                row=i, column=0, sticky="w", pady=3)

        app.scrape_btn = primary_button(body, "Scrape data", app._on_scrape)
        app.scrape_btn.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        if not SCRAPER_AVAILABLE:
            app.scrape_btn.configure(state="disabled", fg_color=BORDER,
                                     text="epl_scrap.py not found")
        return card

    def _menu(self, parent, values, var):
        return ctk.CTkOptionMenu(
            parent, values=values, variable=var, height=34, corner_radius=8,
            fg_color=FIELD, button_color=FIELD, button_hover_color=BORDER,
            text_color=TEXT, dropdown_fg_color=FIELD,
            dropdown_hover_color=BORDER, dropdown_text_color=TEXT, font=font(12))

    def _clean_card(self, parent) -> Card:
        app = self.app
        card = Card(parent, "2 · Clean", "Validate, fix and write analysis-ready files")
        body = card.body
        row = 0
        for label, var, kind in (("Raw CSV folder", app.raw_dir_var, "folder"),
                                 ("Matches CSV", app.matches_var, "file"),
                                 ("Output folder", app.out_var, "folder")):
            ctk.CTkLabel(body, text=label, font=font(11), text_color=MUTED,
                         anchor="w", height=18).grid(
                row=row, column=0, columnspan=2, sticky="w")
            ctk.CTkEntry(body, textvariable=var, height=32, corner_radius=8,
                         fg_color=FIELD, border_color=BORDER, border_width=1,
                         text_color=TEXT, font=font(12)).grid(
                row=row + 1, column=0, sticky="ew", pady=(0, 6))
            ghost_button(body, "Browse",
                         lambda v=var, k=kind: app._pick(v, k), width=76).grid(
                row=row + 1, column=1, padx=(8, 0), pady=(0, 6))
            row += 2

        app.clean_btn = primary_button(body, "Run cleaning", app._on_clean)
        app.clean_btn.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(8, 8))
        app.stop_btn = ghost_button(body, "Stop", app._on_stop, state="disabled")
        app.stop_btn.grid(row=row + 1, column=0, columnspan=2, sticky="ew")
        switch(body, "Build data model after cleaning", app.auto_model).grid(
            row=row + 2, column=0, columnspan=2, sticky="w", pady=(10, 0))
        return card

    def _steps_card(self, parent) -> Card:
        card = Card(parent, "Cleaning steps")
        body = card.body
        body.grid_columnconfigure((0, 1), weight=1, uniform="steps")
        half = (len(CLEAN_STEPS) + 1) // 2
        self.app.step_dots = []
        for i, name in enumerate(CLEAN_STEPS):
            line = ctk.CTkFrame(body, fg_color="transparent")
            line.grid(row=i % half, column=i // half, sticky="ew", padx=(0, 8))
            dot = ctk.CTkLabel(line, text="○", width=20, height=22,
                               font=font(13), text_color=MUTED)
            dot.pack(side="left")
            ctk.CTkLabel(line, text=name, font=font(12), height=22,
                         text_color=TEXT).pack(side="left", padx=(6, 0))
            self.app.step_dots.append(dot)
        return card


# =============================================================================
# MODULE: DATA MODELING  (football_dwh)
# =============================================================================
DIMENSIONS = list(PRIMARY_KEYS)
FACTS = list(FACT_BUILDERS)


def pretty(table: str) -> str:
    return table.split("_", 1)[1].replace("_", " ").capitalize()


class ModelingPage(Page):
    key = "modeling"
    title = "Data modeling"
    description = "Build a validated star schema from the clean files"

    def build(self) -> None:
        app = self.app
        self.grid_columnconfigure(0, weight=0, minsize=450)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0, width=430,
            scrollbar_button_color=BORDER, scrollbar_button_hover_color=TEAL)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.grid_columnconfigure(0, weight=1)

        card = Card(left, "3 · Model", "Dimensions are always built")
        card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        body = card.body
        row = 0
        for label, var in (("Clean data folder", app.model_in_var),
                           ("Model output folder", app.model_out_var)):
            ctk.CTkLabel(body, text=label, font=font(11), text_color=MUTED,
                         anchor="w", height=18).grid(row=row, column=0, sticky="w")
            ctk.CTkEntry(body, textvariable=var, height=32, corner_radius=8,
                         fg_color=FIELD, border_color=BORDER, border_width=1,
                         text_color=TEXT, font=font(12)).grid(
                row=row + 1, column=0, sticky="ew", pady=(0, 6))
            ghost_button(body, "Browse", lambda v=var: app._pick(v, "folder"),
                         width=76).grid(row=row + 1, column=1, padx=(8, 0), pady=(0, 6))
            row += 2
        switch(body, "Strict validation (fail on any violation)", app.strict).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(4, 10))
        app.model_btn = primary_button(body, "Build data model", app._on_model)
        app.model_btn.grid(row=row + 1, column=0, columnspan=2, sticky="ew")
        if not DWH_AVAILABLE:
            app.model_btn.configure(state="disabled", fg_color=BORDER,
                                    text="football_dwh folder not found")

        facts = Card(left, "Fact tables", "Choose what to build")
        facts.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        facts.body.grid_columnconfigure((0, 1), weight=1, uniform="facts")
        for i, name in enumerate(FACTS):
            ctk.CTkCheckBox(facts.body, text=pretty(name), variable=app.fact_vars[name],
                            font=font(12), text_color=TEXT, fg_color=TEAL,
                            hover_color=TEAL_DARK, border_color=BORDER,
                            checkbox_width=18, checkbox_height=18, border_width=2).grid(
                row=i // 2, column=i % 2, sticky="w", pady=3)

        league = Card(left, "League", "Change only for another league")
        league.grid(row=2, column=0, sticky="ew")
        league.body.grid_columnconfigure((0, 1), weight=1, uniform="league")
        for i, (label, var) in enumerate(zip(
                ("Code", "File prefix", "Name", "Country"), app.league_vars)):
            r, c = divmod(i, 2)
            ctk.CTkLabel(league.body, text=label, font=font(11), text_color=MUTED,
                         height=18).grid(row=r * 2, column=c, sticky="w", padx=(0, 8))
            ctk.CTkEntry(league.body, textvariable=var, height=30, corner_radius=8,
                         fg_color=FIELD, border_color=BORDER, border_width=1,
                         text_color=TEXT, font=font(12)).grid(
                row=r * 2 + 1, column=c, sticky="ew", padx=(0, 8), pady=(0, 6))

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        schema = Card(right, "Star schema", "Row counts appear after a build")
        schema.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        schema.body.grid_columnconfigure((0, 1), weight=1, uniform="schema")
        for col, (heading, names, colour) in enumerate((
                ("DIMENSIONS", DIMENSIONS, GOLD), ("FACTS", FACTS, TEAL))):
            column = ctk.CTkFrame(schema.body, fg_color="transparent")
            column.grid(row=0, column=col, sticky="new", padx=(0, 6) if col == 0 else (6, 0))
            column.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(column, text=heading, font=font(10, True), text_color=colour,
                         height=18).grid(row=0, column=0, sticky="w")
            for i, name in enumerate(names, start=1):
                tile = ctk.CTkFrame(column, fg_color=FIELD, corner_radius=7)
                tile.grid(row=i, column=0, sticky="ew", pady=2)
                tile.grid_columnconfigure(0, weight=1)
                ctk.CTkLabel(tile, text=pretty(name), font=font(11), text_color=TEXT,
                             height=22, anchor="w").grid(
                    row=0, column=0, sticky="w", padx=10, pady=1)
                count = ctk.CTkLabel(tile, text="—", font=font(11, True),
                                     text_color=MUTED, height=22)
                count.grid(row=0, column=1, padx=10, pady=1)
                app.table_counts[name] = count

        console_card(right, app).grid(row=1, column=0, sticky="nsew")


# =============================================================================
# MODULE REGISTRY  —  add new pages here
# =============================================================================


# =============================================================================
# MODULE: DATA ANALYSIS  (dataanalysis)
# =============================================================================
class AnalysisPage(Page):
    key = "analysis"
    title = "Data analysis"
    description = "Run statistical tests, generate charts and build the PDF report"

    def build(self) -> None:
        app = self.app
        self.grid_columnconfigure(0, weight=0, minsize=450)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0, width=430,
            scrollbar_button_color=BORDER, scrollbar_button_hover_color=TEAL)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.grid_columnconfigure(0, weight=1)

        card = Card(left, "4 · Analyse", "Statistical tests, charts & PDF report")
        card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        body = card.body
        row = 0
        for label, var, kind in (
                ("Modeled data folder", app.analysis_in_var, "folder"),
                ("Output folder", app.analysis_out_var, "folder"),
                ("Questions file (YAML)", app.questions_var, "yaml")):
            ctk.CTkLabel(body, text=label, font=font(11), text_color=MUTED,
                         anchor="w", height=18).grid(
                row=row, column=0, columnspan=2, sticky="w")
            ctk.CTkEntry(body, textvariable=var, height=32, corner_radius=8,
                         fg_color=FIELD, border_color=BORDER, border_width=1,
                         text_color=TEXT, font=font(12)).grid(
                row=row + 1, column=0, sticky="ew", pady=(0, 6))
            ghost_button(body, "Browse",
                         lambda v=var, k=kind: self._browse(v, k), width=76).grid(
                row=row + 1, column=1, padx=(8, 0), pady=(0, 6))
            row += 2

        ctk.CTkLabel(body, text="Significance level (alpha)", font=font(11),
                     text_color=MUTED, anchor="w", height=18).grid(
            row=row, column=0, columnspan=2, sticky="w")
        ctk.CTkEntry(body, textvariable=app.alpha_var, height=32, corner_radius=8,
                     fg_color=FIELD, border_color=BORDER, border_width=1,
                     text_color=TEXT, font=font(12)).grid(
            row=row + 1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        row += 2

        app.analysis_btn = primary_button(
            body, "Run full analysis", lambda: app._on_analysis("full"))
        app.analysis_btn.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(2, 8))

        btns = ctk.CTkFrame(body, fg_color="transparent")
        btns.grid(row=row + 1, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        btns.grid_columnconfigure((0, 1), weight=1, uniform="abtn")
        app.analysis_tests_btn = ghost_button(
            btns, "Run tests only", lambda: app._on_analysis("tests"))
        app.analysis_tests_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        app.analysis_charts_btn = ghost_button(
            btns, "Generate charts", lambda: app._on_analysis("charts"))
        app.analysis_charts_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        btns2 = ctk.CTkFrame(body, fg_color="transparent")
        btns2.grid(row=row + 2, column=0, columnspan=2, sticky="ew")
        btns2.grid_columnconfigure((0, 1), weight=1, uniform="abtn2")
        app.analysis_pdf_btn = ghost_button(
            btns2, "Build PDF report", lambda: app._on_analysis("pdf"))
        app.analysis_pdf_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        app.analysis_open_pdf_btn = ghost_button(
            btns2, "Open PDF report", app._open_analysis_pdf)
        app.analysis_open_pdf_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        if not ANALYSIS_AVAILABLE:
            app.analysis_btn.configure(state="disabled", fg_color=BORDER,
                                       text="dataanalysis folder not found")
            for b in (app.analysis_tests_btn, app.analysis_charts_btn, app.analysis_pdf_btn):
                b.configure(state="disabled")

        sections_card = Card(left, "Question sections", "Choose which sections to include")
        sections_card.grid(row=1, column=0, sticky="ew")
        sbody = sections_card.body
        sbar = ctk.CTkFrame(sbody, fg_color="transparent")
        sbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        sbar.grid_columnconfigure((0, 1), weight=1)
        ghost_button(sbar, "Select all", lambda: self._set_all_sections(True),
                     height=28).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ghost_button(sbar, "Clear", lambda: self._set_all_sections(False),
                     height=28).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self.sections_frame = ctk.CTkFrame(sbody, fg_color="transparent")
        self.sections_frame.grid(row=1, column=0, sticky="ew")
        self.sections_frame.grid_columnconfigure(0, weight=1)
        app.analysis_page_ref = self
        self.refresh_sections()

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        res_card = Card(right, "Analysis results",
                        "Test statistics and Holm-adjusted p-values appear after a run")
        res_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        app.analysis_summary_lbl = ctk.CTkLabel(
            res_card.body, text="No results yet", font=font(11, True),
            text_color=MUTED, anchor="w")
        app.analysis_summary_lbl.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        app.analysis_results_frame = ctk.CTkScrollableFrame(
            res_card.body, fg_color="transparent", corner_radius=0, height=220,
            scrollbar_button_color=BORDER, scrollbar_button_hover_color=TEAL)
        app.analysis_results_frame.grid(row=1, column=0, sticky="nsew")
        app.analysis_results_frame.grid_columnconfigure(0, weight=1)

        console_card(right, app).grid(row=1, column=0, sticky="nsew")

    def _browse(self, var: tk.StringVar, kind: str) -> None:
        if kind == "yaml":
            self.app._pick(var, "yaml",
                           filetypes=[("YAML", "*.yaml *.yml"), ("All files", "*.*")])
            self.refresh_sections()
        else:
            self.app._pick(var, kind)

    def _set_all_sections(self, val: bool) -> None:
        for var in self.app.section_vars.values():
            var.set(val)

    def refresh_sections(self) -> None:
        for child in self.sections_frame.winfo_children():
            child.destroy()
        counts = self.app._load_questions_meta()
        if not counts:
            ctk.CTkLabel(self.sections_frame, text="No questions loaded",
                         font=font(11), text_color=MUTED, anchor="w").grid(
                row=0, column=0, sticky="w")
            return
        for i, (sec, cnt) in enumerate(counts.items()):
            var = self.app.section_vars.setdefault(sec, tk.BooleanVar(value=True))
            ctk.CTkCheckBox(
                self.sections_frame, text=f"{sec} ({cnt})", variable=var,
                font=font(12), text_color=TEXT, fg_color=TEAL,
                hover_color=TEAL_DARK, border_color=BORDER,
                checkbox_width=18, checkbox_height=18, border_width=2).grid(
                row=i, column=0, sticky="w", pady=3)

PAGES: list[type[Page]] = [OverviewPage, PipelinePage, ModelingPage, AnalysisPage]

CLEAN_STEPS = [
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


# =============================================================================
# APPLICATION SHELL
# =============================================================================
class PitchsideLab(ctk.CTk):
    def __init__(self) -> None:
        ctk.set_appearance_mode("dark")
        super().__init__()
        self.title("Pitchside · Premier League Data Studio")
        self.geometry("1340x840")
        self.minsize(1180, 720)
        self.configure(fg_color=BG)

        self.q: queue.Queue = queue.Queue()
        self.stop_event = threading.Event()
        self.scrape_running = False
        self.clean_running = False
        self.model_running = False
        self.analysis_running = False
        self.consoles: list[tk.Text] = []
        self.table_counts: dict[str, ctk.CTkLabel] = {}
        self.current_step = 0
        self.last_out: Path | None = None
        self.pages: dict[str, Page] = {}
        self.nav: dict[str, ctk.CTkButton] = {}

        self.start_var  = tk.StringVar(value="2021")
        self.end_var    = tk.StringVar(value="2026")
        self.do_fbref   = tk.BooleanVar(value=True)
        self.do_matches = tk.BooleanVar(value=True)
        self.headless   = tk.BooleanVar(value=True)
        self.raw_dir_var = tk.StringVar()
        self.matches_var = tk.StringVar()
        self.out_var     = tk.StringVar()
        self.model_in_var  = tk.StringVar()
        self.model_out_var = tk.StringVar()
        self.strict     = tk.BooleanVar(value=True)
        self.analysis_in_var  = tk.StringVar()
        self.analysis_out_var = tk.StringVar(
            value=str(DATAANALYSIS_DIR) if DATAANALYSIS_DIR.is_dir() else "")
        default_q = DATAANALYSIS_DIR / "questions.yaml"
        self.questions_var = tk.StringVar(
            value=str(default_q) if default_q.is_file() else "")
        self.alpha_var = tk.StringVar(value="0.05")
        self.section_vars: dict[str, tk.BooleanVar] = {}
        self.analysis_page_ref: AnalysisPage | None = None
        self.auto_model = tk.BooleanVar(value=DWH_AVAILABLE)
        self.fact_vars  = {n: tk.BooleanVar(value=True) for n in FACTS}
        defaults = dwh.LeagueInfo() if DWH_AVAILABLE else None
        # order matches the League card: code, file prefix, name, country
        self.league_vars = [tk.StringVar(value=getattr(defaults, a, ""))
                            for a in ("code", "file_prefix", "name", "country")]

        self._setup_logging()
        self._set_icon()
        self._build()
        self.show(PAGES[0].key)
        self._poll()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_logging(self) -> None:
        self.logger = logging.getLogger("analytic_lab")
        self.logger.setLevel(logging.INFO)
        self.logger.handlers.clear()
        h = QueueLogHandler(self.q)
        h.setFormatter(logging.Formatter("%(asctime)s  %(message)s", datefmt="%H:%M:%S"))
        self.logger.addHandler(h)
        self.logger.propagate = False
        # show the modelling package's own log messages in the console
        model_log = logging.getLogger("football_dwh")
        model_log.setLevel(logging.INFO)
        model_log.handlers[:] = [h]
        model_log.propagate = False

    def _set_icon(self) -> None:
        self._icon = ImageTk.PhotoImage(render_logo(256, background=BRAND_NAVY))
        self.iconphoto(True, self._icon)
        if sys.platform == "win32":
            # CustomTkinter replaces the Windows icon unless iconbitmap is set.
            ico = Path(tempfile.gettempdir()) / "pitchside.ico"
            try:
                render_logo(256, background=BRAND_NAVY).save(ico)
                self.iconbitmap(str(ico))
            except (OSError, tk.TclError):
                pass

    # -------------------------- layout --------------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=22, pady=(16, 0))
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(main, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        head.grid_columnconfigure(0, weight=1)
        self.page_title = ctk.CTkLabel(head, text="", font=font(22, True),
                                       text_color=TEXT, anchor="w", height=30)
        self.page_title.grid(row=0, column=0, sticky="w")
        self.page_desc = ctk.CTkLabel(head, text="", font=font(12),
                                      text_color=MUTED, anchor="w", height=18)
        self.page_desc.grid(row=1, column=0, sticky="w")
        self.pill = ctk.CTkLabel(head, text="IDLE", width=104, height=28,
                                 corner_radius=14, fg_color=FIELD,
                                 text_color=MUTED, font=font(11, True))
        self.pill.grid(row=0, column=1, rowspan=2)

        container = ctk.CTkFrame(main, fg_color="transparent")
        container.grid(row=1, column=0, sticky="nsew")
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)
        for cls in PAGES:
            page = cls(container, self)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[cls.key] = page

        self._build_status_bar(main)

    def _build_sidebar(self) -> None:
        side = ctk.CTkFrame(self, fg_color=SIDEBAR, corner_radius=0, width=270)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(2, weight=1)

        # horizontal lock-up:  mark | PITCHSIDE / tagline
        brand = ctk.CTkFrame(side, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="w", padx=16, pady=(22, 26))
        mark = ctk.CTkImage(render_logo(256), size=(54, 54))
        ctk.CTkLabel(brand, text="", image=mark).grid(row=0, column=0, rowspan=2)
        ctk.CTkFrame(brand, width=2, height=44, fg_color="#FFFFFF",
                     corner_radius=0).grid(row=0, column=1, rowspan=2, padx=10)
        ctk.CTkLabel(brand, text="PITCHSIDE", font=font(23, True), height=30,
                     text_color="#FFFFFF").grid(row=0, column=2, sticky="sw")
        tag = tk.Frame(brand, bg=SIDEBAR)
        tag.grid(row=1, column=2, sticky="nw")
        for words, colour in (("PREMIER LEAGUE", TEXT), (" • ", GOLD),
                              ("DATA STUDIO", TEXT)):
            ctk.CTkLabel(tag, text=words, font=font(8, True), text_color=colour,
                         width=0, height=14).pack(side="left")

        nav = ctk.CTkFrame(side, fg_color="transparent")
        nav.grid(row=1, column=0, sticky="ew", padx=14)
        nav.grid_columnconfigure(0, weight=1)
        for i, cls in enumerate(PAGES):
            btn = ctk.CTkButton(nav, text=cls.title, anchor="w", height=40,
                                corner_radius=10, font=font(13),
                                fg_color="transparent", hover_color=FIELD,
                                command=lambda k=cls.key: self.show(k))
            btn.grid(row=i, column=0, sticky="ew", pady=2)
            self.nav[cls.key] = btn

    def _build_status_bar(self, parent) -> None:
        bar = ctk.CTkFrame(parent, fg_color="transparent", height=48)
        bar.grid(row=2, column=0, sticky="ew", pady=(6, 6))
        bar.grid_columnconfigure(1, weight=1)
        self.status_dot = ctk.CTkLabel(bar, text="●", text_color=MUTED,
                                       font=font(13), width=16)
        self.status_dot.grid(row=0, column=0, padx=(2, 8))
        self.status_lbl = ctk.CTkLabel(bar, text="Ready", font=font(12),
                                       text_color=MUTED, anchor="w", width=100)
        self.status_lbl.grid(row=0, column=1, sticky="ew")
        self.progress = ctk.CTkProgressBar(bar, width=240, height=6,
                                           fg_color=FIELD, progress_color=TEAL)
        self.progress.set(0)
        self.progress.grid(row=0, column=2, padx=14)
        self.open_btn = ghost_button(bar, "Open output", self._open_output,
                                     width=116, state="disabled")
        self.open_btn.grid(row=0, column=3)

    def show(self, key: str) -> None:
        page = self.pages[key]
        page.tkraise()
        self.page_title.configure(text=page.title)
        self.page_desc.configure(text=page.description)
        for k, btn in self.nav.items():
            btn.configure(fg_color=TEAL if k == key else "transparent",
                          hover_color=TEAL_DARK if k == key else FIELD,
                          text_color="#FFFFFF" if k == key else TEXT)
        page.on_show()

    # -------------------------- helpers -------------------------------------
    def _pick(self, var: tk.StringVar, kind: str, filetypes=None) -> None:
        if kind == "folder":
            path = filedialog.askdirectory()
        else:
            ft = filetypes or [("CSV", "*.csv"), ("All files", "*.*")]
            path = filedialog.askopenfilename(filetypes=ft)
        if path:
            var.set(path)

    def _append(self, text: str, tag: str = "info") -> None:
        for view in self.consoles:
            view.configure(state="normal")
            view.insert("end", text, tag)
            if int(view.index("end-1c").split(".")[0]) > 4000:
                view.delete("1.0", "600.0")
            view.see("end")
            view.configure(state="disabled")

    def _clear_log(self) -> None:
        for view in self.consoles:
            view.configure(state="normal")
            view.delete("1.0", "end")
            view.configure(state="disabled")

    @property
    def busy(self) -> bool:
        return self.scrape_running or self.clean_running or self.model_running or self.analysis_running

    def _set_status(self, text: str, color: str) -> None:
        self.status_lbl.configure(text=text, text_color=color)
        self.status_dot.configure(text_color=color)

    def _pill(self, text: str, colour: str) -> None:
        self.pill.configure(
            text=text, fg_color=colour,
            text_color=TEXT if colour in (MUTED, FIELD) else CONSOLE)

    def _reset_steps(self) -> None:
        self.current_step = 0
        for dot in self.step_dots:
            dot.configure(text="○", text_color=MUTED)

    def _set_step(self, idx: int, state: str) -> None:
        if not (1 <= idx <= len(CLEAN_STEPS)):
            return
        dot = self.step_dots[idx - 1]
        if state == "running":
            dot.configure(text="◉", text_color=TEAL)
            self._set_status(
                f"Step {idx}/{len(CLEAN_STEPS)} — {CLEAN_STEPS[idx-1]}", TEAL)
        elif state == "done":
            dot.configure(text="✓", text_color=GOLD)
        elif state == "error":
            dot.configure(text="✗", text_color=ERROR)

    def _set_busy(self, busy: bool, stage: str = "") -> None:
        if SCRAPER_AVAILABLE:
            self.scrape_btn.configure(
                state="disabled" if busy else "normal",
                fg_color=BORDER if busy else TEAL,
                text="Running…" if busy and stage == "scrape" else "Scrape data")
        self.clean_btn.configure(
            state="disabled" if busy else "normal",
            fg_color=BORDER if busy else TEAL,
            text="Running…" if busy and stage == "clean" else "Run cleaning")
        if DWH_AVAILABLE:
            self.model_btn.configure(
                state="disabled" if busy else "normal",
                fg_color=BORDER if busy else TEAL,
                text="Building…" if busy and stage == "model" else "Build data model")
        if ANALYSIS_AVAILABLE:
            self.analysis_btn.configure(
                state="disabled" if busy else "normal",
                fg_color=BORDER if busy else TEAL,
                text="Analysing…" if busy and stage == "analysis" else "Run full analysis")
            for b in (self.analysis_tests_btn, self.analysis_charts_btn, self.analysis_pdf_btn):
                b.configure(state="disabled" if busy else "normal")
        # a model build is a single short call, so it has nothing to stop
        can_stop = busy and stage != "model"
        self.stop_btn.configure(state="normal" if can_stop else "disabled",
                                border_color=TEAL if can_stop else BORDER)

    def _open_output(self) -> None:
        if not self.last_out or not self.last_out.exists():
            return
        path = str(self.last_out)
        if sys.platform == "darwin":
            subprocess.Popen(["open", path])
        elif sys.platform == "win32":
            subprocess.Popen(["explorer", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def _on_close(self) -> None:
        self.stop_event.set()
        self.destroy()

    # ========================================================================
    # ACTIONS
    # ========================================================================
    def _begin(self, stage: str, label: str) -> None:
        self.stop_event.clear()
        if stage not in ("model", "analysis"):
            self._reset_steps()
        self.progress.set(0)
        self._set_busy(True, stage)
        self._pill(label, TEAL)
        self._set_status(label.capitalize() + "…", TEAL)

    def _on_scrape(self) -> None:
        if self.busy:
            return
        if not SCRAPER_AVAILABLE:
            messagebox.showerror(
                "Scraper unavailable",
                "epl_scrap.py not found.\nPlace it next to this file to enable scraping.")
            return
        try:
            start = int(self.start_var.get())
            end   = int(self.end_var.get())
        except ValueError:
            messagebox.showerror("Invalid season", "Please choose valid start/end seasons.")
            return
        if end <= start:
            messagebox.showerror("Invalid range", "End season must be after start season.")
            return
        # read Tk variables here: the worker thread must not touch Tk
        fbref, matches, headless = (self.do_fbref.get(), self.do_matches.get(),
                                    self.headless.get())
        if not fbref and not matches:
            messagebox.showerror("Nothing selected",
                                 "Enable at least one data source to scrape.")
            return

        self.scrape_running = True
        self._begin("scrape", "SCRAPING")
        self._append("\n══ SCRAPE  ·  %d → %d ══\n" % (start, end), "step")
        threading.Thread(target=self._scrape_worker,
                         args=(start, end, fbref, matches, headless),
                         daemon=True).start()

    def _on_clean(self) -> None:
        if self.busy:
            return
        raw_s     = self.raw_dir_var.get().strip()
        matches_s = self.matches_var.get().strip()
        out_s     = self.out_var.get().strip()
        # check the strings: Path("") silently becomes the current folder
        if not raw_s or not matches_s or not out_s:
            messagebox.showerror("Missing path",
                                 "Choose the raw folder, matches CSV and output folder.")
            return
        raw, matches, out = Path(raw_s), Path(matches_s), Path(out_s)
        if not raw.is_dir():
            messagebox.showerror("Invalid path", f"Raw CSV folder not found:\n{raw}")
            return
        if not matches.is_file():
            messagebox.showerror("Invalid path", f"Matches CSV not found:\n{matches}")
            return

        missing = [fn for fn in RAW_FILES.values() if not (raw / fn).is_file()]
        if missing:
            preview = "\n".join(missing[:6])
            more = "" if len(missing) <= 6 else f"\n…and {len(missing) - 6} more"
            messagebox.showerror(
                "Missing input files",
                f"Missing {len(missing)} expected file(s) in:\n{raw}\n\n"
                f"{preview}{more}\n\nRun a scrape first, or point to a folder that "
                f"contains span-free epl_*.csv files.")
            return

        self.clean_running = True
        self._begin("clean", "CLEANING")
        self._append("\n══ CLEAN  ·  %s ══\n" % raw, "step")
        threading.Thread(target=self._clean_worker,
                         args=(raw, matches, out), daemon=True).start()

    def _on_stop(self) -> None:
        self.stop_event.set()
        self._pill("STOPPING", AMBER)
        self._set_status("Stopping after current step…", AMBER)

    # ========================================================================
    # SCRAPE WORKER
    # ========================================================================
    def _scrape_worker(self, start: int, end: int, do_fbref: bool,
                       do_matches: bool, headless: bool) -> None:
        q = self.q
        log = self.logger
        done = 0
        failed = 0
        try:
            seasons = core.seasons_between(start, end)
            total = 0
            if do_fbref:
                total += len(seasons) * (1 + len(core.PLAYER_TABLES_BY_DOMAIN))
            if do_matches:
                total += len(seasons)

            def tick(label: str) -> None:
                nonlocal done
                done += 1
                q.put(("scrape_progress", done, max(total, 1), label))

            log.info("Scrape start · %s → %s  (%d seasons)",
                     seasons[0], seasons[-1], len(seasons))

            # ─────────────────────────── FBref ──────────────────────────
            if do_fbref:
                out_dir = core.DEFAULT_FBREF_DIR
                cache   = out_dir / "_cache"
                out_dir.mkdir(parents=True, exist_ok=True)

                groups = [("main", core.TEAM_TABLES)]
                for sub, tbls in core.PLAYER_TABLES_BY_DOMAIN.items():
                    groups.append((sub, tbls))

                with core.FBrefScraper(headless=headless) as scraper:
                    for g_idx, (domain, tables) in enumerate(groups):
                        if self.stop_event.is_set():
                            q.put(("cancelled", "Stopped before next domain"))
                            return
                        frames = {name: [] for name in tables}

                        for i, season in enumerate(seasons):
                            if self.stop_event.is_set():
                                q.put(("cancelled", "Stopped mid-domain"))
                                return
                            q.put(("scrape_status", f"FBref · {domain} · {season}"))
                            log.info("[FBref/%s] %s", domain, season)
                            try:
                                res = scraper.scrape(
                                    [season], tables,
                                    sub_domain=None if domain == "main" else domain,
                                    cache_dir=cache,
                                )
                            except Exception as exc:
                                log.exception("[FBref/%s] %s failed: %s",
                                              domain, season, exc)
                                res = {}
                                failed += 1
                            for name, df in res.items():
                                frames[name].append(df)
                            tick(f"FBref · {domain} · {season}")
                            if i < len(seasons) - 1:
                                time.sleep(getattr(scraper, "delay", 6.0))

                        # ── persist span-free filenames ──
                        for name, dfs in frames.items():
                            if not dfs:
                                continue
                            df = pd.concat(dfs, ignore_index=True)
                            path = out_dir / f"epl_{name}.csv"
                            df.to_csv(path, index=False)
                            log.info("saved %s  (%d rows × %d cols)",
                                     path.name, len(df), df.shape[1])

                        if g_idx < len(groups) - 1 and not self.stop_event.is_set():
                            time.sleep(3.0)

            # ─────────────────────── match results ─────────────────────
            if do_matches and not self.stop_event.is_set():
                downloader = core.FootballDataDownloader()
                frames: list[pd.DataFrame] = []
                for year in range(start, end):
                    if self.stop_event.is_set():
                        q.put(("cancelled", "Stopped during match downloads"))
                        return
                    label = core.season_label(year)
                    q.put(("scrape_status", f"Matches · {label}"))
                    frames.extend(downloader.download_season(year, core.DEFAULT_RAW_DIR))
                    tick(f"Matches · {label}")

                if frames:
                    matches = pd.concat(frames, ignore_index=True, sort=False)
                    # span-free filename
                    dest = core.DEFAULT_RAW_DIR / MATCHES_RAW_NAME
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    matches.to_csv(dest, index=False)
                    log.info("saved %d matches → %s", len(matches), dest.name)
                else:
                    log.warning("No match CSVs were downloaded.")
                    failed += 1

            if self.stop_event.is_set():
                q.put(("cancelled", "Scrape stopped"))
            else:
                q.put(("scrape_done", failed))
        except Exception:
            q.put(("error", traceback.format_exc()))

    # ========================================================================
    # CLEAN WORKER
    # ========================================================================
    def _clean_worker(self, raw: Path, matches: Path, out: Path) -> None:
        try:
            def push(msg: str) -> None:
                self.q.put(("log", "step" if msg.startswith("[") else "info", msg))

            ctx = Ctx(on_log=push)
            result: dict = {}
            steps = [
                lambda: step1_load(ctx, raw, matches),
                lambda: step2_structure(ctx),
                lambda: step3_team_names(ctx),
                lambda: step4_types(ctx),
                lambda: step5_people(ctx),
                lambda: step6_penalties(ctx),
                lambda: step7_league_tables(ctx),
                lambda: step8_matches(ctx),
                lambda: result.update(colmap=step9_rename(ctx)),
                lambda: result.update(bad=step10_write(ctx, out, result["colmap"])),
            ]
            for num, fn in enumerate(steps, start=1):
                if self.stop_event.is_set():
                    self.q.put(("cancelled", "Cleaning stopped by user"))
                    return
                self.q.put(("step_start", num))
                fn()
                self.q.put(("step_end", num))
                self.q.put(("clean_progress", num, len(steps)))

            self.q.put(("clean_done", str(out), result["bad"]))
        except Exception:
            self.q.put(("error", traceback.format_exc()))

    # ========================================================================
    # MODEL  —  action, worker, result
    # ========================================================================
    def _on_model(self, league=None) -> None:
        if self.busy or not DWH_AVAILABLE:
            return
        in_s = self.model_in_var.get().strip()
        out_s = self.model_out_var.get().strip()
        if not in_s or not out_s:
            messagebox.showerror("Missing path",
                                 "Choose the clean data folder and the model output folder.")
            return
        if not Path(in_s).is_dir():
            messagebox.showerror("Invalid path", f"Clean data folder not found:\n{in_s}")
            return
        tables = [n for n, v in self.fact_vars.items() if v.get()]
        if not tables:
            messagebox.showerror("Nothing selected", "Select at least one fact table.")
            return
        if league is None:
            code, prefix, name, country = (v.get().strip() for v in self.league_vars)
            if not all((code, prefix, name, country)):
                messagebox.showerror("League", "Fill in all four league fields.")
                return
            league = dwh.LeagueInfo(code, name, country, prefix)
        config = dwh.PipelineConfig(in_s, out_s, league=league, strict=self.strict.get())

        for label in self.table_counts.values():
            label.configure(text="—", text_color=MUTED)
        self.model_running = True
        self._begin("model", "MODELING")
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        self._append("\n══ MODEL  ·  %s ══\n" % in_s, "step")
        threading.Thread(target=self._model_worker, args=(config, tables),
                         daemon=True).start()

    def _model_worker(self, config, tables: list[str]) -> None:
        try:
            built = dwh.run_pipeline(config, tables)
            counts = {name: len(df) for name, df in built.items()}
            issues = len(find_violations(built))
            self.q.put(("model_done", str(config.output_dir), counts, issues))
        except dwh.PipelineError as exc:
            self.q.put(("model_failed", str(exc)))
        except Exception:
            self.q.put(("error", traceback.format_exc()))

    def _stop_spinner(self) -> None:
        self.progress.stop()
        self.progress.configure(mode="determinate")

    def _on_model_done(self, out: Path, counts: dict, issues: int) -> None:
        self._finish()
        self._stop_spinner()
        self.progress.set(1.0)
        for name, rows in counts.items():
            self.table_counts[name].configure(text=f"{rows:,}", text_color=GOLD)
        self.last_out = out
        self.open_btn.configure(state="normal", border_color=TEAL)
        if issues:
            self._pill("WARNINGS", AMBER)
            self._set_status(f"Model written with {issues} integrity warning(s)", AMBER)
        else:
            self._pill("DONE", GOLD)
            self._set_status(f"{len(counts)} tables written  ·  {out}", GOLD)
        self._append(f"\n✓ Model written to {out}\n", "ok")
        self.analysis_in_var.set(str(out))
        if not self.analysis_out_var.get().strip():
            self.analysis_out_var.set(
                str(DATAANALYSIS_DIR) if DATAANALYSIS_DIR.is_dir() else str(out.parent / "analysis"))
        self.pages["overview"].on_show()

    def _on_model_failed(self, message: str) -> None:
        """An expected data problem: show its message, not a traceback."""
        self._finish()
        self._stop_spinner()
        self.progress.set(0)
        self._pill("ERROR", ERROR)
        self._set_status("Model not written — see console", ERROR)
        self._append(f"\n✗ {message}\n", "err")
        messagebox.showerror("Pitchside — Modeling", message)


    # ========================================================================
    # ANALYSIS  —  helpers, action, worker, result
    # ========================================================================
    def _load_questions_meta(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        q_s = self.questions_var.get().strip()
        if not ANALYSIS_AVAILABLE or not q_s or not Path(q_s).is_file():
            return counts
        try:
            with open(q_s, encoding="utf-8") as f:
                cfg = yaml.safe_load(f) or {}
            if "alpha" in cfg:
                self.alpha_var.set(str(cfg["alpha"]))
            for q in cfg.get("questions", []):
                sec = q.get("section", "General")
                counts[sec] = counts.get(sec, 0) + 1
        except Exception:
            pass
        return counts

    def _on_analysis(self, mode: str = "full") -> None:
        if self.busy or not ANALYSIS_AVAILABLE:
            return
        in_s = self.analysis_in_var.get().strip()
        out_s = self.analysis_out_var.get().strip()
        q_s = self.questions_var.get().strip()
        if not in_s or not out_s or not q_s:
            messagebox.showerror(
                "Missing path",
                "Choose the modeled data folder, output folder and questions YAML file.")
            return
        in_dir, out_dir, q_path = Path(in_s), Path(out_s), Path(q_s)
        if not in_dir.is_dir():
            messagebox.showerror("Invalid path", f"Modeled data folder not found:\n{in_dir}")
            return
        if not q_path.is_file():
            messagebox.showerror("Invalid path", f"Questions file not found:\n{q_path}")
            return
        try:
            alpha = float(self.alpha_var.get().strip())
            if not (0.0 < alpha < 1.0):
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid alpha", "Alpha must be a number between 0 and 1.")
            return

        selected_sections = {s for s, v in self.section_vars.items() if v.get()}
        if self.section_vars and not selected_sections:
            messagebox.showerror("Nothing selected", "Select at least one question section.")
            return

        if mode == "pdf" and not (out_dir / "results.json").is_file():
            messagebox.showerror(
                "Results not found",
                f"results.json not found in:\n{out_dir}\n\nRun tests first.")
            return

        self.analysis_running = True
        self._begin("analysis", "ANALYSING")
        self._append(f"\n══ ANALYSIS ({mode.upper()})  ·  {in_dir} ══\n", "step")
        threading.Thread(
            target=self._analysis_worker,
            args=(mode, in_dir, out_dir, q_path, alpha, selected_sections),
            daemon=True,
        ).start()

    def _analysis_worker(self, mode: str, in_dir: Path, out_dir: Path,
                         q_path: Path, alpha: float,
                         selected_sections: set[str]) -> None:
        try:
            with open(q_path, encoding="utf-8") as f:
                config = yaml.safe_load(f) or {}
            all_questions = config.get("questions", [])
            questions = [
                q for q in all_questions
                if not selected_sections or q.get("section", "General") in selected_sections
            ]
            if not questions:
                raise ValueError("No questions matched the selected sections.")

            out_dir.mkdir(parents=True, exist_ok=True)
            self.q.put(("analysis_progress", 0.15, "Loading modeled tables…"))
            da_data.DATA = in_dir
            tables = da_data.prepare()
            self.logger.info("Loaded %d analysis tables from %s", len(tables), in_dir)

            if mode in ("full", "tests", "charts"):
                if self.stop_event.is_set():
                    self.q.put(("cancelled", "Analysis stopped by user"))
                    return
                self.q.put(("analysis_progress", 0.45,
                            f"Running {len(questions)} statistical tests…"))
                results = da_main.run(tables, questions)
                for r in results:
                    if "error" in r:
                        self.logger.warning("%s: %s", r["id"], r["error"])
                    else:
                        self.logger.info("%s: %s", r["id"], r.get("test", "ok"))
                res_path = out_dir / "results.json"
                with open(res_path, "w", encoding="utf-8") as f:
                    json.dump(results, f, indent=2, ensure_ascii=False)
                self.logger.info("Saved %s", res_path.name)
            else:
                with open(out_dir / "results.json", encoding="utf-8") as f:
                    results = json.load(f)

            if mode == "charts":
                fig_dir = out_dir / "figures"
                fig_dir.mkdir(parents=True, exist_ok=True)
                lookup = {q["id"]: q for q in all_questions}
                valid_res = [r for r in results if "error" not in r and r["id"] in lookup]
                for idx, r in enumerate(valid_res, start=1):
                    if self.stop_event.is_set():
                        self.q.put(("cancelled", "Chart generation stopped"))
                        return
                    q = lookup[r["id"]]
                    da_charts.make_chart(tables[q["table"]], q, r, folder=fig_dir)
                    self.q.put(("analysis_progress",
                                0.5 + 0.5 * (idx / max(len(valid_res), 1)),
                                f"Chart {idx}/{len(valid_res)} · {q['id']}"))
                self.logger.info("Saved %d charts to %s", len(valid_res), fig_dir)

            if mode in ("full", "pdf"):
                if self.stop_event.is_set():
                    self.q.put(("cancelled", "Analysis stopped before PDF build"))
                    return
                self.q.put(("analysis_progress", 0.8, "Building PDF report…"))
                pdf_path = (out_dir / "report.pdf").resolve()
                orig_doc = da_pdf_report.SimpleDocTemplate
                if not getattr(orig_doc, "_accepts_path", False):
                    def _str_doc(filename, *args, **kwargs):
                        return orig_doc(str(filename), *args, **kwargs)
                    _str_doc._accepts_path = True
                    da_pdf_report.SimpleDocTemplate = _str_doc
                da_pdf_report.build_pdf(
                    tables, all_questions, results, alpha, out=str(pdf_path))
                self.logger.info("Saved %s", pdf_path)

            self.q.put(("analysis_done", str(out_dir), results, alpha, mode))
        except Exception:
            self.q.put(("error", traceback.format_exc()))

    def _on_analysis_done(self, out_dir: Path, results: list[dict],
                          alpha: float, mode: str) -> None:
        self._finish()
        self.progress.set(1.0)
        self.last_out = out_dir
        self.open_btn.configure(state="normal", border_color=TEAL)

        answered = [r for r in results if "error" not in r]
        tested = [r for r in answered if "p_adj" in r]
        sig = [r for r in tested if r["p_adj"] < alpha]
        errs = len(results) - len(answered)

        self.analysis_summary_lbl.configure(
            text=f"{len(answered)}/{len(results)} answered  ·  "
                 f"{len(sig)}/{len(tested)} significant (α={alpha})  ·  "
                 f"{errs} error(s)",
            text_color=GOLD if not errs else AMBER,
        )
        for child in self.analysis_results_frame.winfo_children():
            child.destroy()
        for i, r in enumerate(results):
            tile = ctk.CTkFrame(self.analysis_results_frame, fg_color=FIELD, corner_radius=7)
            tile.grid(row=i, column=0, sticky="ew", pady=2)
            tile.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(tile, text=r["id"], font=font(11, True), text_color=TEAL,
                         width=46, anchor="w", height=22).grid(
                row=0, column=0, sticky="w", padx=(10, 6), pady=2)
            q_text = r.get("question", "")
            if len(q_text) > 58:
                q_text = q_text[:55] + "…"
            ctk.CTkLabel(tile, text=q_text, font=font(11), text_color=TEXT,
                         anchor="w", height=22).grid(
                row=0, column=1, sticky="ew", pady=2)
            if "error" in r:
                badge, col = "error", ERROR
            elif "p_adj" in r:
                p_str = "<0.001" if r["p_adj"] < 0.001 else f"{r['p_adj']:.3f}"
                if r["p_adj"] < alpha:
                    badge, col = f"p={p_str} · {r.get('strength', '')}", GOLD
                else:
                    badge, col = f"p={p_str} · n.s.", MUTED
            else:
                badge, col = r.get("test", "summary").lower(), TEAL
            ctk.CTkLabel(tile, text=badge, font=font(10, True), text_color=col,
                         anchor="e", height=22).grid(
                row=0, column=2, sticky="e", padx=(6, 10), pady=2)

        if errs:
            self._pill("PARTIAL", AMBER)
            self._set_status(f"Analysis finished with {errs} error(s)", AMBER)
        else:
            self._pill("DONE", GOLD)
            self._set_status(f"Analysis ({mode}) complete  ·  {out_dir}", GOLD)
        self._append(f"\n✓ Analysis ({mode}) complete → {out_dir}\n", "ok")
        self.pages["overview"].on_show()

    def _open_analysis_pdf(self) -> None:
        out_s = self.analysis_out_var.get().strip()
        pdf = Path(out_s) / "report.pdf" if out_s else None
        if not pdf or not pdf.is_file():
            messagebox.showinfo("Report not found",
                                "No report.pdf found in the output folder yet.")
            return
        if sys.platform == "darwin":
            subprocess.Popen(["open", str(pdf)])
        elif sys.platform == "win32":
            subprocess.Popen(["explorer", str(pdf)])
        else:
            subprocess.Popen(["xdg-open", str(pdf)])

    # ========================================================================
    # QUEUE POLLING
    # ========================================================================
    def _poll(self) -> None:
        try:
            while True:
                msg = self.q.get_nowait()
                kind = msg[0]
                if kind == "log":
                    self._append(msg[2] + "\n", msg[1])
                elif kind == "scrape_status":
                    self._set_status(msg[1], TEAL)
                elif kind == "scrape_progress":
                    _, done, total, label = msg
                    self.progress.set(done / max(total, 1))
                    self._set_status(f"Scraping · {label}", TEAL)
                elif kind == "clean_progress":
                    self.progress.set(msg[1] / max(msg[2], 1))
                elif kind == "step_start":
                    self.current_step = msg[1]
                    self._set_step(msg[1], "running")
                elif kind == "step_end":
                    self._set_step(msg[1], "done")
                elif kind == "scrape_done":
                    self._on_scrape_done(msg[1])
                elif kind == "clean_done":
                    self._on_clean_done(Path(msg[1]), msg[2])
                elif kind == "model_done":
                    self._on_model_done(Path(msg[1]), msg[2], msg[3])
                elif kind == "model_failed":
                    self._on_model_failed(msg[1])
                elif kind == "analysis_progress":
                    self.progress.set(msg[1])
                    self._set_status(msg[2], TEAL)
                elif kind == "analysis_done":
                    self._on_analysis_done(Path(msg[1]), msg[2], msg[3], msg[4])
                elif kind == "error":
                    self._on_error(msg[1])
                elif kind == "cancelled":
                    self._on_cancelled(msg[1])
        except queue.Empty:
            pass
        self.after(40, self._poll)

    # -------------------------- result handlers -----------------------------
    def _finish(self) -> None:
        self.clean_running = False
        self.scrape_running = False
        self.model_running = False
        self.analysis_running = False
        self._set_busy(False)

    def _on_scrape_done(self, failed: int) -> None:
        self._finish()
        self.progress.set(1.0)
        if failed:
            self._pill("PARTIAL", AMBER)
            self._set_status(f"Scrape finished with {failed} failure(s) — see console", AMBER)
            self._append(f"\n⚠ Scrape finished with {failed} failure(s).\n", "warn")
        else:
            self._pill("SCRAPED", GOLD)
            self._set_status("Scrape complete — ready to clean", GOLD)
            self._append("\n✓ Scrape complete.\n", "ok")

        # auto-fill the cleaning paths so the pipeline flows without manual input
        self.raw_dir_var.set(str(core.DEFAULT_FBREF_DIR))
        self.matches_var.set(str(core.DEFAULT_RAW_DIR / MATCHES_RAW_NAME))
        if not self.out_var.get():
            self.out_var.set(str(core.DEFAULT_FBREF_DIR.parent / "epl_clean"))
        self._append(
            f"   auto-filled clean paths:\n"
            f"     raw     → {self.raw_dir_var.get()}\n"
            f"     matches → {self.matches_var.get()}\n"
            f"     output  → {self.out_var.get()}\n", "dim")
        self.pages["overview"].on_show()

    def _on_clean_done(self, out: Path, bad) -> None:
        self._finish()
        self.last_out = out / "clean"
        self.open_btn.configure(state="normal", border_color=TEAL)
        self._pill("DONE", GOLD)
        self._set_status(f"Complete  ·  outputs → {out}", GOLD)
        self.progress.set(1.0)
        self._append("\n✓ Pipeline complete.\n", "ok")
        if bad is not None and len(bad):
            self._append("⚠ WARNING — unexplained NULLs:\n", "warn")
            for r in bad.itertuples():
                self._append(f"   {r.dataset}.{r.column}  ({r.null_count})\n", "warn")

        # hand the clean files straight to the modelling stage
        self.model_in_var.set(str(out / "clean"))
        self.model_out_var.set(str(out / "modeled"))
        self.pages["overview"].on_show()
        if self.auto_model.get() and DWH_AVAILABLE:
            self.show("modeling")
            # the cleaner always writes Premier League files
            self._on_model(league=dwh.LeagueInfo())

    def _on_error(self, tb: str) -> None:
        stage = ("Cleaning" if self.clean_running else
                 "Modeling" if self.model_running else
                 "Analysis" if self.analysis_running else "Scraping")
        if self.model_running:
            self._stop_spinner()
        if self.clean_running:
            self._set_step(self.current_step, "error")
        self._finish()
        self._pill("ERROR", ERROR)
        self._set_status("Error — see console", ERROR)
        self._append("\n✗ ERROR\n", "err")
        for line in tb.splitlines():
            self._append("   " + line + "\n", "dim")
        short = tb.strip().splitlines()[-1] if tb.strip() else "Unknown error"
        messagebox.showerror(
            "Pitchside — Error",
            f"An error occurred during {stage}:\n\n{short}\n\n"
            f"See the console for the full traceback.")

    def _on_cancelled(self, reason: str) -> None:
        self._finish()
        self._pill("CANCELLED", MUTED)
        self._set_status(reason, AMBER)
        self._append(f"\n✗ {reason}.\n", "warn")


# =============================================================================
# ENTRY POINT
# =============================================================================
def main() -> None:
    PitchsideLab().mainloop()


if __name__ == "__main__":
    main()
