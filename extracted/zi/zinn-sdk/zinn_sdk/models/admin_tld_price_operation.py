from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_tld_price_operation_operation import AdminTldPriceOperationOperation
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTldPriceOperation")


@_attrs_define
class AdminTldPriceOperation:
    """One priced operation for one TLD, as staff see it — including the registrar wholesale, which no customer surface
    carries.

        Attributes:
            operation (AdminTldPriceOperationOperation):
            cost_minor (int): Registrar wholesale. **Engine secret** — staff surfaces only.
            sell_minor (int): What we charge — the override when one is set, else the derived price.
            derived_sell_minor (int): Cost + margin, charm-rounded, ignoring any override. Shown beside `sell_minor` so a
                fixed price has visible provenance ("cost + 35% would be $11.99; you set $14.99") rather than being a number
                nobody can reason about.
            margin_bps (int): The margin actually applied to `derived_sell_minor`, for audit.
            realised_margin_minor (int): Cash margin per unit — sell less wholesale. Defined even at zero cost.
            margin_bps_override (int | None | Unset): The markup the owner set; null means the platform default.
            sell_override_minor (int | None | Unset): An absolute sell price that wins over the derived one; null means
                derived.
            realised_margin_bps (int | None | Unset): Actual margin as basis points of wholesale, or **null** where it is
                undefined (zero cost). Null, never `0`: "a percentage is meaningless here" and "we make nothing on this" are
                different answers and only one is alarming.
            tld (str | Unset):
            currency (str | Unset): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example:
                USD.
            minor_exponent (int | Unset): ISO-4217 minor-unit exponent the integers above are expressed in.
    """

    operation: AdminTldPriceOperationOperation
    cost_minor: int
    sell_minor: int
    derived_sell_minor: int
    margin_bps: int
    realised_margin_minor: int
    margin_bps_override: int | None | Unset = UNSET
    sell_override_minor: int | None | Unset = UNSET
    realised_margin_bps: int | None | Unset = UNSET
    tld: str | Unset = UNSET
    currency: str | Unset = UNSET
    minor_exponent: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        operation = self.operation.value

        cost_minor = self.cost_minor

        sell_minor = self.sell_minor

        derived_sell_minor = self.derived_sell_minor

        margin_bps = self.margin_bps

        realised_margin_minor = self.realised_margin_minor

        margin_bps_override: int | None | Unset
        if isinstance(self.margin_bps_override, Unset):
            margin_bps_override = UNSET
        else:
            margin_bps_override = self.margin_bps_override

        sell_override_minor: int | None | Unset
        if isinstance(self.sell_override_minor, Unset):
            sell_override_minor = UNSET
        else:
            sell_override_minor = self.sell_override_minor

        realised_margin_bps: int | None | Unset
        if isinstance(self.realised_margin_bps, Unset):
            realised_margin_bps = UNSET
        else:
            realised_margin_bps = self.realised_margin_bps

        tld = self.tld

        currency = self.currency

        minor_exponent = self.minor_exponent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "operation": operation,
                "cost_minor": cost_minor,
                "sell_minor": sell_minor,
                "derived_sell_minor": derived_sell_minor,
                "margin_bps": margin_bps,
                "realised_margin_minor": realised_margin_minor,
            }
        )
        if margin_bps_override is not UNSET:
            field_dict["margin_bps_override"] = margin_bps_override
        if sell_override_minor is not UNSET:
            field_dict["sell_override_minor"] = sell_override_minor
        if realised_margin_bps is not UNSET:
            field_dict["realised_margin_bps"] = realised_margin_bps
        if tld is not UNSET:
            field_dict["tld"] = tld
        if currency is not UNSET:
            field_dict["currency"] = currency
        if minor_exponent is not UNSET:
            field_dict["minor_exponent"] = minor_exponent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        operation = AdminTldPriceOperationOperation(d.pop("operation"))

        cost_minor = d.pop("cost_minor")

        sell_minor = d.pop("sell_minor")

        derived_sell_minor = d.pop("derived_sell_minor")

        margin_bps = d.pop("margin_bps")

        realised_margin_minor = d.pop("realised_margin_minor")

        def _parse_margin_bps_override(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        margin_bps_override = _parse_margin_bps_override(d.pop("margin_bps_override", UNSET))

        def _parse_sell_override_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        sell_override_minor = _parse_sell_override_minor(d.pop("sell_override_minor", UNSET))

        def _parse_realised_margin_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        realised_margin_bps = _parse_realised_margin_bps(d.pop("realised_margin_bps", UNSET))

        tld = d.pop("tld", UNSET)

        currency = d.pop("currency", UNSET)

        minor_exponent = d.pop("minor_exponent", UNSET)

        admin_tld_price_operation = cls(
            operation=operation,
            cost_minor=cost_minor,
            sell_minor=sell_minor,
            derived_sell_minor=derived_sell_minor,
            margin_bps=margin_bps,
            realised_margin_minor=realised_margin_minor,
            margin_bps_override=margin_bps_override,
            sell_override_minor=sell_override_minor,
            realised_margin_bps=realised_margin_bps,
            tld=tld,
            currency=currency,
            minor_exponent=minor_exponent,
        )

        admin_tld_price_operation.additional_properties = d
        return admin_tld_price_operation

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
