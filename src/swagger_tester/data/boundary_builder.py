from __future__ import annotations
from typing import Any
from ..validation.parameter_validator import ParameterConstraint


def build_boundary_cases(c: ParameterConstraint) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    if c.minimum is not None:
        lo = c.minimum
        boundary = lo if not c.exclusive_minimum else lo + 1
        cases += [
            {"value": boundary,       "expected_status": "2xx", "label": f"at minimum ({boundary})"},
            {"value": lo - 1,         "expected_status": "400", "label": f"below minimum ({lo - 1})"},
            {"value": lo - 100,       "expected_status": "400", "label": f"far below minimum ({lo - 100})"},
            {"value": 0,              "expected_status": "400" if lo > 0 else "2xx", "label": "zero"},
            {"value": -1,             "expected_status": "400" if lo >= 0 else "2xx", "label": "negative one"},
        ]

    if c.maximum is not None:
        hi = c.maximum
        boundary = hi if not c.exclusive_maximum else hi - 1
        cases += [
            {"value": boundary,       "expected_status": "2xx", "label": f"at maximum ({boundary})"},
            {"value": hi + 1,         "expected_status": "400", "label": f"above maximum ({hi + 1})"},
            {"value": hi + 100,       "expected_status": "400", "label": f"far above maximum ({hi + 100})"},
            {"value": 999999999,      "expected_status": "400", "label": "large overflow"},
        ]

    if c.min_length is not None:
        lo = c.min_length
        cases += [
            {"value": "a" * lo,       "expected_status": "2xx", "label": f"at minLength ({lo})"},
            {"value": "a" * max(0, lo - 1), "expected_status": "400" if lo > 0 else "2xx", "label": f"below minLength ({max(0, lo-1)})"},
            {"value": "",             "expected_status": "400" if lo > 0 else "2xx", "label": "empty string"},
        ]

    if c.max_length is not None:
        hi = c.max_length
        cases += [
            {"value": "a" * hi,       "expected_status": "2xx", "label": f"at maxLength ({hi})"},
            {"value": "a" * (hi + 1), "expected_status": "400", "label": f"above maxLength ({hi + 1})"},
            {"value": "a" * (hi + 50),"expected_status": "400", "label": f"far above maxLength ({hi + 50})"},
            {"value": "a" * 10000,    "expected_status": "400", "label": "10k chars"},
        ]

    # Deduplicate by value
    seen: set = set()
    unique: list[dict[str, Any]] = []
    for case in cases:
        key = str(case["value"])
        if key not in seen:
            seen.add(key)
            unique.append(case)

    return unique
