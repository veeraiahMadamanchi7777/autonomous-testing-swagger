"""Unit tests for CRUD chain detection."""
from __future__ import annotations
import pytest

from swagger_tester.analysis.crud_detector import (
    detect_crud_groups,
    _split_path,
    _find_id_field,
    CRUDGroup,
)
from swagger_tester.models.endpoint import Endpoint, Response, RequestBody
from swagger_tester.parser.schema_flattener import build_schema_node


# ── Helpers ───────────────────────────────────────────────────────────────────

def _ep(method: str, path: str, response_props: dict | None = None,
        has_body: bool = False) -> Endpoint:
    """Build a minimal Endpoint for testing."""
    schema = build_schema_node({
        "type": "object",
        "properties": response_props or {"id": {"type": "integer"}},
    })
    body = RequestBody(required=True, schema=build_schema_node({
        "type": "object",
        "properties": {"name": {"type": "string"}},
    })) if has_body else None
    return Endpoint(
        path=path,
        method=method,
        operation_id=f"{method.lower()}_{path.replace('/', '_')}",
        tags=[path.split("/")[1]],
        request_body=body,
        responses=[Response(status_code="200", description="OK", schema=schema)],
    )


# ── _split_path ────────────────────────────────────────────────────────────────

class TestSplitPath:
    def test_collection_path(self):
        base, param = _split_path("/pet")
        assert base == "/pet"
        assert param is None

    def test_item_path(self):
        base, param = _split_path("/pet/{petId}")
        assert base == "/pet"
        assert param == "petId"

    def test_nested_resource(self):
        base, param = _split_path("/store/order/{orderId}")
        assert base == "/store/order"
        assert param == "orderId"

    def test_deep_path(self):
        base, param = _split_path("/api/v1/users/{userId}")
        assert base == "/api/v1/users"
        assert param == "userId"

    def test_no_param(self):
        base, param = _split_path("/users/login")
        assert base == "/users/login"
        assert param is None


# ── _find_id_field ─────────────────────────────────────────────────────────────

class TestFindIdField:
    def test_finds_field_named_id(self):
        ep = _ep("POST", "/pet", {"id": {"type": "integer"}, "name": {"type": "string"}})
        assert _find_id_field(ep) == "id"

    def test_finds_field_ending_in_id(self):
        ep = _ep("POST", "/orders", {"orderId": {"type": "integer"}, "total": {"type": "number"}})
        assert _find_id_field(ep) == "orderId"

    def test_prefers_id_over_other_id_fields(self):
        ep = _ep("POST", "/pet", {
            "id": {"type": "integer"},
            "ownerId": {"type": "integer"},
        })
        assert _find_id_field(ep) == "id"

    def test_falls_back_to_first_integer(self):
        ep = _ep("POST", "/things", {
            "name": {"type": "string"},
            "count": {"type": "integer"},
        })
        assert _find_id_field(ep) == "count"

    def test_falls_back_to_default_when_no_schema(self):
        ep = Endpoint(
            path="/things",
            method="POST",
            operation_id="create_thing",
            responses=[Response(status_code="200", description="OK")],
        )
        assert _find_id_field(ep) == "id"


# ── detect_crud_groups ─────────────────────────────────────────────────────────

class TestDetectCrudGroups:

    def test_full_crud_detected(self):
        endpoints = [
            _ep("POST",   "/pet", has_body=True),
            _ep("GET",    "/pet/{petId}"),
            _ep("PUT",    "/pet/{petId}", has_body=True),
            _ep("DELETE", "/pet/{petId}"),
        ]
        groups = detect_crud_groups(endpoints)
        assert len(groups) == 1
        g = groups[0]
        assert g.resource == "pet"
        assert g.create is not None
        assert g.read is not None
        assert g.update is not None
        assert g.delete is not None

    def test_partial_crud_create_and_read(self):
        endpoints = [
            _ep("POST", "/orders", has_body=True),
            _ep("GET",  "/orders/{orderId}"),
        ]
        groups = detect_crud_groups(endpoints)
        assert len(groups) == 1
        g = groups[0]
        assert g.create is not None
        assert g.read is not None
        assert g.update is None
        assert g.delete is None

    def test_partial_crud_create_and_delete(self):
        endpoints = [
            _ep("POST",   "/sessions", has_body=True),
            _ep("DELETE", "/sessions/{sessionId}"),
        ]
        groups = detect_crud_groups(endpoints)
        assert len(groups) == 1

    def test_no_group_without_create(self):
        # Only read + delete — no create → nothing to chain from
        endpoints = [
            _ep("GET",    "/pet/{petId}"),
            _ep("DELETE", "/pet/{petId}"),
        ]
        groups = detect_crud_groups(endpoints)
        assert len(groups) == 0

    def test_no_group_create_only(self):
        # POST alone with nothing to chain into
        endpoints = [_ep("POST", "/events", has_body=True)]
        groups = detect_crud_groups(endpoints)
        assert len(groups) == 0

    def test_multiple_resources_detected(self):
        endpoints = [
            _ep("POST",   "/pet",               has_body=True),
            _ep("GET",    "/pet/{petId}"),
            _ep("DELETE", "/pet/{petId}"),
            _ep("POST",   "/store/order",        has_body=True),
            _ep("GET",    "/store/order/{orderId}"),
            _ep("DELETE", "/store/order/{orderId}"),
        ]
        groups = detect_crud_groups(endpoints)
        resources = {g.resource for g in groups}
        assert "pet" in resources
        assert "store/order" in resources

    def test_id_param_extracted_correctly(self):
        endpoints = [
            _ep("POST",   "/pet", has_body=True),
            _ep("GET",    "/pet/{petId}"),
        ]
        groups = detect_crud_groups(endpoints)
        assert groups[0].id_param == "petId"

    def test_id_field_derived_from_create_response(self):
        endpoints = [
            _ep("POST", "/orders",
                response_props={"orderId": {"type": "integer"}},
                has_body=True),
            _ep("GET", "/orders/{orderId}"),
        ]
        groups = detect_crud_groups(endpoints)
        assert groups[0].id_field == "orderId"

    def test_patch_detected_as_update(self):
        endpoints = [
            _ep("POST",  "/items", has_body=True),
            _ep("GET",   "/items/{itemId}"),
            _ep("PATCH", "/items/{itemId}", has_body=True),
        ]
        groups = detect_crud_groups(endpoints)
        assert groups[0].update is not None
        assert groups[0].update.method == "PATCH"

    def test_collection_get_not_confused_with_item_get(self):
        # GET /pet is a list — should NOT be treated as the read endpoint
        endpoints = [
            _ep("POST", "/pet",       has_body=True),
            _ep("GET",  "/pet"),                       # list — no {id}
            _ep("GET",  "/pet/{petId}"),               # item — has {id}
        ]
        groups = detect_crud_groups(endpoints)
        assert groups[0].read.path == "/pet/{petId}"

    def test_unrelated_endpoints_not_grouped(self):
        endpoints = [
            _ep("POST", "/pet",    has_body=True),
            _ep("GET",  "/pet/{petId}"),
            _ep("GET",  "/user/login"),   # totally unrelated
            _ep("GET",  "/store/inventory"),
        ]
        groups = detect_crud_groups(endpoints)
        assert len(groups) == 1
        assert groups[0].resource == "pet"
