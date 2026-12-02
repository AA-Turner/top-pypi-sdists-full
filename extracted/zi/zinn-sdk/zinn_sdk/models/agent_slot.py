from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agent_slot_app_kind import AgentSlotAppKind
from ..models.agent_slot_kind import AgentSlotKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agent_resources import AgentResources


T = TypeVar("T", bound="AgentSlot")


@_attrs_define
class AgentSlot:
    """
    Attributes:
        id (UUID):
        kind (AgentSlotKind):
        plan_code (str):
        plan_name (str):
        resources (AgentResources):
        ai_credit_monthly_micros (int):
        ends_at (datetime.datetime | None):
        app_kind (AgentSlotAppKind | Unset): Which apps this slot may run. An AI Hosting subscription is an
            `environment` slot, sized by its `ai_env_*` grants; its model calls spend the plan's included AI credit.
    """

    id: UUID
    kind: AgentSlotKind
    plan_code: str
    plan_name: str
    resources: AgentResources
    ai_credit_monthly_micros: int
    ends_at: datetime.datetime | None
    app_kind: AgentSlotAppKind | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        plan_code = self.plan_code

        plan_name = self.plan_name

        resources = self.resources.to_dict()

        ai_credit_monthly_micros = self.ai_credit_monthly_micros

        ends_at: None | str
        if isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        app_kind: str | Unset = UNSET
        if not isinstance(self.app_kind, Unset):
            app_kind = self.app_kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "plan_code": plan_code,
                "plan_name": plan_name,
                "resources": resources,
                "ai_credit_monthly_micros": ai_credit_monthly_micros,
                "ends_at": ends_at,
            }
        )
        if app_kind is not UNSET:
            field_dict["app_kind"] = app_kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_resources import AgentResources  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = AgentSlotKind(d.pop("kind"))

        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        resources = AgentResources.from_dict(d.pop("resources"))

        ai_credit_monthly_micros = d.pop("ai_credit_monthly_micros")

        def _parse_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        _app_kind = d.pop("app_kind", UNSET)
        app_kind: AgentSlotAppKind | Unset
        if isinstance(_app_kind, Unset):
            app_kind = UNSET
        else:
            app_kind = AgentSlotAppKind(_app_kind)

        agent_slot = cls(
            id=id,
            kind=kind,
            plan_code=plan_code,
            plan_name=plan_name,
            resources=resources,
            ai_credit_monthly_micros=ai_credit_monthly_micros,
            ends_at=ends_at,
            app_kind=app_kind,
        )

        agent_slot.additional_properties = d
        return agent_slot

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
