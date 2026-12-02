from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_offer_order_status import SeoOfferOrderStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_offer_order_context import SeoOfferOrderContext


T = TypeVar("T", bound="SeoOfferOrder")


@_attrs_define
class SeoOfferOrder:
    """
    Attributes:
        id (UUID):
        offer (str): The offer it was ordered under: a `SeoOfferKey`, or on an order placed before 2026-11-29 an offer
            no longer sold (`content`, `indexing`).
        ledger (str):
        product (str):
        kind (str):
        label (str):
        context (SeoOfferOrderContext):
        url (str): Where the order continues — opened in a new tab.
        status (SeoOfferOrderStatus):
        watched (bool):
        created_at (datetime.datetime):
        total_minor (int | None | Unset):
        tax_minor (int | None | Unset):
        currency (str | Unset):
        order_id (UUID | Unset):
        sale_id (UUID | Unset):
        placement_url (str | Unset):
    """

    id: UUID
    offer: str
    ledger: str
    product: str
    kind: str
    label: str
    context: SeoOfferOrderContext
    url: str
    status: SeoOfferOrderStatus
    watched: bool
    created_at: datetime.datetime
    total_minor: int | None | Unset = UNSET
    tax_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    order_id: UUID | Unset = UNSET
    sale_id: UUID | Unset = UNSET
    placement_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        offer = self.offer

        ledger = self.ledger

        product = self.product

        kind = self.kind

        label = self.label

        context = self.context.to_dict()

        url = self.url

        status = self.status.value

        watched = self.watched

        created_at = self.created_at.isoformat()

        total_minor: int | None | Unset
        if isinstance(self.total_minor, Unset):
            total_minor = UNSET
        else:
            total_minor = self.total_minor

        tax_minor: int | None | Unset
        if isinstance(self.tax_minor, Unset):
            tax_minor = UNSET
        else:
            tax_minor = self.tax_minor

        currency = self.currency

        order_id: str | Unset = UNSET
        if not isinstance(self.order_id, Unset):
            order_id = str(self.order_id)

        sale_id: str | Unset = UNSET
        if not isinstance(self.sale_id, Unset):
            sale_id = str(self.sale_id)

        placement_url = self.placement_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "offer": offer,
                "ledger": ledger,
                "product": product,
                "kind": kind,
                "label": label,
                "context": context,
                "url": url,
                "status": status,
                "watched": watched,
                "created_at": created_at,
            }
        )
        if total_minor is not UNSET:
            field_dict["total_minor"] = total_minor
        if tax_minor is not UNSET:
            field_dict["tax_minor"] = tax_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if order_id is not UNSET:
            field_dict["order_id"] = order_id
        if sale_id is not UNSET:
            field_dict["sale_id"] = sale_id
        if placement_url is not UNSET:
            field_dict["placement_url"] = placement_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_order_context import SeoOfferOrderContext  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        offer = d.pop("offer")

        ledger = d.pop("ledger")

        product = d.pop("product")

        kind = d.pop("kind")

        label = d.pop("label")

        context = SeoOfferOrderContext.from_dict(d.pop("context"))

        url = d.pop("url")

        status = SeoOfferOrderStatus(d.pop("status"))

        watched = d.pop("watched")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_total_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        total_minor = _parse_total_minor(d.pop("total_minor", UNSET))

        def _parse_tax_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        tax_minor = _parse_tax_minor(d.pop("tax_minor", UNSET))

        currency = d.pop("currency", UNSET)

        _order_id = d.pop("order_id", UNSET)
        order_id: UUID | Unset
        if isinstance(_order_id, Unset):
            order_id = UNSET
        else:
            order_id = UUID(_order_id)

        _sale_id = d.pop("sale_id", UNSET)
        sale_id: UUID | Unset
        if isinstance(_sale_id, Unset):
            sale_id = UNSET
        else:
            sale_id = UUID(_sale_id)

        placement_url = d.pop("placement_url", UNSET)

        seo_offer_order = cls(
            id=id,
            offer=offer,
            ledger=ledger,
            product=product,
            kind=kind,
            label=label,
            context=context,
            url=url,
            status=status,
            watched=watched,
            created_at=created_at,
            total_minor=total_minor,
            tax_minor=tax_minor,
            currency=currency,
            order_id=order_id,
            sale_id=sale_id,
            placement_url=placement_url,
        )

        seo_offer_order.additional_properties = d
        return seo_offer_order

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
