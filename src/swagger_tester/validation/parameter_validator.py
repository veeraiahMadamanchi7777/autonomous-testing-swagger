from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from ..models.schema import SchemaNode


@dataclass
class ParameterConstraint:
    name: str
    location: str
    required: bool
    type: str
    format: str | None = None
    minimum: float | None = None
    maximum: float | None = None
    exclusive_minimum: bool = False
    exclusive_maximum: bool = False
    min_length: int | None = None
    max_length: int | None = None
    pattern: str | None = None
    enum: list[Any] | None = None
    min_items: int | None = None
    max_items: int | None = None
    unique_items: bool = False
    nullable: bool = False
    default: Any = None
    example: Any = None
    properties: dict[str, "ParameterConstraint"] = field(default_factory=dict)
    items: "ParameterConstraint | None" = None


def extract_constraints(schema: SchemaNode, name: str = "body", location: str = "body", required: bool = True) -> ParameterConstraint:
    c = ParameterConstraint(
        name=name,
        location=location,
        required=required,
        type=schema.type or "string",
        format=schema.format,
        minimum=schema.minimum,
        maximum=schema.maximum,
        exclusive_minimum=schema.exclusive_minimum,
        exclusive_maximum=schema.exclusive_maximum,
        min_length=schema.min_length,
        max_length=schema.max_length,
        pattern=schema.pattern,
        enum=schema.enum,
        min_items=schema.min_items,
        max_items=schema.max_items,
        unique_items=schema.unique_items,
        nullable=schema.nullable,
        default=schema.default,
        example=schema.example,
    )
    for prop_name, prop_schema in schema.properties.items():
        is_required = prop_name in schema.required
        c.properties[prop_name] = extract_constraints(prop_schema, name=prop_name, location="body", required=is_required)
    if schema.items:
        c.items = extract_constraints(schema.items, name=f"{name}[]", location=location, required=False)
    return c
