"""Shared DataFrame helpers: validation, key resolution, sorting, casting."""

from __future__ import annotations

import logging
from typing import Iterable, Mapping, Sequence

import pandas as pd

from .exceptions import IntegrityError, SchemaError

logger = logging.getLogger(__name__)


def require_columns(df: pd.DataFrame, columns: Iterable[str], source: str) -> None:
    """Raise :class:`SchemaError` if ``df`` lacks any of ``columns``."""
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise SchemaError(f"{source}: missing required column(s) {missing}")


def select_columns(df: pd.DataFrame, columns: Sequence[str], table: str) -> pd.DataFrame:
    """Return ``df[columns]`` (as a copy) after checking every column exists."""
    require_columns(df, columns, table)
    return df[list(columns)].copy()  # pyright: ignore[reportReturnType]


def assert_unique(df: pd.DataFrame, keys: Sequence[str], source: str) -> None:
    """Raise :class:`IntegrityError` if ``keys`` do not uniquely identify rows."""
    dup_mask = df.duplicated(list(keys), keep=False)
    if dup_mask.any():
        sample = df.loc[dup_mask, list(keys)].drop_duplicates().head(5).to_dict("records")
        raise IntegrityError(
            f"{source}: {int(df.duplicated(list(keys)).sum())} duplicate row(s) on "
            f"{list(keys)}; e.g. {sample}"
        )


def attach_ids(
    fact: pd.DataFrame,
    dim: pd.DataFrame,
    *,
    on: Mapping[str, str],
    id_col: str,
    out_col: str | None = None,
    label: str,
    allow_null_keys: bool = False,
) -> pd.DataFrame:
    """Resolve a dimension's surrogate key onto a fact table.

    This replaces the original's repeated ``merge`` / ``rename`` / ``drop``
    blocks. It guarantees (a) the dimension lookup is many-to-one so fact rows
    can never be duplicated and (b) no key silently resolves to NaN.

    Parameters
    ----------
    fact:
        Fact table to enrich. Row order is preserved.
    dim:
        Dimension table holding the natural key(s) and ``id_col``.
    on:
        Mapping ``{fact_column: dim_column}`` describing the natural key.
    id_col:
        Surrogate-key column in ``dim``.
    out_col:
        Name of the resulting column in ``fact`` (defaults to ``id_col``).
        Used e.g. for ``home_team_id`` / ``away_team_id``.
    label:
        Human-readable description used in error messages.
    allow_null_keys:
        If ``True``, rows whose natural key is null may keep a null ID
        (e.g. matches without a recorded referee). Non-null keys that fail to
        resolve still raise.

    Raises
    ------
    IntegrityError
        If the dimension has duplicate natural keys or a key fails to resolve.
    """
    out_col = out_col or id_col
    fact_keys, dim_keys = list(on), list(on.values())

    lookup = dim[dim_keys + [id_col]].drop_duplicates()
    assert_unique(lookup, dim_keys, f"dimension lookup for {label}")  # pyright: ignore[reportArgumentType]
    lookup = lookup.rename(columns={**dict(zip(dim_keys, fact_keys)), id_col: out_col})  # pyright: ignore[reportCallIssue]

    out = fact.merge(lookup, on=fact_keys, how="left", validate="m:1")

    unresolved = out[out_col].isna()
    if allow_null_keys:
        unresolved &= out[fact_keys].notna().all(axis=1)
    if unresolved.any():  # pyright: ignore[reportGeneralTypeIssues]
        sample = out.loc[unresolved, fact_keys].drop_duplicates().head(5).to_dict("records")
        raise IntegrityError(
            f"{label}: {int(unresolved.sum())} row(s) could not be mapped to "  # pyright: ignore[reportArgumentType]
            f"'{id_col}'; e.g. {sample}"
        )
    return out


def sort_rows(
    df: pd.DataFrame,
    by: Sequence[str],
    categorical_order: Mapping[str, Sequence[str]] | None = None,
) -> pd.DataFrame:
    """Stable multi-column sort with optional custom ordering for some columns.

    Parameters
    ----------
    df:
        DataFrame to sort.
    by:
        Columns to sort on, in priority order.
    categorical_order:
        Optional ``{column: [value, ...]}`` giving an explicit order, e.g.
        ``{"perspective": ["Team", "Opponent"]}``.
    """
    df = df.reset_index(drop=True)
    keys = df[list(by)].copy()
    for col, order in (categorical_order or {}).items():
        keys[col] = pd.Categorical(keys[col], categories=list(order), ordered=True)
    return df.loc[keys.sort_values(list(by), kind="stable").index].reset_index(drop=True)


def to_nullable_int(df: pd.DataFrame, columns: Iterable[str], table: str) -> pd.DataFrame:
    """Cast count-like columns to pandas' nullable ``Int64``.

    Columns holding non-integral values are left untouched and a warning is
    logged, so a surprising value never aborts the run silently or loudly
    corrupts data.
    """
    df = df.copy()
    for col in columns:
        if col not in df.columns:
            continue
        try:
            df[col] = pd.to_numeric(df[col]).astype("Int64")
        except (TypeError, ValueError):
            logger.warning("%s: column '%s' is not integral; left as-is", table, col)
    return df
