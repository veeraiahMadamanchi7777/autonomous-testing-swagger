"""Unit tests for TestDataLoader."""
from __future__ import annotations
import pytest
import yaml
from pathlib import Path

from swagger_tester.data.test_data_loader import TestDataLoader, TestDataError


def write_yaml(tmp_path: Path, content: dict) -> Path:
    p = tmp_path / "test-data.yaml"
    p.write_text(yaml.dump(content))
    return p


class TestProfiles:
    def test_resolves_named_profiles(self, tmp_path):
        p = write_yaml(tmp_path, {
            "profiles": {
                "enterprise": {"name": "Acme", "plan": "enterprise"},
                "free": {"name": "Bob", "plan": "free"},
            },
            "overrides": {
                "POST /users": {"profiles": ["enterprise", "free"]}
            }
        })
        loader = TestDataLoader(p)
        rows = loader.rows_for("POST", "/users")
        assert len(rows) == 2
        assert rows[0]["plan"] == "enterprise"
        assert rows[1]["plan"] == "free"

    def test_raises_on_missing_profile(self, tmp_path):
        p = write_yaml(tmp_path, {
            "profiles": {},
            "overrides": {"POST /users": {"profiles": ["nonexistent"]}}
        })
        loader = TestDataLoader(p)
        with pytest.raises(TestDataError, match="Profile 'nonexistent'"):
            loader.rows_for("POST", "/users")


class TestMatrix:
    def test_cartesian_product(self, tmp_path):
        p = write_yaml(tmp_path, {
            "overrides": {
                "POST /sub": {"matrix": {"plan": ["free", "pro"], "cycle": ["monthly", "annual"]}}
            }
        })
        loader = TestDataLoader(p)
        rows = loader.rows_for("POST", "/sub")
        assert len(rows) == 4  # 2×2
        plans = {r["plan"] for r in rows}
        cycles = {r["cycle"] for r in rows}
        assert plans == {"free", "pro"}
        assert cycles == {"monthly", "annual"}

    def test_single_value_matrix(self, tmp_path):
        p = write_yaml(tmp_path, {
            "overrides": {
                "GET /items": {"matrix": {"status": ["active"]}}
            }
        })
        loader = TestDataLoader(p)
        rows = loader.rows_for("GET", "/items")
        assert len(rows) == 1
        assert rows[0]["status"] == "active"


class TestRows:
    def test_explicit_rows_returned_as_is(self, tmp_path):
        p = write_yaml(tmp_path, {
            "overrides": {
                "POST /orders": {"rows": [
                    {"id": "A", "qty": 1},
                    {"id": "B", "qty": 500},
                ]}
            }
        })
        loader = TestDataLoader(p)
        rows = loader.rows_for("POST", "/orders")
        assert len(rows) == 2
        assert rows[0] == {"id": "A", "qty": 1}
        assert rows[1] == {"id": "B", "qty": 500}


class TestNoOverride:
    def test_returns_empty_when_no_override(self, tmp_path):
        p = write_yaml(tmp_path, {"overrides": {}})
        loader = TestDataLoader(p)
        assert loader.rows_for("POST", "/unknown") == []

    def test_method_is_case_insensitive_normalized(self, tmp_path):
        p = write_yaml(tmp_path, {
            "overrides": {"POST /users": {"rows": [{"name": "X"}]}}
        })
        loader = TestDataLoader(p)
        # rows_for normalizes method to upper
        rows = loader.rows_for("post", "/users")
        assert len(rows) == 1


class TestErrors:
    def test_raises_on_missing_file(self, tmp_path):
        with pytest.raises(TestDataError, match="Failed to load"):
            TestDataLoader(tmp_path / "nonexistent.yaml")

    def test_raises_on_non_dict_yaml(self, tmp_path):
        p = tmp_path / "test-data.yaml"
        p.write_text("- item1\n- item2\n")
        with pytest.raises(TestDataError, match="must be a YAML mapping"):
            TestDataLoader(p)
