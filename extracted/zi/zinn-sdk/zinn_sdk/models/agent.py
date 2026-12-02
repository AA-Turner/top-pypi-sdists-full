from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agent_app_code import AgentAppCode
from ..models.agent_paid_by import AgentPaidBy
from ..models.agent_run_state import AgentRunState
from ..models.agent_suspend_reason import AgentSuspendReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agent_resources import AgentResources


T = TypeVar("T", bound="Agent")


@_attrs_define
class Agent:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        app (AgentAppCode): The app an agent runs. One named component so a generator never derives the name `AgentApp`
            from `Agent.app`, which collides with the `AgentApp` catalogue object below.
        status (AgentRunState): Where a hosted agent is in its life. A named component because a generator would
            otherwise derive `AgentStatus` from `Agent.status`, which collides with the `AgentStatus` capability object.
        status_detail (str):
        suspend_reason (AgentSuspendReason):
        plan_code (str):
        paid_by (AgentPaidBy):
        resources (AgentResources):
        url (str):
        model (str):
        monthly_cap_micros (int | None):
        spent_period_micros (int):
        created_at (datetime.datetime | None):
        provisioned_at (datetime.datetime | None):
        memory_addon_mb (int | Unset): The "+1 GB memory" add-on memory the running pod was started with (MiB), on top
            of `resources.memory_mb` (the plan's). See `getAgentMemory`.
    """

    id: UUID
    org_id: UUID
    name: str
    app: AgentAppCode
    status: AgentRunState
    status_detail: str
    suspend_reason: AgentSuspendReason
    plan_code: str
    paid_by: AgentPaidBy
    resources: AgentResources
    url: str
    model: str
    monthly_cap_micros: int | None
    spent_period_micros: int
    created_at: datetime.datetime | None
    provisioned_at: datetime.datetime | None
    memory_addon_mb: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        app = self.app.value

        status = self.status.value

        status_detail = self.status_detail

        suspend_reason = self.suspend_reason.value

        plan_code = self.plan_code

        paid_by = self.paid_by.value

        resources = self.resources.to_dict()

        url = self.url

        model = self.model

        monthly_cap_micros: int | None
        monthly_cap_micros = self.monthly_cap_micros

        spent_period_micros = self.spent_period_micros

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        provisioned_at: None | str
        if isinstance(self.provisioned_at, datetime.datetime):
            provisioned_at = self.provisioned_at.isoformat()
        else:
            provisioned_at = self.provisioned_at

        memory_addon_mb = self.memory_addon_mb

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "app": app,
                "status": status,
                "status_detail": status_detail,
                "suspend_reason": suspend_reason,
                "plan_code": plan_code,
                "paid_by": paid_by,
                "resources": resources,
                "url": url,
                "model": model,
                "monthly_cap_micros": monthly_cap_micros,
                "spent_period_micros": spent_period_micros,
                "created_at": created_at,
                "provisioned_at": provisioned_at,
            }
        )
        if memory_addon_mb is not UNSET:
            field_dict["memory_addon_mb"] = memory_addon_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_resources import AgentResources  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        app = AgentAppCode(d.pop("app"))

        status = AgentRunState(d.pop("status"))

        status_detail = d.pop("status_detail")

        suspend_reason = AgentSuspendReason(d.pop("suspend_reason"))

        plan_code = d.pop("plan_code")

        paid_by = AgentPaidBy(d.pop("paid_by"))

        resources = AgentResources.from_dict(d.pop("resources"))

        url = d.pop("url")

        model = d.pop("model")

        def _parse_monthly_cap_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_cap_micros = _parse_monthly_cap_micros(d.pop("monthly_cap_micros"))

        spent_period_micros = d.pop("spent_period_micros")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        def _parse_provisioned_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                provisioned_at_type_0 = datetime.datetime.fromisoformat(data)

                return provisioned_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        provisioned_at = _parse_provisioned_at(d.pop("provisioned_at"))

        memory_addon_mb = d.pop("memory_addon_mb", UNSET)

        agent = cls(
            id=id,
            org_id=org_id,
            name=name,
            app=app,
            status=status,
            status_detail=status_detail,
            suspend_reason=suspend_reason,
            plan_code=plan_code,
            paid_by=paid_by,
            resources=resources,
            url=url,
            model=model,
            monthly_cap_micros=monthly_cap_micros,
            spent_period_micros=spent_period_micros,
            created_at=created_at,
            provisioned_at=provisioned_at,
            memory_addon_mb=memory_addon_mb,
        )

        agent.additional_properties = d
        return agent

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
