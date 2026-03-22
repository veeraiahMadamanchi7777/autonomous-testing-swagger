"""Loader and resolver for user-supplied test-data.yaml files."""
from __future__ import annotations
import itertools
import logging
from pathlib import Path
from typing import Any

import yaml

log = logging.getLogger("swagger_tester.test_data_loader")


class TestDataError(Exception):
    pass


def _load_yaml(path: Path) -> dict[str, Any]:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as e:
        raise TestDataError(f"Failed to load test data file {path}: {e}")
    if not isinstance(raw, dict):
        raise TestDataError(f"Test data file must be a YAML mapping: {path}")
    return raw


class TestDataLoader:
    """Loads test-data.yaml and resolves rows for a given endpoint."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        raw = _load_yaml(self._path)
        self._profiles: dict[str, dict[str, Any]] = raw.get("profiles", {})
        self._overrides: dict[str, dict[str, Any]] = raw.get("overrides", {})
        log.debug("Loaded test data: %d profiles, %d endpoint overrides",
                  len(self._profiles), len(self._overrides))

    def rows_for(self, method: str, path: str) -> list[dict[str, Any]]:
        """Return the list of data rows for a given endpoint.

        Checks overrides in this priority order:
          1. rows   — explicit list of dicts (returned as-is)
          2. matrix — cartesian product of multi-value fields
          3. profiles — named profile references
        Returns [] if no override is defined for this endpoint.
        """
        key = f"{method.upper()} {path}"
        override = self._overrides.get(key)
        if not override:
            return []

        if "rows" in override:
            rows = override["rows"]
            if not isinstance(rows, list):
                raise TestDataError(f"'rows' under '{key}' must be a list")
            log.debug("%s: using %d explicit rows", key, len(rows))
            return [dict(r) for r in rows]

        if "matrix" in override:
            matrix = override["matrix"]
            if not isinstance(matrix, dict):
                raise TestDataError(f"'matrix' under '{key}' must be a mapping")
            keys = list(matrix.keys())
            values = [matrix[k] if isinstance(matrix[k], list) else [matrix[k]] for k in keys]
            rows = [dict(zip(keys, combo)) for combo in itertools.product(*values)]
            log.debug("%s: matrix generated %d rows from fields %s", key, len(rows), keys)
            return rows

        if "profiles" in override:
            profile_names = override["profiles"]
            if not isinstance(profile_names, list):
                raise TestDataError(f"'profiles' under '{key}' must be a list")
            rows = []
            for name in profile_names:
                if name not in self._profiles:
                    raise TestDataError(f"Profile '{name}' referenced in '{key}' is not defined")
                rows.append(dict(self._profiles[name]))
            log.debug("%s: resolved %d profiles", key, len(rows))
            return rows

        return []

    def field_override(self, method: str, path: str) -> dict[str, Any]:
        """Return single-value field overrides (used when no multi-row mode is active)."""
        key = f"{method.upper()} {path}"
        override = self._overrides.get(key, {})
        # Only return scalar fields — not rows/matrix/profiles directives
        return {k: v for k, v in override.items() if k not in ("rows", "matrix", "profiles")}
