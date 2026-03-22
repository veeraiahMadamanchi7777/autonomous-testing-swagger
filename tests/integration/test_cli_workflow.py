"""Integration tests: CLI end-to-end with workflow generation."""
from __future__ import annotations
from pathlib import Path
import pytest
from click.testing import CliRunner

from swagger_tester.cli import main

FIXTURES = Path(__file__).parent.parent / "fixtures"


class TestWorkflowCLI:
    def setup_method(self):
        self.runner = CliRunner()

    def _run(self, spec: str, extra_args: list[str] | None = None):
        args = [spec, "--types", "workflow", "--dry-run", "--base-url", "http://test"]
        args += extra_args or []
        return self.runner.invoke(main, args, catch_exceptions=False)

    def test_petstore_v3_exits_zero(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert result.exit_code == 0, result.output

    def test_petstore_v3_detects_chained_scenarios(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert "chained workflows" in result.output

    def test_petstore_v3_generates_all_three_resources(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert "DRY RUN: pet.feature" in result.output
        assert "DRY RUN: store.feature" in result.output
        assert "DRY RUN: user.feature" in result.output

    def test_lifecycle_scenario_in_output(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert "lifecycle" in result.output

    def test_smoke_scenario_in_output(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert "create then fetch by ID" in result.output

    def test_negative_scenario_in_output(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert "verify 404" in result.output

    def test_id_capture_step_in_output(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert "def petId = response.id" in result.output

    def test_id_used_in_subsequent_path(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert "'/pet/' + petId" in result.output

    def test_workflow_tag_present(self):
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self._run(spec)
        assert "@workflow" in result.output

    def test_fakerestapi_workflow(self):
        """FakeRESTApi fixture should also produce workflow chains."""
        spec = str(FIXTURES / "fakerestapi.json")
        result = self._run(spec)
        assert result.exit_code == 0, result.output
        assert "chained workflows" in result.output

    def test_combined_with_functional_types(self):
        """workflow can be combined with other types."""
        spec = str(FIXTURES / "petstore_v3_live.json")
        result = self.runner.invoke(main, [
            spec,
            "--types", "functional,workflow",
            "--dry-run",
            "--base-url", "http://test",
        ], catch_exceptions=False)
        assert result.exit_code == 0
        assert "@functional" in result.output
        assert "@workflow" in result.output
