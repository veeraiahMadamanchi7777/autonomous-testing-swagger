"""Unit tests for the security/fuzz test generator."""
from __future__ import annotations
import pytest

from swagger_tester.generators.security import SecurityGenerator
from swagger_tester.models.endpoint import Endpoint, Response, RequestBody
from swagger_tester.parser.schema_flattener import build_schema_node


def _post_endpoint_with_body() -> Endpoint:
    schema = build_schema_node({
        "type": "object",
        "required": ["username", "password"],
        "properties": {
            "username": {"type": "string"},
            "password": {"type": "string"},
            "age": {"type": "integer"},
        },
    })
    return Endpoint(
        path="/login",
        method="POST",
        operation_id="login",
        tags=["auth"],
        request_body=RequestBody(required=True, schema=schema),
        responses=[Response(status_code="200", description="OK")],
    )


class TestSecurityGenerator:
    def setup_method(self):
        self.gen = SecurityGenerator()

    def test_generates_scenarios_with_body(self):
        ep = _post_endpoint_with_body()
        scenarios = self.gen.generate(ep)
        assert len(scenarios) > 0

    def test_no_scenarios_without_body(self):
        ep = Endpoint(
            path="/health",
            method="GET",
            operation_id="health",
            responses=[Response(status_code="200", description="OK")],
        )
        scenarios = self.gen.generate(ep)
        assert scenarios == []

    def test_all_scenarios_are_security_type(self):
        ep = _post_endpoint_with_body()
        scenarios = self.gen.generate(ep)
        for s in scenarios:
            assert s.test_type == "security"

    def test_sql_injection_scenarios_present(self):
        ep = _post_endpoint_with_body()
        scenarios = self.gen.generate(ep)
        names = [s.name for s in scenarios]
        assert any("SQL injection" in n for n in names)

    def test_xss_scenarios_present(self):
        ep = _post_endpoint_with_body()
        scenarios = self.gen.generate(ep)
        names = [s.name for s in scenarios]
        assert any("XSS" in n for n in names)

    def test_empty_body_scenario_present(self):
        ep = _post_endpoint_with_body()
        scenarios = self.gen.generate(ep)
        names = [s.name for s in scenarios]
        assert any("empty body" in n for n in names)

    def test_scenarios_assert_not_500(self):
        ep = _post_endpoint_with_body()
        scenarios = self.gen.generate(ep)
        for s in scenarios:
            steps_str = " ".join(s.steps)
            assert "500" in steps_str or "4xx" in steps_str or "!= 500" in steps_str or "status 400" in steps_str

    def test_null_injection_on_required_fields(self):
        ep = _post_endpoint_with_body()
        scenarios = self.gen.generate(ep)
        names = [s.name for s in scenarios]
        assert any("null injection" in n or "omitted" in n for n in names)
