from __future__ import annotations
import xml.etree.ElementTree as ET
from pathlib import Path
from .report_aggregator import ReportSummary


def write(summary: ReportSummary, path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)

    suite = ET.Element("testsuite")
    suite.set("name", "Swagger API Tests")
    suite.set("tests", str(summary.total_scenarios))
    suite.set("failures", str(summary.failed))
    suite.set("skipped", str(summary.skipped))
    suite.set("time", str(summary.duration_seconds))
    suite.set("timestamp", summary.generated_at)

    failure_set = {(f.feature, f.scenario) for f in summary.failures}
    failure_map = {(f.feature, f.scenario): f.error for f in summary.failures}

    for f in summary.failures:
        tc = ET.SubElement(suite, "testcase")
        tc.set("name", f.scenario)
        tc.set("classname", f.feature)
        failure_el = ET.SubElement(tc, "failure")
        failure_el.set("message", f.error[:200])
        failure_el.text = f.error

    tree = ET.ElementTree(suite)
    ET.indent(tree, space="  ")
    tree.write(str(p), encoding="utf-8", xml_declaration=True)
