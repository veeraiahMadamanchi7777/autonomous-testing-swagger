from __future__ import annotations
from ..models.endpoint import Endpoint
from ..models.scenario import Scenario
from .parameter_validator import extract_constraints


class ValidationEngine:
    def extract_all_constraints(self, endpoint: Endpoint) -> dict:
        constraints = {}
        for p in endpoint.parameters:
            constraints[p.name] = extract_constraints(p.schema, name=p.name, location=p.location, required=p.required)
        if endpoint.request_body:
            constraints["__body__"] = extract_constraints(endpoint.request_body.schema)
        return constraints
