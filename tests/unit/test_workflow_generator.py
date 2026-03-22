"""Unit tests for the workflow (chained call) generator."""
from __future__ import annotations
import pytest

from swagger_tester.analysis.crud_detector import CRUDGroup, detect_crud_groups
from swagger_tester.generators.workflow_generator import WorkflowGenerator, _path_expr
from swagger_tester.models.endpoint import Endpoint, Response, RequestBody
from swagger_tester.parser.schema_flattener import build_schema_node


# ── Helpers ───────────────────────────────────────────────────────────────────

def _ep(method: str, path: str, has_body: bool = False,
        response_props: dict | None = None) -> Endpoint:
    props = response_props or {"id": {"type": "integer", "example": 1}}
    schema = build_schema_node({"type": "object", "properties": props})
    body = RequestBody(
        required=True,
        schema=build_schema_node({
            "type": "object",
            "properties": {"name": {"type": "string", "example": "test"}},
        }),
    ) if has_body else None
    return Endpoint(
        path=path,
        method=method,
        operation_id=f"{method.lower()}_{path.replace('/', '_')}",
        tags=[path.lstrip("/").split("/")[0]],
        request_body=body,
        responses=[Response(status_code="200", description="OK", schema=schema)],
    )


def _full_crud_group() -> CRUDGroup:
    endpoints = [
        _ep("POST",   "/pet", has_body=True),
        _ep("GET",    "/pet/{petId}"),
        _ep("PUT",    "/pet/{petId}", has_body=True),
        _ep("DELETE", "/pet/{petId}"),
    ]
    groups = detect_crud_groups(endpoints)
    assert len(groups) == 1
    return groups[0]


def _create_read_group() -> CRUDGroup:
    endpoints = [
        _ep("POST", "/orders", has_body=True,
            response_props={"orderId": {"type": "integer", "example": 42}}),
        _ep("GET",  "/orders/{orderId}"),
    ]
    groups = detect_crud_groups(endpoints)
    assert len(groups) == 1
    return groups[0]


# ── _path_expr ─────────────────────────────────────────────────────────────────

class TestPathExpr:
    def test_simple_path(self):
        assert _path_expr("/pet/{petId}", "petId") == "'/pet/' + petId"

    def test_nested_path(self):
        assert _path_expr("/store/order/{orderId}", "orderId") == "'/store/order/' + orderId"

    def test_path_with_suffix(self):
        # e.g. /pet/{petId}/status
        result = _path_expr("/pet/{petId}/status", "petId")
        assert "petId" in result
        assert "'/pet/'" in result
        assert "'/status'" in result


# ── WorkflowGenerator ──────────────────────────────────────────────────────────

class TestWorkflowGenerator:
    def setup_method(self):
        self.gen = WorkflowGenerator()

    # --- scenario count ---

    def test_full_crud_produces_three_scenarios(self):
        group = _full_crud_group()
        scenarios = self.gen.generate(group)
        assert len(scenarios) == 3

    def test_create_read_produces_two_scenarios(self):
        group = _create_read_group()
        scenarios = self.gen.generate(group)
        # lifecycle + smoke (no delete so no negative)
        assert len(scenarios) == 2

    def test_no_create_produces_no_scenarios(self):
        group = CRUDGroup(resource="pet")   # no endpoints set
        scenarios = self.gen.generate(group)
        assert scenarios == []

    # --- test types and tags ---

    def test_all_scenarios_are_workflow_type(self):
        group = _full_crud_group()
        for s in self.gen.generate(group):
            assert s.test_type == "workflow"

    def test_lifecycle_has_lifecycle_tag(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        assert "@lifecycle" in lifecycle.tags

    def test_smoke_has_smoke_tag(self):
        group = _full_crud_group()
        smoke = self.gen.generate(group)[1]
        assert "@smoke" in smoke.tags

    def test_negative_has_negative_tag(self):
        group = _full_crud_group()
        negative = self.gen.generate(group)[2]
        assert "@negative" in negative.tags

    # --- lifecycle scenario steps ---

    def test_lifecycle_contains_create_step(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        assert any("When method POST" in s for s in lifecycle.steps)

    def test_lifecycle_captures_id(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        assert any("def petId = response.id" in s for s in lifecycle.steps)

    def test_lifecycle_contains_read_step(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        assert any("When method GET" in s for s in lifecycle.steps)

    def test_lifecycle_contains_update_step(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        assert any("When method PUT" in s for s in lifecycle.steps)

    def test_lifecycle_contains_delete_step(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        assert any("When method DELETE" in s for s in lifecycle.steps)

    def test_lifecycle_ends_with_404_verify(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        assert any("Then status 404" in s for s in lifecycle.steps)

    def test_read_uses_captured_id_in_path(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        # The path for GET should reference petId variable, not a hardcoded number
        assert any("petId" in s and "path" in s for s in lifecycle.steps)

    def test_update_injects_id_into_body(self):
        group = _full_crud_group()
        lifecycle = self.gen.generate(group)[0]
        # Update body should contain #(petId) for Karate variable interpolation
        assert any("#(petId)" in s for s in lifecycle.steps)

    # --- smoke scenario ---

    def test_smoke_has_create_and_read(self):
        group = _full_crud_group()
        smoke = self.gen.generate(group)[1]
        assert any("When method POST" in s for s in smoke.steps)
        assert any("When method GET" in s for s in smoke.steps)

    def test_smoke_has_no_delete(self):
        group = _full_crud_group()
        smoke = self.gen.generate(group)[1]
        assert not any("When method DELETE" in s for s in smoke.steps)

    def test_smoke_verifies_id_match(self):
        group = _full_crud_group()
        smoke = self.gen.generate(group)[1]
        assert any("match response.id == petId" in s for s in smoke.steps)

    # --- negative scenario ---

    def test_negative_has_create_delete_verify(self):
        group = _full_crud_group()
        negative = self.gen.generate(group)[2]
        assert any("When method POST" in s for s in negative.steps)
        assert any("When method DELETE" in s for s in negative.steps)
        assert any("Then status 404" in s for s in negative.steps)

    def test_negative_has_no_update(self):
        group = _full_crud_group()
        negative = self.gen.generate(group)[2]
        assert not any("When method PUT" in s for s in negative.steps)

    # --- custom id param ---

    def test_custom_id_param_used_in_path(self):
        group = _create_read_group()   # orderId
        scenarios = self.gen.generate(group)
        smoke = scenarios[1]
        assert any("orderId" in s for s in smoke.steps)

    def test_custom_id_field_captured(self):
        group = _create_read_group()   # id_field = orderId
        scenarios = self.gen.generate(group)
        lifecycle = scenarios[0]
        assert any("response.orderId" in s for s in lifecycle.steps)

    # --- grouping ---

    def test_scenario_group_matches_resource_tag(self):
        group = _full_crud_group()
        for s in self.gen.generate(group):
            assert s.group == "pet"

    # --- generate_from_endpoints ---

    def test_generate_from_endpoints_detects_all_resources(self):
        endpoints = [
            _ep("POST",   "/pet",               has_body=True),
            _ep("GET",    "/pet/{petId}"),
            _ep("DELETE", "/pet/{petId}"),
            _ep("POST",   "/store/order",        has_body=True),
            _ep("GET",    "/store/order/{orderId}"),
            _ep("DELETE", "/store/order/{orderId}"),
        ]
        scenarios = self.gen.generate_from_endpoints(endpoints)
        resources = {s.group for s in scenarios}
        assert "pet" in resources
        assert "store" in resources

    def test_generate_from_endpoints_returns_empty_when_no_crud(self):
        endpoints = [
            _ep("GET", "/status"),
            _ep("GET", "/health"),
        ]
        scenarios = self.gen.generate_from_endpoints(endpoints)
        assert scenarios == []

    def test_generate_from_petstore_fixture(self):
        """Full integration: run detector + generator against the real petstore fixture."""
        from swagger_tester.parser.swagger_parser import parse
        from pathlib import Path

        fixture = Path(__file__).parent.parent / "fixtures" / "petstore_v3_live.json"
        if not fixture.exists():
            pytest.skip("petstore_v3_live.json fixture not present")

        endpoints = parse(fixture)
        scenarios = self.gen.generate_from_endpoints(endpoints)

        # Should find at least pet, store/order, user
        assert len(scenarios) >= 6

        # All should be workflow type
        for s in scenarios:
            assert s.test_type == "workflow"

        # Each scenario must have at least a POST step (create) and one more step
        for s in scenarios:
            methods = [step for step in s.steps if step.startswith("When method")]
            assert len(methods) >= 2, f"Scenario '{s.name}' has fewer than 2 HTTP calls"
