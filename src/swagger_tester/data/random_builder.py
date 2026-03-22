from __future__ import annotations
import random
import string
import uuid
from datetime import date, datetime, timedelta
from typing import Any

from ..models.schema import SchemaNode

# Realistic pools for string generation
_FIRST_NAMES = ["Alice", "Bob", "Carlos", "Diana", "Eve", "Frank", "Grace", "Hiro", "Ivy", "Jack"]
_LAST_NAMES = ["Smith", "Jones", "Patel", "Kim", "Garcia", "Müller", "Rossi", "Chen", "Ali", "Brown"]
_DOMAINS = ["example.com", "test.org", "demo.net", "fake.io", "sample.co"]
_WORDS = ["alpha", "beta", "gamma", "delta", "echo", "foxtrot", "hotel", "india", "juliet", "kilo"]
_STATUSES = ["active", "inactive", "pending", "approved", "rejected"]
_COLORS = ["red", "blue", "green", "yellow", "black", "white", "purple", "orange"]
_CITIES = ["London", "New York", "Tokyo", "Berlin", "Paris", "Sydney", "Lagos", "Mumbai"]


def random_string(min_len: int = 3, max_len: int = 20, pattern: str | None = None) -> str:
    if pattern == "name":
        return f"{random.choice(_FIRST_NAMES)} {random.choice(_LAST_NAMES)}"
    if pattern == "word":
        return random.choice(_WORDS)
    if pattern == "status":
        return random.choice(_STATUSES)
    length = random.randint(min_len, min(max_len, min_len + 15))
    return "".join(random.choices(string.ascii_lowercase, k=length))


def random_email() -> str:
    user = random.choice(_FIRST_NAMES).lower() + str(random.randint(1, 999))
    return f"{user}@{random.choice(_DOMAINS)}"


def random_date() -> str:
    base = date.today()
    delta = timedelta(days=random.randint(-365, 365))
    return (base + delta).isoformat()


def random_datetime() -> str:
    base = datetime.utcnow()
    delta = timedelta(days=random.randint(-365, 365), hours=random.randint(0, 23))
    return (base + delta).strftime("%Y-%m-%dT%H:%M:%SZ")


def random_uuid() -> str:
    return str(uuid.uuid4())


def random_url() -> str:
    path = random.choice(_WORDS)
    return f"https://{random.choice(_DOMAINS)}/{path}"


def random_integer(minimum: float | None = None, maximum: float | None = None) -> int:
    lo = int(minimum) if minimum is not None else 1
    hi = int(maximum) if maximum is not None else lo + 1000
    hi = max(lo + 1, hi)
    return random.randint(lo, hi)


def random_number(minimum: float | None = None, maximum: float | None = None) -> float:
    lo = float(minimum) if minimum is not None else 0.0
    hi = float(maximum) if maximum is not None else lo + 1000.0
    return round(random.uniform(lo, hi), 2)


def random_boolean() -> bool:
    return random.choice([True, False])


def random_value(schema: SchemaNode, seed: int | None = None) -> Any:
    if seed is not None:
        random.seed(seed)

    if schema.enum:
        return random.choice(schema.enum)

    t = schema.type or "string"

    if t == "string":
        fmt = schema.format
        min_l = schema.min_length or 3
        max_l = schema.max_length or 30
        if fmt == "email":
            return random_email()
        if fmt == "date":
            return random_date()
        if fmt == "date-time":
            return random_datetime()
        if fmt == "uuid":
            return random_uuid()
        if fmt in ("uri", "url"):
            return random_url()
        if fmt == "password":
            return f"Pass{random.randint(100,999)}!"
        return random_string(min_l, max_l)

    if t == "integer":
        return random_integer(schema.minimum, schema.maximum)

    if t == "number":
        return random_number(schema.minimum, schema.maximum)

    if t == "boolean":
        return random_boolean()

    if t == "array":
        count = random.randint(1, 3)
        if schema.items:
            return [random_value(schema.items) for _ in range(count)]
        return [random_string() for _ in range(count)]

    if t == "object":
        result: dict[str, Any] = {}
        for name, prop in schema.properties.items():
            result[name] = random_value(prop)
        return result

    return random_string()


def build_random_body(schema: SchemaNode, variations: int = 3) -> list[dict[str, Any]]:
    """Generate N different random request bodies from a schema."""
    results = []
    for i in range(variations):
        if schema.type == "object":
            body: dict[str, Any] = {}
            for name, prop in schema.properties.items():
                body[name] = random_value(prop, seed=i + hash(name) % 9999)
            results.append(body)
        else:
            results.append(random_value(schema, seed=i))
    return results


def build_invalid_variations(schema: SchemaNode) -> list[dict[str, Any]]:
    """Generate invalid variations — one field wrong at a time."""
    if schema.type != "object":
        return []

    valid_body = {name: random_value(prop) for name, prop in schema.properties.items()}
    variations = []

    for field_name, prop in schema.properties.items():
        # Wrong type
        wrong = _wrong_type_value(prop.type or "string")
        if wrong is not None:
            variations.append({**valid_body, field_name: wrong})

        # Boundary violations
        if prop.minimum is not None:
            variations.append({**valid_body, field_name: int(prop.minimum) - 1})
        if prop.maximum is not None:
            variations.append({**valid_body, field_name: int(prop.maximum) + 1})
        if prop.min_length is not None and prop.min_length > 0:
            variations.append({**valid_body, field_name: "a" * (prop.min_length - 1)})
        if prop.max_length is not None:
            variations.append({**valid_body, field_name: "a" * (prop.max_length + 1)})

    return variations


def _wrong_type_value(type_name: str) -> Any:
    mapping = {
        "string":  0,
        "integer": "not_a_number",
        "number":  "not_a_number",
        "boolean": "not_a_bool",
        "array":   "not_an_array",
        "object":  "not_an_object",
    }
    return mapping.get(type_name)
