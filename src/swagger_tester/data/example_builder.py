from __future__ import annotations
import uuid
from datetime import date, datetime
from typing import Any
from ..models.schema import SchemaNode

_FORMAT_DEFAULTS: dict[str, Any] = {
    "date": str(date.today()),
    "date-time": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    "email": "test@example.com",
    "uuid": str(uuid.uuid4()),
    "uri": "https://example.com",
    "hostname": "api.example.com",
    "ipv4": "192.168.1.1",
    "password": "SecurePass123!",
    "int32": 1,
    "int64": 1,
    "float": 1.0,
    "double": 1.0,
}

_TYPE_DEFAULTS: dict[str, Any] = {
    "string": "example_string",
    "integer": 1,
    "number": 1.0,
    "boolean": True,
    "array": [],
    "object": {},
}


def build_example(schema: SchemaNode) -> Any:
    if schema.example is not None:
        return schema.example
    if schema.default is not None:
        return schema.default

    t = schema.type or "string"

    if t == "object":
        result: dict[str, Any] = {}
        for name, prop in schema.properties.items():
            result[name] = build_example(prop)
        if schema.all_of:
            for sub in schema.all_of:
                for name, prop in sub.properties.items():
                    if name not in result:
                        result[name] = build_example(prop)
        return result

    if t == "array":
        item_example = build_example(schema.items) if schema.items else "item"
        return [item_example]

    if t in ("integer", "number"):
        if schema.enum:
            return schema.enum[0]
        val = schema.minimum if schema.minimum is not None else 1
        if schema.exclusive_minimum and schema.minimum is not None:
            val = schema.minimum + 1
        return int(val) if t == "integer" else float(val)

    if t == "boolean":
        return schema.enum[0] if schema.enum else True

    # string
    if schema.enum:
        return schema.enum[0]
    if schema.format and schema.format in _FORMAT_DEFAULTS:
        return _FORMAT_DEFAULTS[schema.format]
    if schema.pattern:
        return "example_string"
    return _TYPE_DEFAULTS.get(t, "example_string")


def substitute_path_params(path: str, parameters: list, seed: int = 0) -> str:
    import random
    result = path
    for p in parameters:
        if p.location == "path":
            # Use seed to vary path param IDs across scenarios
            if p.schema.type == "integer":
                random.seed(seed + hash(p.name) % 9999)
                value = random.randint(1, 100) if seed > 0 else build_example(p.schema)
            else:
                value = build_example(p.schema)
            result = result.replace(f"{{{p.name}}}", str(value))
    return result
