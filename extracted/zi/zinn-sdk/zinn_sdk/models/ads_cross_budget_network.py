from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_cross_budget_network_reason import AdsCrossBudgetNetworkReason

T = TypeVar("T", bound="AdsCrossBudgetNetwork")


@_attrs_define
class AdsCrossBudgetNetwork:
    """
    Attributes:
        connection_id (UUID):
        platform (str):
        label (str):
        currency (str):
        ceiling_minor (int | None):
        cost_minor (int):
        conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV): every conversion the network recorded,
            biddable goal or not. Not the same noun as `value_minor`.
        value_minor (int): Conversion value on the goals used for BIDDING only (Google `conversions_value`; 0 for a
            network whose value is not read). `roas_pct` is over this value; never divide it by `conversions_milli`.
        cost_per_conversion_minor (int | None): Cost per RECORDED conversion.
        roas_pct (int | None): Biddable value per unit spent, as a percent.
        reason (AdsCrossBudgetNetworkReason):
    """

    connection_id: UUID
    platform: str
    label: str
    currency: str
    ceiling_minor: int | None
    cost_minor: int
    conversions_milli: int
    value_minor: int
    cost_per_conversion_minor: int | None
    roas_pct: int | None
    reason: AdsCrossBudgetNetworkReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        platform = self.platform

        label = self.label

        currency = self.currency

        ceiling_minor: int | None
        ceiling_minor = self.ceiling_minor

        cost_minor = self.cost_minor

        conversions_milli = self.conversions_milli

        value_minor = self.value_minor

        cost_per_conversion_minor: int | None
        cost_per_conversion_minor = self.cost_per_conversion_minor

        roas_pct: int | None
        roas_pct = self.roas_pct

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "label": label,
                "currency": currency,
                "ceiling_minor": ceiling_minor,
                "cost_minor": cost_minor,
                "conversions_milli": conversions_milli,
                "value_minor": value_minor,
                "cost_per_conversion_minor": cost_per_conversion_minor,
                "roas_pct": roas_pct,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = d.pop("platform")

        label = d.pop("label")

        currency = d.pop("currency")

        def _parse_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ceiling_minor = _parse_ceiling_minor(d.pop("ceiling_minor"))

        cost_minor = d.pop("cost_minor")

        conversions_milli = d.pop("conversions_milli")

        value_minor = d.pop("value_minor")

        def _parse_cost_per_conversion_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cost_per_conversion_minor = _parse_cost_per_conversion_minor(d.pop("cost_per_conversion_minor"))

        def _parse_roas_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        roas_pct = _parse_roas_pct(d.pop("roas_pct"))

        reason = AdsCrossBudgetNetworkReason(d.pop("reason"))

        ads_cross_budget_network = cls(
            connection_id=connection_id,
            platform=platform,
            label=label,
            currency=currency,
            ceiling_minor=ceiling_minor,
            cost_minor=cost_minor,
            conversions_milli=conversions_milli,
            value_minor=value_minor,
            cost_per_conversion_minor=cost_per_conversion_minor,
            roas_pct=roas_pct,
            reason=reason,
        )

        ads_cross_budget_network.additional_properties = d
        return ads_cross_budget_network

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
