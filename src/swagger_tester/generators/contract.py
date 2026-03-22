from __future__ import annotations
import json
from ..models.endpoint import Endpoint
from ..models.schema import SchemaNode
from ..models.scenario import Scenario
from ..data.example_builder import build_example, substitute_path_params
from .base import BaseGenerator


class ContractGenerator(BaseGenerator):
    def generate(self, endpoint: Endpoint) -> list[Scenario]:
        scenarios: list[Scenario] = []
        path = substitute_path_params(endpoint.path, endpoint.parameters)

        for response in endpoint.responses:
            if not response.schema:
                continue
            steps = self._build_request_steps(endpoint, path)
            steps.append(f"When method {endpoint.method}")
            steps.append(f"Then status {response.status_code}")

            if response.schema.type == "array":
                item_matcher = self._primitive_matcher(response.schema.items) if response.schema.items else "#present"
                steps.append(f"And match each response == '#present'")
            elif response.schema.properties:
                matcher_lines = self._object_to_matcher_lines(response.schema)
                steps.append(f"And match response ==")
                steps.append('"""')
                steps.extend(matcher_lines)
                steps.append('"""')

            scenarios.append(Scenario(
                name=f"{endpoint.method} {endpoint.path} {response.status_code} response matches schema",
                test_type="contract",
                steps=steps,
                tags=["@contract"],
            ))
        return scenarios

    def _build_request_steps(self, endpoint: Endpoint, path: str) -> list[str]:
        steps = [f"Given path '{path}'"]
        if endpoint.has_security():
            steps.append("And header Authorization = 'Bearer ' + authToken")
        if endpoint.request_body:
            body = build_example(endpoint.request_body.schema)
            steps.append(f"And request {json.dumps(body)}")
        return steps

    def _schema_to_matcher(self, schema: SchemaNode) -> str:
        if schema.type == "array":
            item_matcher = self._schema_to_matcher(schema.items) if schema.items else "'#present'"
            return f"'#[] {item_matcher}'"
        if schema.type == "object" or schema.properties:
            return self._object_to_matcher(schema)
        return self._primitive_matcher(schema)

    def _object_to_matcher_lines(self, schema: SchemaNode) -> list[str]:
        lines = ["{"]
        props = schema.properties
        required_set = set(schema.required)
        items = list(props.items())
        for i, (name, prop_schema) in enumerate(items):
            optional = "" if name in required_set else "?"
            matcher = self._primitive_matcher(prop_schema)
            comma = "," if i < len(items) - 1 else ""
            lines.append(f"  {name}{optional}: {matcher}{comma}")
        lines.append("}")
        return lines

    def _object_to_matcher(self, schema: SchemaNode) -> str:
        return "\n".join(self._object_to_matcher_lines(schema))

    def _primitive_matcher(self, schema: SchemaNode) -> str:
        nullable_prefix = "##" if schema.nullable else "#"
        t = schema.type or "string"

        if schema.enum:
            conditions = " || ".join(f"_ == {json.dumps(v)}" for v in schema.enum)
            prefix = "##" if schema.nullable else "#"
            return f"'{prefix}? {conditions}'"

        mapping = {
            "string": f"'{nullable_prefix}string'",
            "integer": f"'{nullable_prefix}number'",
            "number": f"'{nullable_prefix}number'",
            "boolean": f"'{nullable_prefix}boolean'",
            "array": f"'{nullable_prefix}array'",
            "object": f"'{nullable_prefix}object'",
        }
        return mapping.get(t, f"'{nullable_prefix}present'")
