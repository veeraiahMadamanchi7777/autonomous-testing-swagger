from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExamplesTable:
    headers: list[str]
    rows: list[list[Any]]


@dataclass
class Scenario:
    name: str
    test_type: str              # functional | contract | schema | security | auth
    steps: list[str]
    tags: list[str] = field(default_factory=list)
    is_outline: bool = False
    examples: ExamplesTable | None = None
    description: str = ""
    group: str = ""             # endpoint tag for feature file grouping
