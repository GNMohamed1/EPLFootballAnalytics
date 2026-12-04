"""Command-line interface: ``python -m football_dwh``."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Sequence

from .config import DEFAULT_INPUT_DIR, DEFAULT_OUTPUT_DIR, LeagueInfo, PipelineConfig
from .exceptions import PipelineError
from .facts import FACT_BUILDERS
from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    defaults = LeagueInfo()
    p = argparse.ArgumentParser(
        prog="football_dwh",
        description="Build a star-schema model (dimensions + facts) from cleaned league CSVs.",
    )
    p.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR,
                   help="folder with the cleaned source CSVs (default: %(default)s)")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR,
                   help="folder to write modelled tables to (default: %(default)s)")
    p.add_argument("--league-code", default=defaults.code, help="default: %(default)s")
    p.add_argument("--league-name", default=defaults.name, help="default: %(default)s")
    p.add_argument("--country", default=defaults.country, help="default: %(default)s")
    p.add_argument("--file-prefix", default=defaults.file_prefix,
                   help="input file prefix, e.g. 'epl' for epl_matches.csv (default: %(default)s)")
    p.add_argument("--tables", nargs="+", choices=sorted(FACT_BUILDERS), metavar="FACT",
                   help="build only these fact tables (dimensions are always built)")
    p.add_argument("--no-strict", action="store_true",
                   help="log integrity violations as warnings instead of failing")
    p.add_argument("--log-level", default="INFO",
                   choices=["DEBUG", "INFO", "WARNING", "ERROR"], help="default: %(default)s")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point. Returns a process exit code (0 on success)."""
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    config = PipelineConfig(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        league=LeagueInfo(args.league_code, args.league_name, args.country, args.file_prefix),
        strict=not args.no_strict,
    )
    try:
        run_pipeline(config, args.tables)
    except PipelineError as exc:
        logging.getLogger(__name__).error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
