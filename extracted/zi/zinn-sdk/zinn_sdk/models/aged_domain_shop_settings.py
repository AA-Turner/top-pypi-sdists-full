from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgedDomainShopSettings")


@_attrs_define
class AgedDomainShopSettings:
    """
    Attributes:
        shop_open (bool | Unset):
        check_fresh_seconds (int | Unset):
        hold_hours (int | Unset):
        self_serve_max_minor (int | None | Unset):
        fulfilment_sla_hours (int | Unset):
    """

    shop_open: bool | Unset = UNSET
    check_fresh_seconds: int | Unset = UNSET
    hold_hours: int | Unset = UNSET
    self_serve_max_minor: int | None | Unset = UNSET
    fulfilment_sla_hours: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        shop_open = self.shop_open

        check_fresh_seconds = self.check_fresh_seconds

        hold_hours = self.hold_hours

        self_serve_max_minor: int | None | Unset
        if isinstance(self.self_serve_max_minor, Unset):
            self_serve_max_minor = UNSET
        else:
            self_serve_max_minor = self.self_serve_max_minor

        fulfilment_sla_hours = self.fulfilment_sla_hours

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if shop_open is not UNSET:
            field_dict["shop_open"] = shop_open
        if check_fresh_seconds is not UNSET:
            field_dict["check_fresh_seconds"] = check_fresh_seconds
        if hold_hours is not UNSET:
            field_dict["hold_hours"] = hold_hours
        if self_serve_max_minor is not UNSET:
            field_dict["self_serve_max_minor"] = self_serve_max_minor
        if fulfilment_sla_hours is not UNSET:
            field_dict["fulfilment_sla_hours"] = fulfilment_sla_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        shop_open = d.pop("shop_open", UNSET)

        check_fresh_seconds = d.pop("check_fresh_seconds", UNSET)

        hold_hours = d.pop("hold_hours", UNSET)

        def _parse_self_serve_max_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        self_serve_max_minor = _parse_self_serve_max_minor(d.pop("self_serve_max_minor", UNSET))

        fulfilment_sla_hours = d.pop("fulfilment_sla_hours", UNSET)

        aged_domain_shop_settings = cls(
            shop_open=shop_open,
            check_fresh_seconds=check_fresh_seconds,
            hold_hours=hold_hours,
            self_serve_max_minor=self_serve_max_minor,
            fulfilment_sla_hours=fulfilment_sla_hours,
        )

        aged_domain_shop_settings.additional_properties = d
        return aged_domain_shop_settings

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
