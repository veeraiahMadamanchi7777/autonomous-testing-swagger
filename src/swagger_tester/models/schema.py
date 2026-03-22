from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SchemaNode:
    type: str = "string"
    format: str | None = None
    minimum: float | None = None
    maximum: float | None = None
    exclusive_minimum: bool = False
    exclusive_maximum: bool = False
    min_length: int | None = None
    max_length: int | None = None
    pattern: str | None = None
    enum: list[Any] | None = None
    required: list[str] = field(default_factory=list)
    properties: dict[str, SchemaNode] = field(default_factory=dict)
    items: SchemaNode | None = None
    min_items: int | None = None
    max_items: int | None = None
    unique_items: bool = False
    nullable: bool = False
    default: Any = None
    example: Any = None
    all_of: list[SchemaNode] = field(default_factory=list)
    one_of: list[SchemaNode] = field(default_factory=list)
    any_of: list[SchemaNode] = field(default_factory=list)
    ref: str | None = None
    additional_properties: bool | SchemaNode | None = None
    description: str = ""
    title: str = ""
