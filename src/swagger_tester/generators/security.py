from __future__ import annotations
import json
from ..models.endpoint import Endpoint
from ..models.scenario import Scenario
from ..data.random_builder import build_random_body, random_value
from ..data.fuzz_payloads import (
    SQL_INJECTION, XSS, PATH_TRAVERSAL, COMMAND_INJECTION,
    OVERSIZED, NULL_INPUTS, TYPE_CONFUSION, CRLF, UNICODE, INTEGER_OVERFLOW,
)
from ..validation.parameter_validator import extract_constraints
from .base import BaseGenerator

# Payloads per category applied per string field
_INJECTION_CATEGORIES = [
    ("SQL injection",      SQL_INJECTION),
    ("XSS",               XSS),
    ("path traversal",    PATH_TRAVERSAL),
    ("command injection", COMMAND_INJECTION),
    ("CRLF injection",    CRLF),
    ("unicode",           UNICODE),
]
_MAX_PER_CATEGORY = 3   # payloads per category per field


class SecurityGenerator(BaseGenerator):
    def generate(self, endpoint: Endpoint) -> list[Scenario]:
        scenarios: list[Scenario] = []
        path = self._path(endpoint, seed=0)

        if endpoint.request_body:
            bodies = build_random_body(endpoint.request_body.schema, variations=3)
            valid_body = bodies[0] if bodies else {}
            body_constraint = extract_constraints(endpoint.request_body.schema)

            for field_name, c in body_constraint.properties.items():
                if c.type == "string":
                    for category, payloads in _INJECTION_CATEGORIES:
                        scenarios += self._injection_scenarios(endpoint, path, valid_body, field_name, payloads[:_MAX_PER_CATEGORY], category)

                # Oversized inputs on strings
                if c.type == "string":
                    scenarios += self._injection_scenarios(endpoint, path, valid_body, field_name, OVERSIZED, "oversized input")

                # Integer overflow on numeric fields
                if c.type in ("integer", "number"):
                    scenarios += self._injection_scenarios(endpoint, path, valid_body, field_name,
                                                           [str(v) for v in INTEGER_OVERFLOW[:3]], "integer overflow")

                # Null injection on required fields
                if c.required:
                    scenarios += self._null_scenarios(endpoint, path, valid_body, field_name)

                # Type confusion on all fields
                scenarios += self._type_confusion_scenarios(endpoint, path, valid_body, field_name, c.type)

            # Empty body
            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} - empty body returns 4xx",
                test_type="security",
                steps=[
                    f"Given path '{path}'",
                    "And request {}",
                    f"When method {endpoint.method}",
                    "Then status != 500",
                    "And match response !contains 'stack'",
                ],
                tags=["@security"],
            ))

            # Completely wrong content type
            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} - plain text body returns != 500",
                test_type="security",
                steps=[
                    f"Given path '{path}'",
                    "And header Content-Type = 'text/plain'",
                    "And request 'this is not json'",
                    f"When method {endpoint.method}",
                    "Then status != 500",
                ],
                tags=["@security"],
            ))

        return scenarios

    def _path(self, endpoint: Endpoint, seed: int = 0) -> str:
        from ..data.example_builder import substitute_path_params
        return substitute_path_params(endpoint.path, endpoint.parameters, seed=seed)

    def _injection_scenarios(self, endpoint: Endpoint, path: str, valid_body: dict,
                              field: str, payloads: list, category: str) -> list[Scenario]:
        scenarios: list[Scenario] = []
        for i, payload in enumerate(payloads):
            body = {**valid_body, field: payload} if isinstance(valid_body, dict) else valid_body
            short = str(payload)[:40].replace("\n", "\\n")
            steps = [
                f"Given path '{path}'",
                f"And request {json.dumps(body, default=str)}",
                f"When method {endpoint.method}",
                "Then status != 500",
                "And match response !contains 'stack'",
                "And match response !contains 'exception'",
                "And match response !contains 'traceback'",
            ]
            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} - {field} {category} #{i+1}: {short}",
                test_type="security",
                steps=steps,
                tags=["@security"],
            ))
        return scenarios

    def _null_scenarios(self, endpoint: Endpoint, path: str, valid_body: dict, field: str) -> list[Scenario]:
        scenarios: list[Scenario] = []
        for null_val in NULL_INPUTS[:3]:
            body = {**valid_body, field: null_val} if isinstance(valid_body, dict) else valid_body
            steps = [
                f"Given path '{path}'",
                f"And request {json.dumps(body, default=str)}",
                f"When method {endpoint.method}",
                "Then status != 500",
            ]
            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} - {field} null injection: {repr(null_val)[:20]}",
                test_type="security",
                steps=steps,
                tags=["@security"],
            ))
        # Also omit the field entirely
        body = {k: v for k, v in valid_body.items() if k != field} if isinstance(valid_body, dict) else {}
        steps = [
            f"Given path '{path}'",
            f"And request {json.dumps(body)}",
            f"When method {endpoint.method}",
            "Then status 400",
        ]
        scenarios.append(Scenario(
            name=f"{endpoint.method} {endpoint.path} - required '{field}' omitted → 400",
            test_type="security",
            steps=steps,
            tags=["@security"],
        ))
        return scenarios

    def _type_confusion_scenarios(self, endpoint: Endpoint, path: str, valid_body: dict,
                                   field: str, field_type: str) -> list[Scenario]:
        scenarios: list[Scenario] = []
        wrong_values = TYPE_CONFUSION.get(field_type, [])
        for i, wrong_val in enumerate(wrong_values[:3]):
            try:
                body = {**valid_body, field: wrong_val} if isinstance(valid_body, dict) else valid_body
                steps = [
                    f"Given path '{path}'",
                    f"And request {json.dumps(body, default=str)}",
                    f"When method {endpoint.method}",
                    "Then status != 500",
                ]
                scenarios.append(Scenario(
                    name=f"{endpoint.method} {endpoint.path} - {field} type confusion ({field_type}→{type(wrong_val).__name__}) #{i+1}",
                    test_type="security",
                    steps=steps,
                    tags=["@security"],
                ))
            except (TypeError, ValueError):
                continue
        return scenarios
