"""Deterministic surrogate keys.

The original script used ``uuid4()`` which yields different keys on every run.
Here each key is a UUIDv5 derived from the entity's *natural key*, so the same
input always produces the same IDs. That makes runs reproducible, diffs
meaningful and incremental loads possible.
"""

from __future__ import annotations

import uuid

import pandas as pd


def namespace_for(league_code: str) -> uuid.UUID:
    """Return the UUID namespace for a league.

    Parameters
    ----------
    league_code:
        League code; case-insensitive.
    """
    return uuid.uuid5(uuid.NAMESPACE_URL, f"urn:football-warehouse:{league_code.strip().upper()}")


def _normalise(part: object) -> str:
    """Render one natural-key component as a stable string.

    Nulls become ``""`` and whole-number floats lose their ``.0`` so that
    ``1995`` and ``1995.0`` hash identically.
    """
    if part is None or (not isinstance(part, (list, tuple)) and pd.isna(part)):
        return ""
    if isinstance(part, float) and part.is_integer():
        return str(int(part))
    return str(part).strip()


def make_id(namespace: uuid.UUID, entity: str, *parts: object) -> str:
    """Build a deterministic UUIDv5 string for an entity.

    Parameters
    ----------
    namespace:
        Namespace from :func:`namespace_for`.
    entity:
        Entity type (``"team"``, ``"player"``, ...); prevents cross-entity
        collisions when two entities share a natural-key value.
    *parts:
        Natural-key components, e.g. ``(player_name, birth_year)``.
    """
    name = "|".join([entity, *(_normalise(p) for p in parts)])
    return str(uuid.uuid5(namespace, name))
