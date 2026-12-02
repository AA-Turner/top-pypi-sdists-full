from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_business_live_item_kind import AdminBusinessLiveItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminBusinessLiveItem")


@_attrs_define
class AdminBusinessLiveItem:
    """
    Attributes:
        id (str): Stable per event (`ev:`, `act:`, `pc:`, `ck:` prefixes).
        kind (AdminBusinessLiveItemKind):
        at (datetime.datetime):
        customer (str):
        product (str):
        ref (str): Order number, ticket subject or the site a click came from.
        channel (str): Acquisition channel key (e.g. google_ads), or empty.
        campaign (str):
        country (str): ISO 3166-1 alpha-2, or empty.
        org_id (None | Unset | UUID):
        amount_minor (int | None | Unset):
        currency (None | str | Unset):
    """

    id: str
    kind: AdminBusinessLiveItemKind
    at: datetime.datetime
    customer: str
    product: str
    ref: str
    channel: str
    campaign: str
    country: str
    org_id: None | Unset | UUID = UNSET
    amount_minor: int | None | Unset = UNSET
    currency: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        kind = self.kind.value

        at = self.at.isoformat()

        customer = self.customer

        product = self.product

        ref = self.ref

        channel = self.channel

        campaign = self.campaign

        country = self.country

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        amount_minor: int | None | Unset
        if isinstance(self.amount_minor, Unset):
            amount_minor = UNSET
        else:
            amount_minor = self.amount_minor

        currency: None | str | Unset
        if isinstance(self.currency, Unset):
            currency = UNSET
        else:
            currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "at": at,
                "customer": customer,
                "product": product,
                "ref": ref,
                "channel": channel,
                "campaign": campaign,
                "country": country,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        kind = AdminBusinessLiveItemKind(d.pop("kind"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        customer = d.pop("customer")

        product = d.pop("product")

        ref = d.pop("ref")

        channel = d.pop("channel")

        campaign = d.pop("campaign")

        country = d.pop("country")

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        def _parse_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor", UNSET))

        def _parse_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        currency = _parse_currency(d.pop("currency", UNSET))

        admin_business_live_item = cls(
            id=id,
            kind=kind,
            at=at,
            customer=customer,
            product=product,
            ref=ref,
            channel=channel,
            campaign=campaign,
            country=country,
            org_id=org_id,
            amount_minor=amount_minor,
            currency=currency,
        )

        admin_business_live_item.additional_properties = d
        return admin_business_live_item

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
