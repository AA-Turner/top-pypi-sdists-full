from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_invoicing_gateway_status_gateways_item import AgencyInvoicingGatewayStatusGatewaysItem


T = TypeVar("T", bound="AgencyInvoicingGatewayStatus")


@_attrs_define
class AgencyInvoicingGatewayStatus:
    """
    Attributes:
        established (bool): ⛔ `false` means we could NOT look, which is not the same fact as "you have none" — one is
            ours to fix and the other is yours. A screen must not render them the same way.
        gateways (list[AgencyInvoicingGatewayStatusGatewaysItem]):
        can_collect_online (bool | Unset):
    """

    established: bool
    gateways: list[AgencyInvoicingGatewayStatusGatewaysItem]
    can_collect_online: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        established = self.established

        gateways = []
        for gateways_item_data in self.gateways:
            gateways_item = gateways_item_data.to_dict()
            gateways.append(gateways_item)

        can_collect_online = self.can_collect_online

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "established": established,
                "gateways": gateways,
            }
        )
        if can_collect_online is not UNSET:
            field_dict["can_collect_online"] = can_collect_online

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_invoicing_gateway_status_gateways_item import AgencyInvoicingGatewayStatusGatewaysItem  # noqa: PLC0415

        d = dict(src_dict)
        established = d.pop("established")

        gateways = []
        _gateways = d.pop("gateways")
        for gateways_item_data in _gateways:
            gateways_item = AgencyInvoicingGatewayStatusGatewaysItem.from_dict(gateways_item_data)

            gateways.append(gateways_item)

        can_collect_online = d.pop("can_collect_online", UNSET)

        agency_invoicing_gateway_status = cls(
            established=established,
            gateways=gateways,
            can_collect_online=can_collect_online,
        )

        agency_invoicing_gateway_status.additional_properties = d
        return agency_invoicing_gateway_status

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
