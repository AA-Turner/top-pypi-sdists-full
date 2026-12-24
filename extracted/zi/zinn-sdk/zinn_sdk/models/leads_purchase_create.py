from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.leads_purchase_create_kind import LeadsPurchaseCreateKind
from ..models.leads_purchase_create_own_key_vendor import LeadsPurchaseCreateOwnKeyVendor
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.leads_filters import LeadsFilters
    from ..models.leads_live_query import LeadsLiveQuery


T = TypeVar("T", bound="LeadsPurchaseCreate")


@_attrs_define
class LeadsPurchaseCreate:
    """
    Attributes:
        quantity (int):
        expected_total_minor (int): The total in USD cents the client showed the buyer.
        kind (LeadsPurchaseCreateKind | Unset): `stored` buys leads we already hold (`filters`); `livefind` starts a
            live vendor search for this order (`live`), answered `202` with a `finding` purchase. Default:
            LeadsPurchaseCreateKind.STORED.
        filters (LeadsFilters | Unset): Every list is optional; an empty filter matches every sellable lead.
        live (LeadsLiveQuery | Unset):
        own_key_vendor (LeadsPurchaseCreateOwnKeyVendor | Unset): Live Find only: run the search on the customer's own
            connected key for this vendor. The total is then `0`; the vendor bills their own credits.
    """

    quantity: int
    expected_total_minor: int
    kind: LeadsPurchaseCreateKind | Unset = LeadsPurchaseCreateKind.STORED
    filters: LeadsFilters | Unset = UNSET
    live: LeadsLiveQuery | Unset = UNSET
    own_key_vendor: LeadsPurchaseCreateOwnKeyVendor | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        quantity = self.quantity

        expected_total_minor = self.expected_total_minor

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        filters: dict[str, Any] | Unset = UNSET
        if not isinstance(self.filters, Unset):
            filters = self.filters.to_dict()

        live: dict[str, Any] | Unset = UNSET
        if not isinstance(self.live, Unset):
            live = self.live.to_dict()

        own_key_vendor: str | Unset = UNSET
        if not isinstance(self.own_key_vendor, Unset):
            own_key_vendor = self.own_key_vendor.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "quantity": quantity,
                "expected_total_minor": expected_total_minor,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if filters is not UNSET:
            field_dict["filters"] = filters
        if live is not UNSET:
            field_dict["live"] = live
        if own_key_vendor is not UNSET:
            field_dict["own_key_vendor"] = own_key_vendor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.leads_filters import LeadsFilters  # noqa: PLC0415
        from ..models.leads_live_query import LeadsLiveQuery  # noqa: PLC0415

        d = dict(src_dict)
        quantity = d.pop("quantity")

        expected_total_minor = d.pop("expected_total_minor")

        _kind = d.pop("kind", UNSET)
        kind: LeadsPurchaseCreateKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = LeadsPurchaseCreateKind(_kind)

        _filters = d.pop("filters", UNSET)
        filters: LeadsFilters | Unset
        if isinstance(_filters, Unset):
            filters = UNSET
        else:
            filters = LeadsFilters.from_dict(_filters)

        _live = d.pop("live", UNSET)
        live: LeadsLiveQuery | Unset
        if isinstance(_live, Unset):
            live = UNSET
        else:
            live = LeadsLiveQuery.from_dict(_live)

        _own_key_vendor = d.pop("own_key_vendor", UNSET)
        own_key_vendor: LeadsPurchaseCreateOwnKeyVendor | Unset
        if isinstance(_own_key_vendor, Unset):
            own_key_vendor = UNSET
        else:
            own_key_vendor = LeadsPurchaseCreateOwnKeyVendor(_own_key_vendor)

        leads_purchase_create = cls(
            quantity=quantity,
            expected_total_minor=expected_total_minor,
            kind=kind,
            filters=filters,
            live=live,
            own_key_vendor=own_key_vendor,
        )

        leads_purchase_create.additional_properties = d
        return leads_purchase_create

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
