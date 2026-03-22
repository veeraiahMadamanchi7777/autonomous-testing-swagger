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
            param_map: dict[tuple[str, str], Parameter] = {}
            for p in shared_params:
                param_map[(p.name, p.location)] = p
            for p in op_params:
                param_map[(p.name, p.location)] = p
            all_params = list(param_map.values())

            request_body = _parse_request_body(op.get("requestBody"))
            operation_id = op.get("operationId") or _generate_operation_id(method, path)
            tags = op.get("tags", ["default"])

            if "security" in op:
                security = _parse_security(op["security"])
            else:
                security = global_security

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
        schema_raw = p.get("schema", {})
        schema = build_schema_node(schema_raw)
        location = p.get("in", "query")
        params.append(Parameter(
            name=p.get("name", ""),
            location=location,
            required=bool(p.get("required", location == "path")),
            schema=schema,
            description=p.get("description", ""),
            example=p.get("example"),
        ))
    return params


def _parse_request_body(raw: dict[str, Any] | None) -> RequestBody | None:
    if not raw or not isinstance(raw, dict):
        return None
    content = raw.get("content", {})
    content_type = "application/json"
    schema_raw: dict[str, Any] = {}

    for ct in ("application/json", "application/x-www-form-urlencoded", "multipart/form-data"):
        if ct in content:
            content_type = ct
            schema_raw = content[ct].get("schema", {})
            break

    return RequestBody(
        required=bool(raw.get("required", False)),
        schema=build_schema_node(schema_raw),
        content_type=content_type,
        description=raw.get("description", ""),
    )


def _parse_responses(raw: dict[str, Any]) -> list[Response]:
    responses: list[Response] = []
    for code, resp in raw.items():
        if not isinstance(resp, dict):
            continue
        schema = None
        content = resp.get("content", {})
        if "application/json" in content:
            schema = build_schema_node(content["application/json"].get("schema", {}))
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
