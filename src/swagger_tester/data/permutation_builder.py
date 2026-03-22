"""Builds Scenario / Scenario Outline from data rows."""
from __future__ import annotations
import json
from typing import Any

from ..models.scenario import Scenario, ExamplesTable


def build_outline_scenario(
    name: str,
    test_type: str,
    path: str,
    method: str,
    rows: list[dict[str, Any]],
    base_steps_before_request: list[str],
    base_steps_after_request: list[str],
    body_template: dict[str, Any],
    tags: list[str],
) -> Scenario:
    """Build a Scenario Outline with an Examples table from a list of row dicts.

    Parameters
    ----------
    name:                    Scenario name (will have row count appended)
    test_type:               'functional' | 'contract' | etc.
    path:                    Resolved path string (path params already substituted)
    method:                  HTTP method
    rows:                    List of dicts — each dict is one Examples row
    base_steps_before_request: Steps to add before 'And request ...'
    base_steps_after_request:  Steps to add after 'When method ...'
    body_template:           Base body dict; row values are merged in
    tags:                    Gherkin tags list
    """
    if not rows:
        raise ValueError("rows must not be empty")

    # Collect all column names (union across all rows, preserving insertion order)
    all_keys: list[str] = []
    seen_keys: set[str] = set()
    for row in rows:
        for k in row:
            if k not in seen_keys:
                all_keys.append(k)
                seen_keys.add(k)

    # Build the body template string with <placeholder> tokens for each column
    merged_body = {**body_template}
    for k in all_keys:
        merged_body[k] = f"<{k}>"

    # Serialize body — placeholders must NOT be quoted as strings in JSON
    # Strategy: serialize with sentinel values, then replace sentinels
    sentinel_body = {**body_template}
    for k in all_keys:
        sentinel_body[k] = f"__PLACEHOLDER_{k}__"
    body_json = json.dumps(sentinel_body)
    for k in all_keys:
        # Replace quoted sentinel with unquoted placeholder token
        body_json = body_json.replace(f'"__PLACEHOLDER_{k}__"', f'<{k}>')

    steps: list[str] = list(base_steps_before_request)
    steps.append(f"And request {body_json}")
    steps.append(f"When method {method}")
    steps.extend(base_steps_after_request)

    # Build Examples table rows
    table_rows: list[list[Any]] = []
    for row in rows:
        table_rows.append([str(row.get(k, "")) for k in all_keys])

    examples = ExamplesTable(headers=all_keys, rows=table_rows)

    return Scenario(
        name=f"{name} ({len(rows)} data rows)",
        test_type=test_type,
        steps=steps,
        tags=tags,
        is_outline=True,
        examples=examples,
    )
