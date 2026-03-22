from __future__ import annotations
import json
import random
from ..models.endpoint import Endpoint
from ..models.scenario import Scenario, ExamplesTable
from ..data.example_builder import build_example, substitute_path_params
from ..data.random_builder import build_random_body, random_value
from ..data.boundary_builder import build_boundary_cases
from ..validation.parameter_validator import extract_constraints, ParameterConstraint
from ..validation.format_validator import INVALID_EXAMPLES
from .base import BaseGenerator

# Extra random boundary seeds to increase variation
_RANDOM_SEEDS = [42, 137, 256, 999, 1337]


class SchemaValidationGenerator(BaseGenerator):
    def generate(self, endpoint: Endpoint) -> list[Scenario]:
        scenarios: list[Scenario] = []
        path = substitute_path_params(endpoint.path, endpoint.parameters)

        if endpoint.request_body:
            body_constraint = extract_constraints(endpoint.request_body.schema)
            scenarios += self._process_object_constraints(endpoint, path, body_constraint)

        for p in endpoint.parameters:
            if p.location in ("query", "header"):
                c = extract_constraints(p.schema, name=p.name, location=p.location, required=p.required)
                scenarios += self._boundary_scenarios(endpoint, path, c)
                scenarios += self._format_scenarios(endpoint, path, c)
                scenarios += self._enum_scenarios(endpoint, path, c)

        return scenarios

    def _valid_body(self, endpoint: Endpoint, seed: int = 0) -> dict:
        if not endpoint.request_body:
            return {}
        bodies = build_random_body(endpoint.request_body.schema, variations=max(_RANDOM_SEEDS) + 1)
        return bodies[seed % len(bodies)] if bodies else {}

    def _process_object_constraints(self, endpoint: Endpoint, path: str, body_constraint: ParameterConstraint) -> list[Scenario]:
        scenarios: list[Scenario] = []
        for field_name, c in body_constraint.properties.items():
            scenarios += self._boundary_scenarios(endpoint, path, c)
            scenarios += self._format_scenarios(endpoint, path, c)
            scenarios += self._enum_scenarios(endpoint, path, c)
            scenarios += self._null_type_scenarios(endpoint, path, c)
        scenarios += self._required_field_scenarios(endpoint, path, body_constraint)
        return scenarios

    def _boundary_scenarios(self, endpoint: Endpoint, path: str, c: ParameterConstraint) -> list[Scenario]:
        cases = build_boundary_cases(c)
        if not cases:
            return []
        scenarios: list[Scenario] = []

        for seed in _RANDOM_SEEDS[:2]:                    # 2 random valid bodies per boundary
            valid_body = self._valid_body(endpoint, seed)
            for case in cases:
                body = {**valid_body, c.name: case["value"]} if isinstance(valid_body, dict) else valid_body
                expected = case["expected_status"]
                if expected == "2xx":
                    status_assert = "Then status >= 200\n    And status < 300"
                else:
                    status_assert = f"Then status {expected}"
                steps = [
                    f"Given path '{path}'",
                    f"And request {json.dumps(body)}",
                    f"When method {endpoint.method}",
                    status_assert,
                ]
                scenarios.append(Scenario(
                    name=f"{endpoint.method} {endpoint.path} - {c.name} {case['label']} (seed={seed})",
                    test_type="schema",
                    steps=steps,
                    tags=["@schema"],
                ))
        return scenarios

    def _format_scenarios(self, endpoint: Endpoint, path: str, c: ParameterConstraint) -> list[Scenario]:
        if not c.format or c.format not in INVALID_EXAMPLES:
            return []
        scenarios: list[Scenario] = []
        for seed, invalid_val in zip(_RANDOM_SEEDS, INVALID_EXAMPLES[c.format]):
            valid_body = self._valid_body(endpoint, seed)
            body = {**valid_body, c.name: invalid_val} if isinstance(valid_body, dict) else valid_body
            steps = [
                f"Given path '{path}'",
                f"And request {json.dumps(body, default=str)}",
                f"When method {endpoint.method}",
                "Then status 400",
            ]
            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} - {c.name} invalid {c.format} '{str(invalid_val)[:30]}'",
                test_type="schema",
                steps=steps,
                tags=["@schema"],
            ))
        return scenarios

    def _enum_scenarios(self, endpoint: Endpoint, path: str, c: ParameterConstraint) -> list[Scenario]:
        if not c.enum:
            return []
        scenarios: list[Scenario] = []

        # Test every valid enum value (positive)
        for seed, valid_val in zip(_RANDOM_SEEDS, c.enum):
            valid_body = self._valid_body(endpoint, seed)
            body = {**valid_body, c.name: valid_val} if isinstance(valid_body, dict) else valid_body
            steps = [
                f"Given path '{path}'",
                f"And request {json.dumps(body)}",
                f"When method {endpoint.method}",
                "Then status >= 200\n    And status < 300",
            ]
            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} - {c.name} valid enum '{valid_val}'",
                test_type="schema",
                steps=steps,
                tags=["@schema"],
            ))

        # One invalid enum value (negative)
        valid_body = self._valid_body(endpoint, 0)
        body = {**valid_body, c.name: "__INVALID_ENUM__"} if isinstance(valid_body, dict) else valid_body
        steps = [
            f"Given path '{path}'",
            f"And request {json.dumps(body)}",
            f"When method {endpoint.method}",
            "Then status 400",
        ]
        scenarios.append(Scenario(
            name=f"{endpoint.method} {endpoint.path} - {c.name} invalid enum value",
            test_type="schema",
            steps=steps,
            tags=["@schema"],
        ))
        return scenarios

    def _null_type_scenarios(self, endpoint: Endpoint, path: str, c: ParameterConstraint) -> list[Scenario]:
        scenarios: list[Scenario] = []
        valid_body = self._valid_body(endpoint, 0)
        if not isinstance(valid_body, dict):
            return []

        # Null value
        if not c.nullable:
            body = {**valid_body, c.name: None}
            steps = [
                f"Given path '{path}'",
                f"And request {json.dumps(body)}",
                f"When method {endpoint.method}",
                "Then status 400",
            ]
            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} - {c.name} null value rejected",
                test_type="schema",
                steps=steps,
                tags=["@schema"],
            ))

        # Empty string for non-string or required string
        if c.type == "string" and c.required and c.min_length and c.min_length > 0:
            body = {**valid_body, c.name: ""}
            steps = [
                f"Given path '{path}'",
                f"And request {json.dumps(body)}",
                f"When method {endpoint.method}",
                "Then status 400",
            ]
            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} - {c.name} empty string rejected",
                test_type="schema",
                steps=steps,
                tags=["@schema"],
            ))
        return scenarios

    def _required_field_scenarios(self, endpoint: Endpoint, path: str, body_constraint: ParameterConstraint) -> list[Scenario]:
        scenarios: list[Scenario] = []
        for seed in _RANDOM_SEEDS[:2]:
            valid_body = self._valid_body(endpoint, seed)
            if not isinstance(valid_body, dict):
                continue
            for field_name, c in body_constraint.properties.items():
                if not c.required:
                    continue
                body = {k: v for k, v in valid_body.items() if k != field_name}
                steps = [
                    f"Given path '{path}'",
                    f"And request {json.dumps(body)}",
                    f"When method {endpoint.method}",
                    "Then status 400",
                ]
                scenarios.append(Scenario(
                    name=f"{endpoint.method} {endpoint.path} - required '{field_name}' missing returns 400 (seed={seed})",
                    test_type="schema",
                    steps=steps,
                    tags=["@schema"],
                ))
        return scenarios
