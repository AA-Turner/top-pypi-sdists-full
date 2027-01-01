"""Authenticated AMS administration through the existing SDK transport."""

from typing import Literal
from urllib.parse import quote

from ..config import Environment
from ..errors import EmptyConfigurationExportError
from ..models.ams_admin import AgentModelCatalog
from ..models.ams_tuning import AgentConfig, TuningPlan, TuningSession
from ..models.base import JsonValue
from .ams_admin_resources import (
    ActionsResource,
    AgentFilesResource,
    AuditResource,
    DashboardResource,
    DataSourcesResource,
    DepartmentsResource,
    GuardrailsResource,
    HealthServicesResource,
    LogsResource,
    OperationsResource,
    OrganizationResource,
    PoliciesResource,
    RunsResource,
    SchedulesResource,
    SessionsResource,
    SkillsResource,
    TeamsResource,
    ToolsResource,
    UsageResource,
)
from .ams_admin_resources.sessions import _plan_hash
from .base import TypedClient

__all__ = ["AmsAdminClient"]


def _path_id(value: str, name: str) -> str:
    if not value or not value.strip():
        raise ValueError(f"{name} is required")
    if value in {".", ".."}:
        raise ValueError(f"{name} must not be a dot segment")
    return quote(value, safe="")


def _config_version(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("expected_config_version must be an integer >= 1")


class _Unset:
    """Sentinel for an assignment field that was not passed at all.

    ``None`` is meaningful on the two nullable scalar fields (it clears them),
    so "unchanged" needs a distinct value.
    """

    __slots__ = ()

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "UNSET"


UNSET = _Unset()

# Assignments are plain fields on the one agent route. The scalar pair is
# nullable (clearable); every other family is a list replaced wholesale.
ASSIGNMENT_SCALAR_FIELDS = ("department_id", "team_id")
ASSIGNMENT_LIST_FIELDS = ("skill_ids", "tool_ids", "policy_ids", "guardrail_ids", "data_source_ids")
ASSIGNMENT_FIELDS = ASSIGNMENT_SCALAR_FIELDS + ASSIGNMENT_LIST_FIELDS


def _assignment_id(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} entries must be non-empty id strings")
    if value in {".", ".."}:
        raise ValueError(f"{name} entries must not be dot segments")
    return value


def _assignment_ids(values: object, name: str) -> list[str]:
    if not isinstance(values, list):
        raise ValueError(f"{name} must be a list of ids")
    result: list[str] = []
    for value in values:
        identifier = _assignment_id(value, name)
        if identifier not in result:
            result.append(identifier)
    return result


def prepare_assignment_update(
    *,
    department_id: str | None | _Unset = UNSET,
    team_id: str | None | _Unset = UNSET,
    skill_ids: list[str] | _Unset = UNSET,
    tool_ids: list[str] | _Unset = UNSET,
    policy_ids: list[str] | _Unset = UNSET,
    guardrail_ids: list[str] | _Unset = UNSET,
    data_source_ids: list[str] | _Unset = UNSET,
) -> dict[str, object]:
    """Build and validate the exact assignment body, before any request.

    One source of truth for the bounded body: ``set_agent_assignments`` sends
    exactly this dict, and a caller (the CLI) can call it first so a malformed id
    is refused as a local validation error instead of being mistaken for an
    uncertain write. Raises ``ValueError`` for an empty body or a bad id; never
    sends anything.
    """

    body: dict[str, object] = {}
    for name, value in (("department_id", department_id), ("team_id", team_id)):
        if isinstance(value, _Unset):
            continue
        body[name] = None if value is None else _assignment_id(value, name)
    for name, value in (
        ("skill_ids", skill_ids),
        ("tool_ids", tool_ids),
        ("policy_ids", policy_ids),
        ("guardrail_ids", guardrail_ids),
        ("data_source_ids", data_source_ids),
    ):
        if isinstance(value, _Unset):
            continue
        body[name] = _assignment_ids(value, name)
    if not body:
        raise ValueError("at least one assignment field must be given")
    return body


class AmsAdminClient(TypedClient):
    """Agent inspection and reviewed VibeCoder tuning operations.

    Write requests are sent once. A transport timeout leaves their outcome
    unknown; callers must inspect server state before deciding what to do next.
    """

    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "ams", access_token, timeout, base_url_override)
        self.agent_files = AgentFilesResource(self)
        self.data_sources = DataSourcesResource(self)
        self.departments = DepartmentsResource(self)
        self.teams = TeamsResource(self)
        self.organization = OrganizationResource(self)
        self.guardrails = GuardrailsResource(self)
        self.health_services = HealthServicesResource(self)
        self.policies = PoliciesResource(self)
        self.runs = RunsResource(self)
        self.actions = ActionsResource(self)
        self.logs = LogsResource(self)
        self.sessions = SessionsResource(self)
        self.schedules = SchedulesResource(self)
        self.skills = SkillsResource(self)
        self.tools = ToolsResource(self)
        self.usage = UsageResource(self)
        self.dashboard = DashboardResource(self)
        self.operations = OperationsResource(self)
        self.audit = AuditResource(self)

    def get_agent(self, agent_id: str) -> AgentConfig:
        return self.model(AgentConfig, self.get(f"/agents/{_path_id(agent_id, 'agent_id')}"))

    def list_agents(self) -> list[AgentConfig]:
        value = self.get("/agents")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of agent objects")
        return [self.model(AgentConfig, item) for item in value]

    def list_agent_models(self) -> AgentModelCatalog | None:
        """Read the suggested agent model IDs and the server's default.

        Read-only: ``GET /agents/models`` takes no body, no filter and no page.
        The transport returns ``None`` for any answer with no content, so a
        body-less 2xx is returned as ``None`` instead of raising: the route names
        no record, so callers must refuse the empty answer rather than invent a
        catalog from it. A non-object body still raises.
        """
        value = self.get("/agents/models")
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected an agent model catalog object")
        return AgentModelCatalog.model_validate(value)

    def export_agent_configuration(self, agent_id: str, *, format: Literal["json", "yaml"]) -> str:
        """Return the server's configuration export without parsing or normalizing it."""
        if format not in ("json", "yaml"):
            raise ValueError("format must be 'json' or 'yaml'")
        text = self.get(
            f"/agents/{_path_id(agent_id, 'agent_id')}/configuration/export",
            params={"format": format},
            text=True,
        )
        if not isinstance(text, str) or not text.strip():
            raise EmptyConfigurationExportError("empty configuration export")
        return text

    def set_agent_lifecycle(self, agent_id: str, *, status: Literal["active", "disabled"], active: bool) -> AgentConfig:
        """Send one bounded lifecycle change to ``PUT /agents/{agent_id}``.

        The request body is exactly ``{"status": ..., "active": ...}``: the
        server's ``AIAgentUpdate`` schema accepts ~40 fields, but a lifecycle
        change must never carry any of them, so this method has no other
        parameters. ``status`` is limited to the two supported values locally.

        The route has **no** version or ``If-Match`` check: ``config_version``
        only increments, and the server never compares it. A caller's expected
        version is a local best-effort guard, not an atomicity claim.

        The write is sent exactly once. Runtime/serving effect is not
        observable through this client: no serving route exists, so callers
        must not claim one.
        """
        agent_id = _path_id(agent_id, "agent_id")
        if status not in ("active", "disabled"):
            raise ValueError("status must be 'active' or 'disabled'")
        if not isinstance(active, bool):
            raise ValueError("active must be a boolean")
        return self.model(
            AgentConfig,
            self.put(f"/agents/{agent_id}", json={"status": status, "active": active}),
        )

    def set_agent_assignments(
        self,
        agent_id: str,
        *,
        department_id: str | None | _Unset = UNSET,
        team_id: str | None | _Unset = UNSET,
        skill_ids: list[str] | _Unset = UNSET,
        tool_ids: list[str] | _Unset = UNSET,
        policy_ids: list[str] | _Unset = UNSET,
        guardrail_ids: list[str] | _Unset = UNSET,
        data_source_ids: list[str] | _Unset = UNSET,
    ) -> AgentConfig:
        """Send one bounded assignment change to ``PUT /agents/{agent_id}``.

        The body carries **exactly** the reference fields the caller passed and
        nothing else: the server's ``AIAgentUpdate`` schema accepts ~40 fields,
        and this is not a generic CRUD fallback. A field that is omitted is
        unchanged; ``department_id=None``/``team_id=None`` clears that scalar; a
        list (including ``[]``) replaces that family exactly (ids are
        de-duplicated, order preserved). There are no ``tools``/``data_sources``
        name aliases and no lifecycle fields here.

        Server behaviour this client relies on and does not re-implement:
        ``update`` validates that tenant-scoped references exist in the caller's
        tenant, while ``tool_ids`` and ``data_source_ids`` address unscoped
        global catalogs by design. The route has **no** version or ``If-Match``
        check: ``config_version`` only increments and the server never compares
        it, so a caller's expected version is a local best-effort guard, not an
        atomicity claim.

        Two further facts callers must not paper over: this route does **not**
        regenerate or publish the agent's Application file (only the VibeCoder
        plan-apply path does), and ``disable_direct_agent_mutations`` gates agent
        creation only, never this ``PUT``. Runtime enforcement of the new
        references is not observable through this client: no serving readback
        route exists.
        """
        agent_id = _path_id(agent_id, "agent_id")
        body = prepare_assignment_update(
            department_id=department_id,
            team_id=team_id,
            skill_ids=skill_ids,
            tool_ids=tool_ids,
            policy_ids=policy_ids,
            guardrail_ids=guardrail_ids,
            data_source_ids=data_source_ids,
        )
        return self.model(AgentConfig, self.put(f"/agents/{agent_id}", json=body))

    def delete_agent(self, agent_id: str) -> None:
        """Send exactly one ``DELETE /agents/{agent_id}`` (204, no body).

        This is a hard delete, and every fact below is the server's, not this
        client's, and none of it is reversible through ``hc``:

        * ``DELETE FROM agents`` - no soft delete, no tombstone, no retention
          window and no undelete route exist. Only a server audit row remains.
        * the generated agent code file is removed from the runtime as part of
          the delete (``unpublish_and_remove``).
        * the server guards **one** reference only: schedules pointing at the
          agent answer ``409`` (``EntityInUseError``) and nothing is deleted.
          Default-agent and orchestrator selection, engine bindings
          (``default_agent_id``), sessions and utility agents are **not**
          guarded - there is no foreign key - so the server can delete an agent
          they still reference.
        * the route needs an authenticated tenant user only: no admin or role
          check is applied to this delete.
        * ``hc ams restore`` is a tuning-receipt field replay onto an *existing*
          agent, so it can never restore a deleted one.

        Sending is once-only by contract: a transport failure leaves the
        outcome unknown, and the only way to establish it is a read that 404s.
        This method never retries and never reads back.
        """
        self.delete(f"/agents/{_path_id(agent_id, 'agent_id')}")

    def create_tuning_session(self, agent_id: str) -> TuningSession:
        _path_id(agent_id, "agent_id")
        return self.model(TuningSession, self.post("/vibecoder/sessions", json={"agent_id": agent_id, "mode": "plan"}))

    def generate_tuning_plan(
        self,
        session_id: str,
        *,
        prompt: str,
        idempotency_key: str,
        exact_changes: dict[str, JsonValue] | None = None,
    ) -> TuningPlan:
        """Generate a modify plan; ``exact_changes`` asks AMS to set exactly these field values without a model."""
        session_id = _path_id(session_id, "session_id")
        body: dict[str, JsonValue] = {"operation": "modify", "prompt": prompt, "idempotency_key": idempotency_key}
        if exact_changes is not None:
            if not isinstance(exact_changes, dict) or not exact_changes:
                raise ValueError("exact_changes must be a non-empty dict of field values")
            body["exact_changes"] = exact_changes
        return self.model(TuningPlan, self.post(f"/vibecoder/sessions/{session_id}/plan", json=body))

    def get_tuning_plan(self, plan_id: str) -> TuningPlan:
        return self.model(TuningPlan, self.get(f"/vibecoder/plans/{_path_id(plan_id, 'plan_id')}"))

    def apply_tuning_plan(
        self, plan_id: str, *, plan_hash: str, expected_config_version: int, confirm: bool
    ) -> TuningPlan:
        plan_id = _path_id(plan_id, "plan_id")
        plan_hash = _plan_hash(plan_hash)
        _config_version(expected_config_version)
        return self.model(
            TuningPlan,
            self.post(
                f"/vibecoder/plans/{plan_id}/apply",
                json={"plan_hash": plan_hash, "expected_config_version": expected_config_version, "confirm": confirm},
            ),
        )

    def rollback_tuning_plan(
        self, plan_id: str, *, expected_config_version: int, confirm: bool, reason: str
    ) -> TuningPlan:
        plan_id = _path_id(plan_id, "plan_id")
        _config_version(expected_config_version)
        return self.model(
            TuningPlan,
            self.post(
                f"/vibecoder/plans/{plan_id}/rollback",
                json={"expected_config_version": expected_config_version, "confirm": confirm, "reason": reason},
            ),
        )
