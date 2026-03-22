from __future__ import annotations
from typing import Any

SQL_INJECTION: list[str] = [
    "' OR 1=1 --",
    "'; DROP TABLE users; --",
    "\" OR \"\"=\"",
    "' UNION SELECT null, null, null --",
    "admin'--",
    "1; SELECT * FROM users",
    "' OR 'x'='x",
]

XSS: list[str] = [
    "<script>alert(1)</script>",
    "\"><img src=x onerror=alert(1)>",
    "javascript:alert(1)",
    "<svg onload=alert(1)>",
    "';alert(String.fromCharCode(88,83,83))//",
    "<iframe src='javascript:alert(1)'>",
]

PATH_TRAVERSAL: list[str] = [
    "../../etc/passwd",
    "%2e%2e%2f%2e%2e%2fetc%2fpasswd",
    "..\\..\\windows\\system32\\cmd.exe",
    "%252e%252e%252f",
    "....//....//etc/passwd",
]

COMMAND_INJECTION: list[str] = [
    "; ls -la",
    "| cat /etc/passwd",
    "`whoami`",
    "$(id)",
    "& dir",
    "; rm -rf /",
]

OVERSIZED: list[str] = [
    "A" * 1000,
    "A" * 10000,
    "A" * 100000,
]

NULL_INPUTS: list[Any] = [
    None,
    "",
    "null",
    "undefined",
    "\x00",
    "\r\n",
]

CRLF: list[str] = [
    "\r\nHeader: injected",
    "%0d%0aHeader: injected",
    "\r\n\r\n<html>",
]

UNICODE: list[str] = [
    "\u0000",
    "\u202e",                           # RTL override
    "\ud800",                           # Lone surrogate
    "😀" * 100,
    "\ufeff",                           # BOM
]

INTEGER_OVERFLOW: list[Any] = [
    9999999999999999999,
    -9999999999999999999,
    2147483648,
    -2147483649,
    "9999999999999999999",
]

TYPE_CONFUSION: dict[str, list[Any]] = {
    "string": [0, True, [], {}, None],
    "integer": ["not_a_number", None, [], {}, 3.14],
    "number": ["not_a_number", None, [], {}],
    "boolean": ["yes", "no", 0, 1, "true", "false", None],
    "array": ["not_an_array", 0, None, {}],
    "object": ["not_an_object", 0, None, []],
}
