from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_quota_price_interval import AdminQuotaPriceInterval
from ..models.admin_quota_price_resource import AdminQuotaPriceResource
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminQuotaPrice")


@_attrs_define
class AdminQuotaPrice:
    """
    Attributes:
        resource (AdminQuotaPriceResource):
        currency (str):
        amount_minor (int): Price of ONE step, integer minor units, NET. ⛔ Must be positive — enforced at the database.
            A zero price is not a discount, it is a free upgrade that bills nothing for ever.
        product_line (str | Unset): Line-specific price, or empty for the platform-wide one.
        interval (AdminQuotaPriceInterval | Unset):
        is_active (bool | Unset):
        step (int | Unset):
        unit (str | Unset):
    """

    resource: AdminQuotaPriceResource
    currency: str
    amount_minor: int
    product_line: str | Unset = UNSET
    interval: AdminQuotaPriceInterval | Unset = UNSET
    is_active: bool | Unset = UNSET
    step: int | Unset = UNSET
    unit: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource.value

        currency = self.currency

        amount_minor = self.amount_minor

        product_line = self.product_line

        interval: str | Unset = UNSET
        if not isinstance(self.interval, Unset):
            interval = self.interval.value

        is_active = self.is_active

        step = self.step

        unit = self.unit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "currency": currency,
                "amount_minor": amount_minor,
            }
        )
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if interval is not UNSET:
            field_dict["interval"] = interval
        if is_active is not UNSET:
            field_dict["is_active"] = is_active
        if step is not UNSET:
            field_dict["step"] = step
        if unit is not UNSET:
            field_dict["unit"] = unit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = AdminQuotaPriceResource(d.pop("resource"))

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        product_line = d.pop("product_line", UNSET)

        _interval = d.pop("interval", UNSET)
        interval: AdminQuotaPriceInterval | Unset
        if isinstance(_interval, Unset):
            interval = UNSET
        else:
            interval = AdminQuotaPriceInterval(_interval)

        is_active = d.pop("is_active", UNSET)

        step = d.pop("step", UNSET)

        unit = d.pop("unit", UNSET)

        admin_quota_price = cls(
            resource=resource,
            currency=currency,
            amount_minor=amount_minor,
            product_line=product_line,
            interval=interval,
            is_active=is_active,
            step=step,
            unit=unit,
        )

        admin_quota_price.additional_properties = d
        return admin_quota_price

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
