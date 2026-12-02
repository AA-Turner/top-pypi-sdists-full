from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agent_resources import AgentResources


T = TypeVar("T", bound="AgentPlanOffer")


@_attrs_define
class AgentPlanOffer:
    """
    Attributes:
        plan_code (str):
        plan_name (str):
        plan_version_id (UUID):
        currency (str):
        monthly_minor (int): Monthly price in minor units (renewal).
        first_month_minor (int | None): The first month's price when the intro applies to this organisation, else null.
        resources (AgentResources):
        ai_credit_monthly_micros (int):
    """

    plan_code: str
    plan_name: str
    plan_version_id: UUID
    currency: str
    monthly_minor: int
    first_month_minor: int | None
    resources: AgentResources
    ai_credit_monthly_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        plan_version_id = str(self.plan_version_id)

        currency = self.currency

        monthly_minor = self.monthly_minor

        first_month_minor: int | None
        first_month_minor = self.first_month_minor

        resources = self.resources.to_dict()

        ai_credit_monthly_micros = self.ai_credit_monthly_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "plan_version_id": plan_version_id,
                "currency": currency,
                "monthly_minor": monthly_minor,
                "first_month_minor": first_month_minor,
                "resources": resources,
                "ai_credit_monthly_micros": ai_credit_monthly_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_resources import AgentResources  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        plan_version_id = UUID(d.pop("plan_version_id"))

        currency = d.pop("currency")

        monthly_minor = d.pop("monthly_minor")

        def _parse_first_month_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        first_month_minor = _parse_first_month_minor(d.pop("first_month_minor"))

        resources = AgentResources.from_dict(d.pop("resources"))

        ai_credit_monthly_micros = d.pop("ai_credit_monthly_micros")

        agent_plan_offer = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            plan_version_id=plan_version_id,
            currency=currency,
            monthly_minor=monthly_minor,
            first_month_minor=first_month_minor,
            resources=resources,
            ai_credit_monthly_micros=ai_credit_monthly_micros,
        )

        agent_plan_offer.additional_properties = d
        return agent_plan_offer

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
