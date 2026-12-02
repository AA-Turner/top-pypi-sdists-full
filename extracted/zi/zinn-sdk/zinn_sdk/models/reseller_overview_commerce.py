from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_overview_commerce_gateways_item import ResellerOverviewCommerceGatewaysItem


T = TypeVar("T", bound="ResellerOverviewCommerce")


@_attrs_define
class ResellerOverviewCommerce:
    """
    Attributes:
        gateways (list[ResellerOverviewCommerceGatewaysItem]): The payment accounts this reseller has connected, with
            the display name the rest of the panel uses.
        gateway_gap (bool): Active, but no gateway connected — nobody can pay you.
        has_invoicing_entity (bool):
        invoicing_gap (bool):
        lines_offered (int):
        lines_total (int):
        manage_route (str):
    """

    gateways: list[ResellerOverviewCommerceGatewaysItem]
    gateway_gap: bool
    has_invoicing_entity: bool
    invoicing_gap: bool
    lines_offered: int
    lines_total: int
    manage_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        gateways = []
        for gateways_item_data in self.gateways:
            gateways_item = gateways_item_data.to_dict()
            gateways.append(gateways_item)

        gateway_gap = self.gateway_gap

        has_invoicing_entity = self.has_invoicing_entity

        invoicing_gap = self.invoicing_gap

        lines_offered = self.lines_offered

        lines_total = self.lines_total

        manage_route = self.manage_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "gateways": gateways,
                "gateway_gap": gateway_gap,
                "has_invoicing_entity": has_invoicing_entity,
                "invoicing_gap": invoicing_gap,
                "lines_offered": lines_offered,
                "lines_total": lines_total,
                "manage_route": manage_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_overview_commerce_gateways_item import ResellerOverviewCommerceGatewaysItem  # noqa: PLC0415

        d = dict(src_dict)
        gateways = []
        _gateways = d.pop("gateways")
        for gateways_item_data in _gateways:
            gateways_item = ResellerOverviewCommerceGatewaysItem.from_dict(gateways_item_data)

            gateways.append(gateways_item)

        gateway_gap = d.pop("gateway_gap")

        has_invoicing_entity = d.pop("has_invoicing_entity")

        invoicing_gap = d.pop("invoicing_gap")

        lines_offered = d.pop("lines_offered")

        lines_total = d.pop("lines_total")

        manage_route = d.pop("manage_route")

        reseller_overview_commerce = cls(
            gateways=gateways,
            gateway_gap=gateway_gap,
            has_invoicing_entity=has_invoicing_entity,
            invoicing_gap=invoicing_gap,
            lines_offered=lines_offered,
            lines_total=lines_total,
            manage_route=manage_route,
        )

        reseller_overview_commerce.additional_properties = d
        return reseller_overview_commerce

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
