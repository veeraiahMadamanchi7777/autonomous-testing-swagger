from __future__ import annotations
from dataclasses import dataclass
from ..models.endpoint import Endpoint


@dataclass
class SpecWarning:
    level: str      # warning | error
    endpoint: str
    message: str


def validate(endpoints: list[Endpoint], strict: bool = False) -> list[SpecWarning]:
    warnings: list[SpecWarning] = []
    for ep in endpoints:
        label = f"{ep.method} {ep.path}"
        if not ep.tags:
            warnings.append(SpecWarning("warning", label, "Endpoint has no tags"))
        if not ep.summary:
            warnings.append(SpecWarning("warning", label, "Endpoint has no summary"))
        if not ep.responses:
            warnings.append(SpecWarning("warning", label, "Endpoint has no defined responses"))
        if ep.success_response() is None:
            warnings.append(SpecWarning("warning", label, "Endpoint has no 2xx response defined"))
        for p in ep.parameters:
            if p.example is None and p.schema.example is None and p.schema.default is None:
                warnings.append(SpecWarning("warning", label, f"Parameter '{p.name}' has no example or default"))
        if ep.request_body and ep.request_body.schema.example is None:
            warnings.append(SpecWarning("warning", label, "Request body has no example"))
    if strict:
        for w in warnings:
            w.level = "error"
    return warnings
