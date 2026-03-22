from __future__ import annotations
from typing import Any

VALID_EXAMPLES: dict[str, Any] = {
    "date": "2026-01-15",
    "date-time": "2026-01-15T10:30:00Z",
    "email": "test@example.com",
    "uuid": "123e4567-e89b-12d3-a456-426614174000",
    "uri": "https://example.com/path",
    "int32": 42,
    "int64": 9999999,
    "float": 3.14,
    "double": 3.14159265358979,
    "password": "SecurePass123!",
    "byte": "dGVzdA==",
    "binary": b"test",
    "hostname": "api.example.com",
    "ipv4": "192.168.1.1",
    "ipv6": "2001:db8::1",
}

INVALID_EXAMPLES: dict[str, list[Any]] = {
    "date": ["not-a-date", "2026-13-45", "20260115", "", "null"],
    "date-time": ["not-a-datetime", "2026-01-15T25:00:00Z", "2026-01-15", "", "null"],
    "email": ["not-an-email", "missing-at.com", "@nodomain", "user@", ""],
    "uuid": ["not-a-uuid", "12345678-1234-1234-1234", "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", ""],
    "uri": ["not a uri", "://missing-scheme", ""],
    "int32": [2147483648, -2147483649, "not-an-int", 3.14],
    "int64": [9223372036854775808, "not-an-int"],
    "float": ["not-a-float", "NaN", "Infinity"],
    "double": ["not-a-double", "NaN"],
    "hostname": ["not a hostname!", "host with spaces", ""],
    "ipv4": ["999.999.999.999", "not-an-ip", "256.0.0.1"],
    "ipv6": ["not::valid::ipv6::address::too::many::colons"],
}
