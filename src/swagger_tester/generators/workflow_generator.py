from __future__ import annotations
import json
from ..models.scenario import Scenario
from ..models.endpoint import Endpoint
from ..data.example_builder import build_example, substitute_path_params
from ..analysis.crud_detector import CRUDGroup, detect_crud_groups


def _path_expr(path: str, id_param: str) -> str:
    """Convert a path template to a Karate path expression.

    /pet/{petId}           → '/pet/' + petId
    /store/order/{orderId} → '/store/order/' + orderId
    """
    before, _, after = path.partition(f"{{{id_param}}}")
    if after:
        return f"'{before}' + {id_param} + '{after}'"
    return f"'{before}' + {id_param}"


def _substitute_parent_params(path: str, id_param: str, parameters: list) -> str:
    """Replace all path params EXCEPT the CRUD id param with example values.

    For /vaults/{vaultUuid}/items/{itemUuid} with id_param=itemUuid:
      → /vaults/<example_uuid>/items/{itemUuid}   (vaultUuid substituted)
    The {itemUuid} is left for the Karate variable injection.
    """
    result = path
    for p in parameters:
        if p.location == "path" and p.name != id_param:
            value = build_example(p.schema)
            result = result.replace(f"{{{p.name}}}", str(value))
    return result


class WorkflowGenerator:
    """Generates chained multi-step Karate scenarios from a CRUD group.

    Each scenario chains real API calls:
      POST (create) → capture ID → GET (read) → PUT/PATCH (update) → DELETE → verify 404
    """

    def generate_from_endpoints(self, endpoints: list[Endpoint]) -> list[Scenario]:
        groups = detect_crud_groups(endpoints)
        scenarios: list[Scenario] = []
        for group in groups:
            scenarios.extend(self.generate(group))
        return scenarios

    def generate(self, group: CRUDGroup) -> list[Scenario]:
        if not group.create:
            return []

        scenarios: list[Scenario] = []

        # Full lifecycle: whatever steps are available
        scenarios.append(self._lifecycle_scenario(group))

        # Smoke: just create then immediately fetch
        if group.create and group.read:
            scenarios.append(self._create_read_scenario(group))

        # Negative: create then delete then verify gone
        if group.create and group.delete and group.read:
            scenarios.append(self._create_delete_verify_scenario(group))

        return scenarios

    # ------------------------------------------------------------------
    # Step builders
    # ------------------------------------------------------------------

    def _create_steps(self, group: CRUDGroup) -> list[str]:
        ep = group.create
        body = build_example(ep.request_body.schema) if ep.request_body else None
        success = ep.success_response()
        expected = success.status_code if success else "200"
        # Substitute parent path params (e.g. {vaultUuid}) leaving only the CRUD id
        path = substitute_path_params(ep.path, ep.parameters, seed=0)

        steps = [
            "# ── CREATE ──────────────────────────────────────────────",
            f"Given path '{path}'",
        ]
        if ep.has_security():
            steps.append("And header Authorization = 'Bearer ' + authToken")
        if body is not None:
            steps.append(f"And request {json.dumps(body)}")
        steps.append(f"When method {ep.method}")
        steps.append(f"Then status {expected}")
        steps.append(f"And def {group.id_param} = response.{group.id_field}")
        return steps

    def _read_steps(self, group: CRUDGroup, expect_status: str = "") -> list[str]:
        ep = group.read
        resolved = _substitute_parent_params(ep.path, group.id_param, ep.parameters)
        path_expr = _path_expr(resolved, group.id_param)
        success = ep.success_response()
        status = expect_status or (success.status_code if success else "200")

        steps = [
            "# ── READ ────────────────────────────────────────────────",
            f"Given path {path_expr}",
        ]
        if ep.has_security():
            steps.append("And header Authorization = 'Bearer ' + authToken")
        steps.append(f"When method {ep.method}")
        steps.append(f"Then status {status}")
        if not expect_status:
            steps.append(f"And match response.{group.id_field} == {group.id_param}")
        return steps

    def _update_steps(self, group: CRUDGroup) -> list[str]:
        ep = group.update
        resolved = _substitute_parent_params(ep.path, group.id_param, ep.parameters)
        path_expr = _path_expr(resolved, group.id_param)
        success = ep.success_response()
        expected = success.status_code if success else "200"

        body: dict = {}
        if ep.request_body:
            built = build_example(ep.request_body.schema)
            body = built if isinstance(built, dict) else {}
        # Inject the captured ID into the body so the update is self-consistent
        body[group.id_field] = f"#({group.id_param})"

        steps = [
            "# ── UPDATE ──────────────────────────────────────────────",
            f"Given path {path_expr}",
        ]
        if ep.has_security():
            steps.append("And header Authorization = 'Bearer ' + authToken")
        steps.append(f"And request {json.dumps(body)}")
        steps.append(f"When method {ep.method}")
        steps.append(f"Then status {expected}")
        return steps

    def _delete_steps(self, group: CRUDGroup) -> list[str]:
        ep = group.delete
        resolved = _substitute_parent_params(ep.path, group.id_param, ep.parameters)
        path_expr = _path_expr(resolved, group.id_param)

        steps = [
            "# ── DELETE ──────────────────────────────────────────────",
            f"Given path {path_expr}",
        ]
        if ep.has_security():
            steps.append("And header Authorization = 'Bearer ' + authToken")
        steps.append(f"When method {ep.method}")
        steps.append("Then status 200")
        return steps

    def _verify_gone_steps(self, group: CRUDGroup) -> list[str]:
        return [
            "# ── VERIFY DELETED ──────────────────────────────────────",
            *self._read_steps(group, expect_status="404"),
        ]

    # ------------------------------------------------------------------
    # Scenario builders
    # ------------------------------------------------------------------

    def _lifecycle_scenario(self, group: CRUDGroup) -> Scenario:
        steps = self._create_steps(group)
        chain = ["create"]

        if group.update:
            steps += self._update_steps(group)
            chain.append("update")

        if group.read:
            steps += self._read_steps(group)
            chain.append("read")

        if group.delete:
            steps += self._delete_steps(group)
            chain.append("delete")
            if group.read:
                steps += self._verify_gone_steps(group)
                chain.append("verify-deleted")

        return Scenario(
            name=f"/{group.resource} lifecycle: {' → '.join(chain)}",
            test_type="workflow",
            steps=steps,
            tags=["@workflow", "@lifecycle"],
            group=group.resource.split("/")[0],
        )

    def _create_read_scenario(self, group: CRUDGroup) -> Scenario:
        steps = self._create_steps(group) + self._read_steps(group)
        return Scenario(
            name=f"/{group.resource}: create then fetch by ID",
            test_type="workflow",
            steps=steps,
            tags=["@workflow", "@smoke"],
            group=group.resource.split("/")[0],
        )

    def _create_delete_verify_scenario(self, group: CRUDGroup) -> Scenario:
        steps = (
            self._create_steps(group)
            + self._delete_steps(group)
            + self._verify_gone_steps(group)
        )
        return Scenario(
            name=f"/{group.resource}: create then delete then verify 404",
            test_type="workflow",
            steps=steps,
            tags=["@workflow", "@negative"],
            group=group.resource.split("/")[0],
        )
