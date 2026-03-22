from __future__ import annotations
import sys
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..models.scenario import Scenario

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


class FeatureWriter:
    def __init__(self, output_dir: str | Path, grouping: str = "tag", dry_run: bool = False, base_url: str = "http://localhost:8080") -> None:
        self._output_dir = Path(output_dir)
        self._grouping = grouping
        self._dry_run = dry_run
        self._base_url = base_url
        self._env = Environment(
            loader=FileSystemLoader(str(_TEMPLATE_DIR)),
            autoescape=select_autoescape([]),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def write(self, tag: str, scenarios: list[Scenario], background_headers: dict[str, str] | None = None) -> Path | None:
        if not scenarios:
            return None

        template = self._env.get_template("feature.j2")
        content = template.render(
            feature_name=tag.replace("_", " ").title(),
            scenarios=scenarios,
            background_headers=background_headers or {},
            base_url=self._base_url,
        )

        if self._dry_run:
            safe = content.encode("utf-8", errors="replace").decode("utf-8")
            print(f"\n{'='*60}")
            print(f"DRY RUN: {tag}.feature")
            print('='*60)
            print(safe)
            return None

        self._output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{tag.lower().replace(' ', '_')}.feature"
        file_path = self._output_dir / filename
        file_path.write_text(content, encoding="utf-8", errors="replace")
        return file_path

    def write_all(self, scenarios_by_tag: dict[str, list[Scenario]], background_headers: dict[str, str] | None = None) -> list[Path]:
        written: list[Path] = []
        for tag, scenarios in scenarios_by_tag.items():
            path = self.write(tag, scenarios, background_headers)
            if path:
                written.append(path)
        return written


def group_by_tag(scenarios: list[Scenario], endpoints: list) -> dict[str, list[Scenario]]:
    """Group scenarios by their endpoint tag.

    Prefers the scenario's own ``group`` attribute (set during generation).
    Falls back to path-matching heuristic for backward compatibility.
    """
    # Build fallback: map of path substring → tag
    path_to_tag: dict[str, str] = {}
    for ep in endpoints:
        tag = ep.tags[0] if ep.tags else "default"
        path_to_tag[ep.path] = tag

    grouped: dict[str, list[Scenario]] = {}
    # Pre-create keys in endpoint order so output ordering is stable
    for ep in endpoints:
        tag = ep.tags[0] if ep.tags else "default"
        grouped.setdefault(tag, [])

    for scenario in scenarios:
        if scenario.group:
            tag = scenario.group
        else:
            # Fallback: find the most specific (longest) path that matches
            tag = "default"
            best_len = -1
            for ep_path, ep_tag in path_to_tag.items():
                if ep_path in scenario.name and len(ep_path) > best_len:
                    tag = ep_tag
                    best_len = len(ep_path)
        grouped.setdefault(tag, []).append(scenario)

    return {k: v for k, v in grouped.items() if v}
