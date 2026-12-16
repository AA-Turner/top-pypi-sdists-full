from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_seo_plan_period_billed import PartnerSeoPlanPeriodBilled


T = TypeVar("T", bound="PartnerSeoPlanPeriod")


@_attrs_define
class PartnerSeoPlanPeriod:
    """
    Attributes:
        period_start (datetime.date):
        period_end (datetime.date):
        plan_code (str):
        renew_key (str):
        billed (PartnerSeoPlanPeriodBilled):
        human_ref (str | Unset):
    """

    period_start: datetime.date
    period_end: datetime.date
    plan_code: str
    renew_key: str
    billed: PartnerSeoPlanPeriodBilled
    human_ref: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        plan_code = self.plan_code

        renew_key = self.renew_key

        billed = self.billed.to_dict()

        human_ref = self.human_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period_start": period_start,
                "period_end": period_end,
                "plan_code": plan_code,
                "renew_key": renew_key,
                "billed": billed,
            }
        )
        if human_ref is not UNSET:
            field_dict["human_ref"] = human_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_plan_period_billed import PartnerSeoPlanPeriodBilled  # noqa: PLC0415

        d = dict(src_dict)
        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        plan_code = d.pop("plan_code")

        renew_key = d.pop("renew_key")

        billed = PartnerSeoPlanPeriodBilled.from_dict(d.pop("billed"))

        human_ref = d.pop("human_ref", UNSET)

        partner_seo_plan_period = cls(
            period_start=period_start,
            period_end=period_end,
            plan_code=plan_code,
            renew_key=renew_key,
            billed=billed,
            human_ref=human_ref,
        )

        partner_seo_plan_period.additional_properties = d
        return partner_seo_plan_period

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
