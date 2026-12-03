from __future__ import annotations

import argparse
import logging
import time
from io import StringIO
from pathlib import Path
from typing import Iterable, Mapping

import pandas as pd
import requests
import undetected_chromedriver as uc
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

log = logging.getLogger("epl")

# ════════════════════════════════════════════════════════════════════════════
#  CONFIGURATION
# ════════════════════════════════════════════════════════════════════════════

# --------------------------------------------------------------------- FBref
FBREF_BASE      = "https://fbref.com/en/comps/9"
FBREF_COMP_SLUG = "Premier-League-Stats"

# Team-level tables (scraped from the main competition page).
# Keys are your local names; values are real HTML attrs with a {season} placeholder.
# NOTE: `sub_domain` belongs to scrape(sub_domain=...) — NOT in this dict.
TEAM_TABLES: dict[str, dict[str, str]] = {
    "rank_overall":         {"id": "results{season}91_overall"},
    "rank_home_away":       {"id": "results{season}91_home_away"},
    "squad_stats":          {"id": "stats_squads_standard_for"},
    "opponent_stats":       {"id": "stats_squads_standard_against"},
    "squad_goalkeeping":    {"id": "stats_squads_keeper_for"},
    "opponent_goalkeeping": {"id": "stats_squads_keeper_against"},
    "squad_shooting":       {"id": "stats_squads_shooting_for"},
    "opponent_shooting":    {"id": "stats_squads_shooting_against"},
    "squad_playingtime":    {"id": "stats_squads_playing_time_for"},
    "opponent_playingtime": {"id": "stats_squads_playing_time_against"},
    "squad_misc":           {"id": "stats_squads_misc_for"},
    "opponent_misc":        {"id": "stats_squads_misc_against"},
}

# Player-level tables, grouped by the FBref URL sub-path that hosts them
# (…/2024-2025/stats/… , …/2024-2025/shooting/… , …/2024-2025/keepers/…).
PLAYER_TABLES_BY_DOMAIN: dict[str, dict[str, dict[str, str]]] = {
    "stats":    {"players_stats":    {"id": "stats_standard"}},
    "shooting": {"players_shooting": {"id": "stats_shooting"}},
    "keepers":  {"keepers_stats":    {"id": "stats_keeper"}},
}

# --------------------------------------------------- football-data.co.uk
FOOTBALL_DATA_BASE = "https://football-data.co.uk/mmz4281/{code}/{league}.csv"
DEFAULT_LEAGUES    = ("E0",)          # Premier League (add "E1", "SP1", … as needed)
DEFAULT_HEADERS    = {"User-Agent": "Mozilla/5.0 (football-data downloader)"}

# ---------------------------------------------------------------- paths
DEFAULT_RAW_DIR      = Path("../data/raw")
DEFAULT_MATCHES_PATH = Path("../data/Matches.csv")
DEFAULT_FBREF_DIR    = Path("../data/fbref")


def seasons_between(start_year: int, end_year: int) -> list[str]:
    """['2021-2022', ..., '2024-2025']  — end_year is exclusive."""
    return [f"{y}-{y + 1}" for y in range(start_year, end_year)]


# ════════════════════════════════════════════════════════════════════════════
#  PURE HELPERS  (no browser, no network — safe to unit-test)
# ════════════════════════════════════════════════════════════════════════════

def resolve_attrs(attrs: Mapping[str, str], season: str) -> dict[str, str]:
    """{'id': 'results{season}91_overall'} + '2024-2025'
       -> {'id': 'results2024-202591_overall'}."""
    if "sub_domain" in attrs:
        raise ValueError(
            "'sub_domain' is a URL path segment, not an HTML attribute. "
            "Pass it to scrape(sub_domain=...), not inside table specs."
        )
    return {k: v.format(season=season) for k, v in attrs.items()}


def attrs_to_css(attrs: Mapping[str, str]) -> str:
    """{'id': 'stats_standard'} -> 'table[id="stats_standard"]'."""
    return "table" + "".join(f'[{k}="{v}"]' for k, v in attrs.items())


def flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Collapse MultiIndex ('Performance', 'Gls') -> 'Performance_Gls'."""
    if not isinstance(df.columns, pd.MultiIndex):
        return df
    flat: list[str] = []
    for top, bottom in df.columns:
        top, bottom = str(top), str(bottom)
        if not top or "Unnamed" in top or top == bottom:
            flat.append(bottom)
        else:
            flat.append(f"{top}_{bottom}")
    df = df.copy()
    df.columns = flat
    return df


def build_url(season: str, sub_domain: str | None = None) -> str:
    """FBref URL for a given season and optional sub-path (stats/shooting/keepers)."""
    if sub_domain:
        return f"{FBREF_BASE}/{season}/{sub_domain}/{season}-{FBREF_COMP_SLUG}"
    return f"{FBREF_BASE}/{season}/{season}-{FBREF_COMP_SLUG}"


# ════════════════════════════════════════════════════════════════════════════
#  FBrefScraper
# ════════════════════════════════════════════════════════════════════════════

class FBrefScraper:
    """Reusable, resumable FBref scraper.

    Parameters
    ----------
    driver : selenium driver, optional
        Pass one to reuse a live browser; otherwise the class creates/owns one.
    headless : bool
        Only used when the class creates its own driver.
    delay : float
        Seconds to sleep between seasons (FBref rate-limits aggressively).
    page_timeout / table_timeout : int
        Selenium wait timeouts.
    settle : float
        Extra seconds after page load before parsing (JS-rendered cells).
    max_retries : int
        Retries per page on Timeout/WebDriverException.
    save_failures : bool
        Dump page HTML to disk when a page fails, for debugging.
    """

    def __init__(
        self,
        driver=None,
        *,
        headless: bool = False,
        delay: float = 7.0,
        page_timeout: int = 60,
        table_timeout: int = 10,
        settle: float = 3.0,
        max_retries: int = 2,
        save_failures: bool = True,
    ) -> None:
        self._owns_driver = driver is None
        self.driver        = driver or self._make_driver(headless)
        self.delay         = delay
        self.page_timeout  = page_timeout
        self.table_timeout = table_timeout
        self.settle        = settle
        self.max_retries   = max_retries
        self.save_failures = save_failures

    # ------------------------------------------------------------ lifecycle
    @staticmethod
    def _make_driver(headless: bool):
        try:
            return uc.Chrome(headless=headless)             # modern uc API
        except TypeError:                                   # older uc versions
            opts = uc.ChromeOptions()
            if headless:
                opts.add_argument("--headless=new")
            return uc.Chrome(options=opts)

    def close(self) -> None:
        if self._owns_driver and self.driver is not None:
            try:
                self.driver.quit()
            except Exception:
                log.debug("driver already closed")
            finally:
                self.driver = None

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

    # ------------------------------------------------------------ one page
    def _scrape_page(
        self,
        url: str,
        tables: Mapping[str, Mapping[str, str]],
        season: str,
        uncomment: bool,
    ) -> tuple[dict[str, pd.DataFrame], list[str]]:
        resolved = {name: resolve_attrs(a, season) for name, a in tables.items()}
        self.driver.get(url)

        # 1) page loaded? (at least one <table>)
        WebDriverWait(self.driver, self.page_timeout).until(
            EC.presence_of_element_located((By.TAG_NAME, "table"))
        )
        # 2) short wait for each wanted table; missing ones aren't fatal
        for attrs in resolved.values():
            try:
                WebDriverWait(self.driver, self.table_timeout).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, attrs_to_css(attrs)))
                )
            except TimeoutException:
                pass

        time.sleep(self.settle)
        html = self.driver.page_source
        if uncomment:                        # tables hidden inside <!-- ... -->
            html = html.replace("<!--", "").replace("-->", "")

        found, missing = {}, []
        for name, attrs in resolved.items():
            try:
                df = pd.read_html(StringIO(html), attrs=attrs)[0]
                found[name] = flatten_columns(df)
            except ValueError:               # "No tables found"
                missing.append(name)
        return found, missing

    def _scrape_with_retry(self, url, tables, season, uncomment):
        attempt = 0
        while True:
            try:
                return self._scrape_page(url, tables, season, uncomment)
            except (TimeoutException, WebDriverException) as e:
                attempt += 1
                if attempt > self.max_retries:
                    raise
                log.warning("retry %d/%d %s -> %s",
                            attempt, self.max_retries, url, e)
                time.sleep(3 * attempt)

    # ------------------------------------------------------------ many seasons
    def scrape(
        self,
        seasons: Iterable[str],
        tables: Mapping[str, Mapping[str, str]],
        *,
        sub_domain: str | None = None,
        output_prefix: str | Path | None = None,
        cache_dir: str | Path | None = None,
        overwrite_cache: bool = False,
        uncomment: bool = False,
    ) -> dict[str, pd.DataFrame]:
        """Scrape ``tables`` from each season's page at ``sub_domain``.

        Returns ``{table_name: DataFrame}``, each with a ``Season`` column.

        - ``output_prefix``   : if set, saves ``{prefix}_{domain}_{table}_{span}.csv``.
        - ``cache_dir``       : if set, caches each season under
                                ``{cache}/{domain}/{season}/{table}.csv`` and skips
                                seasons whose cache is complete.  Enables
                                resumption after rate-limits / crashes.
        - ``overwrite_cache`` : force re-scrape even when cached.
        """
        seasons = list(seasons)
        if not seasons:
            return {}

        collected: dict[str, list[pd.DataFrame]] = {n: [] for n in tables}
        missing_report: dict[str, list[str]] = {}
        failed: list[str] = []
        domain_key = sub_domain or "main"

        for i, season in enumerate(seasons):
            # ---- cache hit? ------------------------------------------------
            if cache_dir:
                season_cache = Path(cache_dir) / domain_key / season
                if not overwrite_cache and all(
                    (season_cache / f"{n}.csv").exists() for n in tables
                ):
                    log.info("cached: %s %s", domain_key, season)
                    for name in tables:
                        collected[name].append(
                            pd.read_csv(season_cache / f"{name}.csv")
                        )
                    continue

            # ---- scrape ----------------------------------------------------
            url = build_url(season, sub_domain)
            log.info("scraping %s", url)
            try:
                found, missing = self._scrape_with_retry(
                    url, tables, season, uncomment
                )
            except Exception as e:
                log.error("page failed %s: %s", season, e)
                if self.save_failures:
                    try:
                        Path(f"debug_{season}_{domain_key}.html").write_text(
                            self.driver.page_source, encoding="utf-8"
                        )
                    except Exception:
                        pass
                failed.append(season)
                continue

            for name, df in found.items():
                df = df.assign(Season=season)
                collected[name].append(df)
                if cache_dir:
                    season_cache.mkdir(parents=True, exist_ok=True)
                    df.to_csv(season_cache / f"{name}.csv", index=False)

            if missing:
                missing_report[season] = missing
                log.info("  %s got %s, missing %s", season, list(found), missing)
            else:
                log.info("  %s done", season)

            if i < len(seasons) - 1:
                time.sleep(self.delay)

        # ---- combine + persist --------------------------------------------
        results = {
            name: pd.concat(dfs, ignore_index=True)
            for name, dfs in collected.items() if dfs
        }

        if output_prefix and results:
            prefix = Path(output_prefix)
            span = f"{seasons[0][:4]}_{seasons[-1][-4:]}"
            prefix.parent.mkdir(parents=True, exist_ok=True)
            for name, df in results.items():
                path = prefix.parent / f"{prefix.name}_{domain_key}_{name}_{span}.csv"
                df.to_csv(path, index=False)
                log.info("saved %s", path)

        # ---- summary -------------------------------------------------------
        log.info("--- summary (%s) ---", domain_key)
        for name in tables:
            log.info("  %s: %d/%d seasons", name, len(collected[name]), len(seasons))
        if missing_report:
            log.info("  missing: %s", missing_report)
        if failed:
            log.warning("  failed pages: %s", failed)

        return results


# ════════════════════════════════════════════════════════════════════════════
#  FootballDataDownloader
# ════════════════════════════════════════════════════════════════════════════

def season_code(start_year: int) -> str:
    """2025 -> '2526'."""
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def season_label(start_year: int) -> str:
    """2025 -> '2025-2026'."""
    return f"{start_year}-{start_year + 1}"


class FootballDataDownloader:
    """Downloads football-data.co.uk match CSVs and merges them into one table."""

    def __init__(
        self,
        leagues=DEFAULT_LEAGUES,
        headers: dict[str, str] | None = None,
        *,
        timeout: int = 30,
        delay: float = 0.5,
    ) -> None:
        self.leagues = list(leagues)
        self.headers = headers or DEFAULT_HEADERS
        self.timeout = timeout
        self.delay   = delay

    # ------------------------------------------------------------ file
    def download_file(self, url: str, dest: Path, overwrite: bool = False) -> str:
        if dest.exists() and not overwrite:
            return "skipped (exists)"
        try:
            r = requests.get(url, headers=self.headers, timeout=self.timeout)
        except requests.RequestException as e:
            return f"failed ({e})"
        if r.status_code != 200:
            return f"failed (HTTP {r.status_code})"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.content)
        return "downloaded"

    # ------------------------------------------------------------ one season
    def download_season(
        self, start_year: int, out_dir: Path, overwrite: bool = False
    ) -> list[pd.DataFrame]:
        code  = season_code(start_year)
        label = season_label(start_year)
        season_dir = out_dir / code

        frames: list[pd.DataFrame] = []
        for league in self.leagues:
            url  = FOOTBALL_DATA_BASE.format(code=code, league=league)
            dest = season_dir / f"{league}.csv"
            status = self.download_file(url, dest, overwrite)
            log.info("[%s] %s: %s", label, league, status)
            time.sleep(self.delay)

            if not dest.exists():
                continue
            try:
                df = pd.read_csv(dest, encoding="latin-1").dropna(how="all")
                df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
            except Exception as e:
                log.warning("[%s] %s: read failed (%s)", label, league, e)
                continue

            df.insert(0, "Season", label)
            df.insert(1, "League", league)
            frames.append(df)
        return frames

    # ------------------------------------------------------------ many seasons
    def build_matches(
        self,
        start_years: Iterable[int],
        raw_dir: Path,
        matches_path: Path,
        overwrite: bool = False,
    ) -> pd.DataFrame:
        frames: list[pd.DataFrame] = []
        for year in start_years:
            frames.extend(self.download_season(year, raw_dir, overwrite))

        if not frames:
            raise RuntimeError("No match data was downloaded or found.")

        # Columns differ across seasons; concat aligns them (NaN for gaps).
        matches = pd.concat(frames, ignore_index=True, sort=False)
        matches_path.parent.mkdir(parents=True, exist_ok=True)
        matches.to_csv(matches_path, index=False)
        log.info("saved %d matches -> %s", len(matches), matches_path)
        return matches


# ════════════════════════════════════════════════════════════════════════════
#  ORCHESTRATION
# ════════════════════════════════════════════════════════════════════════════

def scrape_fbref(
    seasons: list[str],
    out_dir: Path,
    cache_dir: Path | None = None,
    *,
    headless: bool = True,
) -> None:
    """Scrape every FBref table group, reusing one browser for the whole run."""
    out_dir.mkdir(parents=True, exist_ok=True)

    with FBrefScraper(headless=headless) as scraper:
        # (1) team-level page (no URL sub-domain)
        scraper.scrape(
            seasons,
            TEAM_TABLES,
            sub_domain=None,
            output_prefix=out_dir / "epl_team",
            cache_dir=cache_dir,
        )
        # (2) player-level pages — one URL per sub-domain
        for sub_domain, tables in PLAYER_TABLES_BY_DOMAIN.items():
            scraper.scrape(
                seasons,
                tables,
                sub_domain=sub_domain,
                output_prefix=out_dir / f"epl_player_{sub_domain}",
                cache_dir=cache_dir,
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="EPL data pipeline")
    parser.add_argument("--start", type=int, default=2021, help="first season start year")
    parser.add_argument("--end",   type=int, default=2026, help="last season start year (exclusive)")
    parser.add_argument("--headless", action="store_true", help="run Chrome headless")
    parser.add_argument("--no-fbref", action="store_true", help="skip FBref scraping")
    parser.add_argument("--no-matches", action="store_true", help="skip football-data download")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )

    seasons = seasons_between(args.start, args.end)

    if not args.no_fbref:
        scrape_fbref(
            seasons,
            out_dir=DEFAULT_FBREF_DIR,
            cache_dir=DEFAULT_FBREF_DIR / "_cache",   # resume-friendly
            headless=args.headless,
        )

    if not args.no_matches:
        FootballDataDownloader().build_matches(
            start_years=range(args.start, args.end),
            raw_dir=DEFAULT_RAW_DIR,
            matches_path=DEFAULT_MATCHES_PATH,
        )


if __name__ == "__main__":
    main()
