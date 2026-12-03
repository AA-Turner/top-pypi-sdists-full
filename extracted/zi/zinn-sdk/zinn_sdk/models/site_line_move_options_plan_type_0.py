from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteLineMoveOptionsPlanType0")


@_attrs_define
class SiteLineMoveOptionsPlanType0:
    """The cheapest monthly plan of the target line, when `price_due`.

    Attributes:
        code (str):
        name (str):
        plan_version_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        amount_minor (int):
        currency (str):
        interval (str):
    """

    code: str
    name: str
    plan_version_id: UUID
    amount_minor: int
    currency: str
    interval: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        plan_version_id = str(self.plan_version_id)

        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "plan_version_id": plan_version_id,
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        plan_version_id = UUID(d.pop("plan_version_id"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        site_line_move_options_plan_type_0 = cls(
            code=code,
            name=name,
            plan_version_id=plan_version_id,
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
        )

        site_line_move_options_plan_type_0.additional_properties = d
        return site_line_move_options_plan_type_0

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
