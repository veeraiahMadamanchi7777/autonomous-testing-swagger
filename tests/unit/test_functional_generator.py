"""Unit tests for the functional test generator."""
from __future__ import annotations
import pytest

from swagger_tester.generators.functional import FunctionalGenerator
from swagger_tester.models.endpoint import Endpoint, Response, RequestBody
from swagger_tester.models.scenario import Scenario
from swagger_tester.parser.schema_flattener import build_schema_node


def _simple_endpoint(method: str = "GET", path: str = "/items") -> Endpoint:
    return Endpoint(
        path=path,
        method=method,
        operation_id=f"{method.lower()}_items",
        tags=["items"],
        responses=[Response(status_code="200", description="OK")],
    )


def _post_endpoint() -> Endpoint:
    schema = build_schema_node({
        "type": "object",
        "required": ["name"],
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "integer", "minimum": 0},
        },
    })
    return Endpoint(
        path="/users",
        method="POST",
        operation_id="create_user",
        tags=["users"],
        request_body=RequestBody(required=True, schema=schema),
        responses=[Response(status_code="201", description="Created")],
    )


class TestFunctionalGenerator:
    def setup_method(self):
        self.gen = FunctionalGenerator()

    def test_generates_scenarios_for_get(self):
        ep = _simple_endpoint()
        scenarios = self.gen.generate(ep)
        assert len(scenarios) >= 1

    def test_no_scenarios_when_no_success_response(self):
        ep = Endpoint(
            path="/fail",
            method="GET",
            operation_id="fail",
            responses=[Response(status_code="404", description="Not found")],
        )
        scenarios = self.gen.generate(ep)
        assert scenarios == []

    def test_scenarios_have_correct_type(self):
        ep = _simple_endpoint()
        scenarios = self.gen.generate(ep)
        for s in scenarios:
            assert s.test_type == "functional"

    def test_post_generates_multiple_variations(self):
        ep = _post_endpoint()
        scenarios = self.gen.generate(ep)
        assert len(scenarios) >= 2  # baseline + random

    def test_steps_contain_method(self):
        ep = _simple_endpoint(method="GET")
        scenarios = self.gen.generate(ep)
        for s in scenarios:
            assert any("When method GET" in step for step in s.steps)

    def test_steps_contain_status_assert(self):
        ep = _simple_endpoint()
        scenarios = self.gen.generate(ep)
        for s in scenarios:
            assert any("Then status" in step for step in s.steps)

    def test_steps_contain_path(self):
        ep = _simple_endpoint(path="/items")
        scenarios = self.gen.generate(ep)
        for s in scenarios:
            assert any("/items" in step for step in s.steps)

    def test_tags_include_functional(self):
        ep = _simple_endpoint()
        scenarios = self.gen.generate(ep)
        for s in scenarios:
            assert "@functional" in s.tags
