from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_capabilities_domain_orders import PartnerCapabilitiesDomainOrders
    from ..models.partner_capabilities_hosting_orders import PartnerCapabilitiesHostingOrders
    from ..models.partner_capabilities_site_moves import PartnerCapabilitiesSiteMoves


T = TypeVar("T", bound="PartnerCapabilities")


@_attrs_define
class PartnerCapabilities:
    """
    Attributes:
        hosting_orders (PartnerCapabilitiesHostingOrders):
        domain_orders (PartnerCapabilitiesDomainOrders | Unset): What domain orders accept for YOUR programme.
        site_moves (PartnerCapabilitiesSiteMoves | Unset): The site-move contract (`createPartnerSiteMove`). Every value
            is derived: `served` from the mounted route, `plans` from the same functions a move is refused on.
    """

    hosting_orders: PartnerCapabilitiesHostingOrders
    domain_orders: PartnerCapabilitiesDomainOrders | Unset = UNSET
    site_moves: PartnerCapabilitiesSiteMoves | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hosting_orders = self.hosting_orders.to_dict()

        domain_orders: dict[str, Any] | Unset = UNSET
        if not isinstance(self.domain_orders, Unset):
            domain_orders = self.domain_orders.to_dict()

        site_moves: dict[str, Any] | Unset = UNSET
        if not isinstance(self.site_moves, Unset):
            site_moves = self.site_moves.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hosting_orders": hosting_orders,
            }
        )
        if domain_orders is not UNSET:
            field_dict["domain_orders"] = domain_orders
        if site_moves is not UNSET:
            field_dict["site_moves"] = site_moves

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_capabilities_domain_orders import PartnerCapabilitiesDomainOrders  # noqa: PLC0415
        from ..models.partner_capabilities_hosting_orders import PartnerCapabilitiesHostingOrders  # noqa: PLC0415
        from ..models.partner_capabilities_site_moves import PartnerCapabilitiesSiteMoves  # noqa: PLC0415

        d = dict(src_dict)
        hosting_orders = PartnerCapabilitiesHostingOrders.from_dict(d.pop("hosting_orders"))

        _domain_orders = d.pop("domain_orders", UNSET)
        domain_orders: PartnerCapabilitiesDomainOrders | Unset
        if isinstance(_domain_orders, Unset):
            domain_orders = UNSET
        else:
            domain_orders = PartnerCapabilitiesDomainOrders.from_dict(_domain_orders)

        _site_moves = d.pop("site_moves", UNSET)
        site_moves: PartnerCapabilitiesSiteMoves | Unset
        if isinstance(_site_moves, Unset):
            site_moves = UNSET
        else:
            site_moves = PartnerCapabilitiesSiteMoves.from_dict(_site_moves)

        partner_capabilities = cls(
            hosting_orders=hosting_orders,
            domain_orders=domain_orders,
            site_moves=site_moves,
        )

        partner_capabilities.additional_properties = d
        return partner_capabilities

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
