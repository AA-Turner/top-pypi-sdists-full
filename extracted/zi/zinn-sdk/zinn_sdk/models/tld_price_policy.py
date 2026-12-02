from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TldPricePolicy")


@_attrs_define
class TldPricePolicy:
    """An **absolute** statement of pricing policy, not a patch. Both fields are required and nullable; `null` clears that
    override and returns the row to the platform default.

        Attributes:
            margin_bps_override (int | None): Markup on registrar wholesale, in basis points. Sticky across the refresh
                cron.
            sell_override_minor (int | None): An absolute sell price in minor units. The only way to price an operation
                bought at zero cost — which is every registrar's WHOIS privacy.
    """

    margin_bps_override: int | None
    sell_override_minor: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        margin_bps_override: int | None
        margin_bps_override = self.margin_bps_override

        sell_override_minor: int | None
        sell_override_minor = self.sell_override_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "margin_bps_override": margin_bps_override,
                "sell_override_minor": sell_override_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_margin_bps_override(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        margin_bps_override = _parse_margin_bps_override(d.pop("margin_bps_override"))

        def _parse_sell_override_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        sell_override_minor = _parse_sell_override_minor(d.pop("sell_override_minor"))

        tld_price_policy = cls(
            margin_bps_override=margin_bps_override,
            sell_override_minor=sell_override_minor,
        )

        tld_price_policy.additional_properties = d
        return tld_price_policy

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
