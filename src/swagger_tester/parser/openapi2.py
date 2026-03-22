from __future__ import annotations
import re
from typing import Any

from ..models.endpoint import Endpoint, Parameter, RequestBody, Response, SecurityRequirement
from .schema_flattener import build_schema_node


def parse(spec: dict[str, Any]) -> list[Endpoint]:
    endpoints: list[Endpoint] = []
    global_security = _parse_security(spec.get("security", []))

    for path, path_item in spec.get("paths", {}).items():
        if not isinstance(path_item, dict):
            continue
        shared_params = _parse_params(path_item.get("parameters", []))

        for method in ("get", "post", "put", "delete", "patch", "head", "options"):
            op = path_item.get(method)
            if not isinstance(op, dict):
                continue

            op_params = _parse_params(op.get("parameters", []))
            # merge: operation params override path-level params by name+location
            param_map: dict[tuple[str, str], Parameter] = {}
            for p in shared_params:
                param_map[(p.name, p.location)] = p
            for p in op_params:
                param_map[(p.name, p.location)] = p
            all_params = [p for p in param_map.values() if p.location != "body"]
            body_params = [p for p in param_map.values() if p.location == "body"]

            request_body: RequestBody | None = None
            if body_params:
                bp = body_params[0]
                request_body = RequestBody(
                    required=bp.required,
                    schema=bp.schema,
                    description=bp.description,
                )
            # formData
            form_params = [p for p in op_params if p.location == "formData"]
            if form_params and not request_body:
                from ..models.schema import SchemaNode
                merged = SchemaNode(type="object")
                merged.properties = {p.name: p.schema for p in form_params}
                merged.required = [p.name for p in form_params if p.required]
                request_body = RequestBody(required=True, schema=merged, content_type="application/x-www-form-urlencoded")

            operation_id = op.get("operationId") or _generate_operation_id(method, path)
            tags = op.get("tags", ["default"])
            security = _parse_security(op["security"]) if "security" in op else global_security

            responses = _parse_responses(op.get("responses", {}))

            endpoints.append(Endpoint(
                path=path,
                method=method.upper(),
                operation_id=operation_id,
                summary=op.get("summary", ""),
                description=op.get("description", ""),
                tags=tags,
                parameters=all_params,
                request_body=request_body,
                responses=responses,
                security=security,
                deprecated=bool(op.get("deprecated", False)),
            ))

    return endpoints


def _parse_params(raw_params: list[Any]) -> list[Parameter]:
    params: list[Parameter] = []
    for p in raw_params:
        if not isinstance(p, dict):
            continue
        location = p.get("in", "query")
        if location == "body":
            schema = build_schema_node(p.get("schema", {}))
        else:
            schema = build_schema_node(p)
        params.append(Parameter(
            name=p.get("name", ""),
            location=location,
            required=bool(p.get("required", location == "path")),
            schema=schema,
            description=p.get("description", ""),
            example=p.get("example"),
        ))
    return params


def _parse_responses(raw: dict[str, Any]) -> list[Response]:
    responses: list[Response] = []
    for code, resp in raw.items():
        if not isinstance(resp, dict):
            continue
        schema = build_schema_node(resp["schema"]) if "schema" in resp else None
        responses.append(Response(
            status_code=str(code),
            description=resp.get("description", ""),
            schema=schema,
        ))
    return responses


def _parse_security(raw: list[Any]) -> list[SecurityRequirement]:
    reqs: list[SecurityRequirement] = []
    for item in raw:
        if isinstance(item, dict):
            for name, scopes in item.items():
                reqs.append(SecurityRequirement(scheme_name=name, scopes=scopes or []))
    return reqs


def _generate_operation_id(method: str, path: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", path).strip("_")
    return f"{method}_{slug}"
