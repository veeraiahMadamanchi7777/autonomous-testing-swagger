from __future__ import annotations
import json
from ..models.endpoint import Endpoint
from ..models.scenario import Scenario
from ..data.example_builder import build_example, substitute_path_params
from .base import BaseGenerator


class AuthGenerator(BaseGenerator):
    def generate(self, endpoint: Endpoint) -> list[Scenario]:
        if not endpoint.has_security():
            return []

        scenarios: list[Scenario] = []
        path = substitute_path_params(endpoint.path, endpoint.parameters)
        body_steps = []
        if endpoint.request_body:
            body = build_example(endpoint.request_body.schema)
            body_steps = [f"And request {json.dumps(body)}"]

        # 1. No auth header → 401
        scenarios.append(Scenario(
            name=f"{endpoint.method} {endpoint.path} - no auth header returns 401",
            test_type="auth",
            steps=[
                f"Given path '{path}'",
                *body_steps,
                f"When method {endpoint.method}",
                "Then status 401",
            ],
            tags=["@auth"],
        ))

        # 2. Malformed token → 401
        scenarios.append(Scenario(
            name=f"{endpoint.method} {endpoint.path} - malformed token returns 401",
            test_type="auth",
            steps=[
                f"Given path '{path}'",
                "And header Authorization = 'Bearer invalid.token.here'",
                *body_steps,
                f"When method {endpoint.method}",
                "Then status 401",
            ],
            tags=["@auth"],
        ))

        # 3. Scope-based 403 (only when scopes are defined)
        for req in endpoint.security:
            if req.scopes:
                scenarios.append(Scenario(
                    name=f"{endpoint.method} {endpoint.path} - insufficient scope returns 403",
                    test_type="auth",
                    steps=[
                        f"Given path '{path}'",
                        "And header Authorization = 'Bearer ' + userToken",
                        *body_steps,
                        f"When method {endpoint.method}",
                        "Then status 403",
                    ],
                    tags=["@auth"],
                ))
                break

        return scenarios
