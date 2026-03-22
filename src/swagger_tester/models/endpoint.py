from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from .schema import SchemaNode


@dataclass
class Parameter:
    name: str
    location: str               # path | query | header | cookie | body
    required: bool
    schema: SchemaNode
    description: str = ""
    example: Any = None
    examples: dict[str, Any] | None = None


@dataclass
class RequestBody:
    required: bool
    schema: SchemaNode
    content_type: str = "application/json"
    description: str = ""


@dataclass
class Response:
    status_code: str
    description: str
    schema: SchemaNode | None = None
    content_type: str = "application/json"


@dataclass
class SecurityRequirement:
    scheme_name: str
    scopes: list[str] = field(default_factory=list)


@dataclass
class Endpoint:
    path: str
    method: str                 # GET | POST | PUT | DELETE | PATCH | HEAD | OPTIONS
    operation_id: str
    summary: str = ""
    description: str = ""
    tags: list[str] = field(default_factory=list)
    parameters: list[Parameter] = field(default_factory=list)
    request_body: RequestBody | None = None
    responses: list[Response] = field(default_factory=list)
    security: list[SecurityRequirement] = field(default_factory=list)
    deprecated: bool = False

    def success_response(self) -> Response | None:
        for r in self.responses:
            if r.status_code.startswith("2"):
                return r
        return None

    def has_security(self) -> bool:
        return len(self.security) > 0

    def path_parameters(self) -> list[Parameter]:
        return [p for p in self.parameters if p.location == "path"]

    def query_parameters(self) -> list[Parameter]:
        return [p for p in self.parameters if p.location == "query"]

    def required_parameters(self) -> list[Parameter]:
        return [p for p in self.parameters if p.required]
