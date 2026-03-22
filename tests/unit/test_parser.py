"""Unit tests for Swagger parser."""
from __future__ import annotations
import json
import tempfile
from pathlib import Path
import pytest

from swagger_tester.parser.swagger_parser import parse, load_file, detect_version, SpecLoadError, UnsupportedVersionError


class TestLoadFile:
    def test_loads_json(self, tmp_path):
        spec_file = tmp_path / "spec.json"
        spec_file.write_text('{"swagger": "2.0", "info": {"title": "Test", "version": "1"}, "paths": {}}')
        result = load_file(spec_file)
        assert result["swagger"] == "2.0"

    def test_raises_on_missing_file(self, tmp_path):
        with pytest.raises(SpecLoadError, match="not found"):
            load_file(tmp_path / "nonexistent.json")

    def test_raises_on_invalid_json(self, tmp_path):
        spec_file = tmp_path / "spec.json"
        spec_file.write_text("{not valid json}")
        with pytest.raises(SpecLoadError, match="Failed to parse"):
            load_file(spec_file)

    def test_raises_on_non_object_yaml(self, tmp_path):
        spec_file = tmp_path / "spec.yaml"
        spec_file.write_text("- item1\n- item2\n")
        with pytest.raises(SpecLoadError, match="must be a JSON/YAML object"):
            load_file(spec_file)

    def test_raises_on_oversized_file(self, tmp_path):
        spec_file = tmp_path / "huge.json"
        # Write a file over 50MB
        spec_file.write_bytes(b"x" * (51 * 1024 * 1024))
        with pytest.raises(SpecLoadError, match="too large"):
            load_file(spec_file)


class TestDetectVersion:
    def test_detects_swagger_2(self):
        assert detect_version({"swagger": "2.0"}) == "2.0"

    def test_detects_openapi_3(self):
        assert detect_version({"openapi": "3.0.0"}) == "3.x"

    def test_raises_on_unknown_version(self):
        with pytest.raises(UnsupportedVersionError):
            detect_version({"info": "no version"})


class TestParsePetstore:
    def test_parses_endpoints(self, petstore_v2_path):
        endpoints = parse(petstore_v2_path)
        assert len(endpoints) > 0

    def test_endpoints_have_required_fields(self, petstore_v2_path):
        endpoints = parse(petstore_v2_path)
        for ep in endpoints:
            assert ep.path
            assert ep.method in ("GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS")
            assert ep.operation_id

    def test_endpoints_have_responses(self, petstore_v2_path):
        endpoints = parse(petstore_v2_path)
        for ep in endpoints:
            assert len(ep.responses) > 0


class TestRefResolver:
    def test_path_traversal_blocked(self, tmp_path):
        """$refs that escape the spec directory must be rejected."""
        from swagger_tester.parser.ref_resolver import RefResolver, RefResolutionError

        spec = {"components": {}}
        resolver = RefResolver(base_path=tmp_path, base_spec=spec)
        with pytest.raises(RefResolutionError, match="[Pp]ath traversal|outside"):
            resolver._resolve_file("../../etc/passwd")
