from __future__ import annotations
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table

console = Console()


@dataclass
class FailureDetail:
    feature: str
    scenario: str
    error: str


@dataclass
class TypeSummary:
    total: int = 0
    passed: int = 0
    failed: int = 0


@dataclass
class ReportSummary:
    generated_at: str = ""
    spec_file: str = ""
    environment: str = ""
    total_scenarios: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    duration_seconds: float = 0.0
    test_types: dict[str, TypeSummary] = field(default_factory=dict)
    failures: list[FailureDetail] = field(default_factory=list)


def aggregate(karate_output_dir: str | Path, spec_file: str = "", environment: str = "") -> ReportSummary:
    output_dir = Path(karate_output_dir)
    summary = ReportSummary(
        generated_at=datetime.now(timezone.utc).isoformat(),
        spec_file=spec_file,
        environment=environment,
    )

    json_files = list(output_dir.glob("**/*.json"))
    for jf in json_files:
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
            if isinstance(data, list):
                for feature in data:
                    _process_feature(feature, summary)
        except (json.JSONDecodeError, KeyError):
            continue

    return summary


def _process_feature(feature: dict[str, Any], summary: ReportSummary) -> None:
    for element in feature.get("elements", []):
        if element.get("type") != "scenario":
            continue
        summary.total_scenarios += 1
        failed = any(
            step.get("result", {}).get("status") == "failed"
            for step in element.get("steps", [])
        )
        if failed:
            summary.failed += 1
            summary.failures.append(FailureDetail(
                feature=feature.get("uri", ""),
                scenario=element.get("name", ""),
                error=_extract_error(element),
            ))
        else:
            summary.passed += 1


def _extract_error(element: dict[str, Any]) -> str:
    for step in element.get("steps", []):
        result = step.get("result", {})
        if result.get("status") == "failed":
            return result.get("error_message", "Unknown error")
    return "Unknown error"


def write_json(summary: ReportSummary, path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "generated_at": summary.generated_at,
        "spec_file": summary.spec_file,
        "environment": summary.environment,
        "total_scenarios": summary.total_scenarios,
        "passed": summary.passed,
        "failed": summary.failed,
        "skipped": summary.skipped,
        "duration_seconds": summary.duration_seconds,
        "failures": [
            {"feature": f.feature, "scenario": f.scenario, "error": f.error}
            for f in summary.failures
        ],
    }
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")


def print_summary(summary: ReportSummary) -> None:
    console.print()
    console.rule("[bold]Test Results[/bold]")

    table = Table(show_header=True, header_style="bold")
    table.add_column("Metric", style="dim")
    table.add_column("Value")
    table.add_row("Total Scenarios", str(summary.total_scenarios))
    table.add_row("Passed", f"[green]{summary.passed}[/green]")
    table.add_row("Failed", f"[red]{summary.failed}[/red]" if summary.failed else "0")
    table.add_row("Skipped", str(summary.skipped))
    console.print(table)

    if summary.failures:
        console.print("\n[red]Failures:[/red]")
        for f in summary.failures:
            console.print(f"  [red]✗[/red] {f.scenario}")
            console.print(f"    [dim]{f.error}[/dim]")

    if summary.failed == 0:
        console.print("\n[green]✅ All tests passed[/green]")
    else:
        console.print(f"\n[red]❌ {summary.failed} test(s) failed[/red]")
