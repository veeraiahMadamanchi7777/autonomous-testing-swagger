from __future__ import annotations
import re
from dataclasses import dataclass, field
from ..models.endpoint import Endpoint


@dataclass
class CRUDGroup:
    resource: str                   # e.g. "pet", "store/order"
    create: Endpoint | None = None  # POST /resource
    read: Endpoint | None = None    # GET /resource/{id}
    update: Endpoint | None = None  # PUT or PATCH /resource/{id}
    delete: Endpoint | None = None  # DELETE /resource/{id}
    id_param: str = "id"            # path parameter name, e.g. "petId"
    id_field: str = "id"            # field in POST response that holds the ID

    def available_steps(self) -> list[str]:
        steps = []
        if self.create:
            steps.append("create")
        if self.update:
            steps.append("update")
        if self.read:
            steps.append("read")
        if self.delete:
            steps.append("delete")
        return steps


def _split_path(path: str) -> tuple[str, str | None]:
    """Return (base_path, id_param_name).

    /pet              → ("/pet", None)
    /pet/{petId}      → ("/pet", "petId")
    /store/order/{orderId} → ("/store/order", "orderId")
    """
    m = re.match(r'^(.*)/\{([^/}]+)\}$', path)
    if m:
        return m.group(1), m.group(2)
    return path, None


def _find_id_field(endpoint: Endpoint) -> str:
    """Guess the ID field from the POST response schema."""
    success = endpoint.success_response()
    if not success or not success.schema:
        return "id"
    props = success.schema.properties
    # Exact match first
    if "id" in props:
        return "id"
    # Field ending in Id / _id
    for name in props:
        if name.lower().endswith("id"):
            return name
    # First integer property
    for name, prop in props.items():
        if prop.type == "integer":
            return name
    return "id"


def detect_crud_groups(endpoints: list[Endpoint]) -> list[CRUDGroup]:
    """Detect CRUD groups from all endpoints.

    Groups endpoints that share a common base resource path.
    Returns only groups that have at least a create + one other operation.
    """
    groups: dict[str, CRUDGroup] = {}

    for ep in endpoints:
        base, id_param = _split_path(ep.path)
        resource = base.lstrip("/")

        if resource not in groups:
            groups[resource] = CRUDGroup(resource=resource)

        g = groups[resource]
        method = ep.method.upper()
        has_id = id_param is not None

        if has_id and id_param:
            g.id_param = id_param

        if method == "POST" and not has_id:
            g.create = ep
        elif method == "GET" and has_id:
            g.read = ep
        elif method in ("PUT", "PATCH") and has_id and g.update is None:
            g.update = ep
        elif method == "DELETE" and has_id:
            g.delete = ep

    # Derive the ID field name from the create endpoint's response schema
    for g in groups.values():
        if g.create:
            g.id_field = _find_id_field(g.create)

    # Only return groups that have create + at least one other operation
    return [
        g for g in groups.values()
        if g.create and (g.read or g.update or g.delete)
    ]
