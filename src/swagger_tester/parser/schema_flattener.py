from __future__ import annotations
from typing import Any
from ..models.schema import SchemaNode


def build_schema_node(raw: dict[str, Any]) -> SchemaNode:
    if not isinstance(raw, dict):
        return SchemaNode()

    node = SchemaNode(
        type=raw.get("type", "object"),
        format=raw.get("format"),
        minimum=raw.get("minimum"),
        maximum=raw.get("maximum"),
        exclusive_minimum=bool(raw.get("exclusiveMinimum", False)),
        exclusive_maximum=bool(raw.get("exclusiveMaximum", False)),
        min_length=raw.get("minLength"),
        max_length=raw.get("maxLength"),
        pattern=raw.get("pattern"),
        enum=raw.get("enum"),
        required=raw.get("required", []),
        min_items=raw.get("minItems"),
        max_items=raw.get("maxItems"),
        unique_items=bool(raw.get("uniqueItems", False)),
        nullable=bool(raw.get("nullable", False)),
        default=raw.get("default"),
        example=raw.get("example"),
        description=raw.get("description", ""),
        title=raw.get("title", ""),
    )

    if "properties" in raw:
        node.properties = {k: build_schema_node(v) for k, v in raw["properties"].items()}

    if "items" in raw:
        node.items = build_schema_node(raw["items"])

    if "allOf" in raw:
        node.all_of = [build_schema_node(s) for s in raw["allOf"]]
        merged = flatten_all_of(node.all_of)
        node.type = merged.type
        node.properties = {**merged.properties, **node.properties}
        node.required = list(set(merged.required + node.required))

    if "oneOf" in raw:
        node.one_of = [build_schema_node(s) for s in raw["oneOf"]]

    if "anyOf" in raw:
        node.any_of = [build_schema_node(s) for s in raw["anyOf"]]

    return node


def flatten_all_of(schemas: list[SchemaNode]) -> SchemaNode:
    merged = SchemaNode(type="object")
    for schema in schemas:
        merged.required = list(set(merged.required + schema.required))
        merged.properties = {**merged.properties, **schema.properties}
        if schema.type and schema.type != "object":
            merged.type = schema.type
        if schema.format:
            merged.format = schema.format
    return merged


def expand_variants(schemas: list[SchemaNode]) -> list[SchemaNode]:
    return schemas
