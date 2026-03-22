from __future__ import annotations
import json
import logging
from ..models.endpoint import Endpoint
from ..models.scenario import Scenario
from ..data.example_builder import build_example, substitute_path_params
from ..data.random_builder import build_random_body, random_value
from ..data.permutation_builder import build_outline_scenario
from .base import BaseGenerator

log = logging.getLogger("swagger_tester.functional")

# Number of random variations per endpoint (when no test data provided)
VARIATIONS = 3


class FunctionalGenerator(BaseGenerator):
    def __init__(self, test_data=None) -> None:
        """
        Parameters
        ----------
        test_data : TestDataLoader | None
            Optional test data loader. When provided and the endpoint has
            matching overrides, a Scenario Outline is generated instead of
            fixed random scenarios.
        """
        self._test_data = test_data

    def generate(self, endpoint: Endpoint) -> list[Scenario]:
        success = endpoint.success_response()
        if not success:
            return []

        # --- Test-data driven path ---
        if self._test_data:
            rows = self._test_data.rows_for(endpoint.method, endpoint.path)
            if rows:
                log.debug("Functional: %s %s — using %d test data rows",
                          endpoint.method, endpoint.path, len(rows))
                return [self._build_outline(endpoint, success.status_code, rows)]

        # --- Default path: spec example + random variations ---
        scenarios: list[Scenario] = []

        scenarios.append(self._build_scenario(
            endpoint, success.status_code,
            label="valid payload",
            body=build_example(endpoint.request_body.schema) if endpoint.request_body else None,
            variation=0,
        ))

        if endpoint.request_body:
            random_bodies = build_random_body(endpoint.request_body.schema, variations=VARIATIONS)
            for i, body in enumerate(random_bodies, start=1):
                scenarios.append(self._build_scenario(
                    endpoint, success.status_code,
                    label=f"random payload #{i}",
                    body=body,
                    variation=i,
                ))

        return scenarios

    def _build_outline(self, endpoint: Endpoint, expected_status: str,
                       rows: list[dict]) -> Scenario:
        path = substitute_path_params(endpoint.path, endpoint.parameters, seed=0)
        base_body = {}
        if endpoint.request_body:
            base_body = build_example(endpoint.request_body.schema) or {}
            if not isinstance(base_body, dict):
                base_body = {}

        before: list[str] = [f"Given path '{path}'"]
        if endpoint.has_security():
            before.append("And header Authorization = 'Bearer ' + authToken")

        if expected_status.startswith("2"):
            after = ["Then status >= 200", "And status < 300"]
        else:
            after = [f"Then status {expected_status}"]

        scenario = build_outline_scenario(
            name=f"{endpoint.method} {endpoint.path} — customer data",
            test_type="functional",
            path=path,
            method=endpoint.method,
            rows=rows,
            base_steps_before_request=before,
            base_steps_after_request=after,
            body_template=base_body,
            tags=["@functional", "@data-driven"],
        )
        return scenario

    def _build_scenario(
        self,
        endpoint: Endpoint,
        expected_status: str,
        label: str,
        body: object | None,
        variation: int,
    ) -> Scenario:
        path = substitute_path_params(
            endpoint.path, endpoint.parameters,
            seed=variation,
        )
        steps: list[str] = [f"Given path '{path}'"]

        for p in endpoint.query_parameters():
            if p.required:
                val = random_value(p.schema, seed=variation + hash(p.name) % 9999)
                steps.append(f"And param {p.name} = {json.dumps(val)}")

        if endpoint.has_security():
            steps.append("And header Authorization = 'Bearer ' + authToken")

        if body is not None:
            steps.append(f"And request {json.dumps(body)}")

        steps.append(f"When method {endpoint.method}")
        steps.append(f"Then status {expected_status}")

        if endpoint.success_response() and endpoint.success_response().schema:
            schema = endpoint.success_response().schema
            if schema and schema.properties:
                for field_name in schema.required:
                    steps.append(f"And match response.{field_name} == '#present'")

        return Scenario(
            name=f"{endpoint.method} {endpoint.path} returns {expected_status} — {label}",
            test_type="functional",
            steps=steps,
            tags=["@functional"],
        )
