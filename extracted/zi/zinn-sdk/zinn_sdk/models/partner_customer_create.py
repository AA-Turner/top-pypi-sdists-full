from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_customer_create_attribution import PartnerCustomerCreateAttribution


T = TypeVar("T", bound="PartnerCustomerCreate")


@_attrs_define
class PartnerCustomerCreate:
    """
    Attributes:
        external_id (str): Your own id for the customer.
        email (str):
        name (str | Unset):
        country (str | Unset): ISO 3166-1 alpha-2. Used for tax determination and on the invoice. On a re-POST for a
            customer already linked, it fills a country we do not yet hold and is otherwise ignored (a held country is never
            overwritten; the fill is audited).
        currency (str | Unset):  Default: 'USD'.
        attribution (PartnerCustomerCreateAttribution | Unset): Optional. Where YOU say this customer came from — your
            own first-party attribution: `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, `gclid`,
            `gbraid`, `wbraid`, `fbclid`, `ttclid`, `msclkid`, `twclid`, `ref`, `referrer_host`, `landing_page` (host +
            path). Unknown keys are dropped. Recorded once, as the first touch of an organization this call creates; it
            never replaces a source we already hold.
    """

    external_id: str
    email: str
    name: str | Unset = UNSET
    country: str | Unset = UNSET
    currency: str | Unset = "USD"
    attribution: PartnerCustomerCreateAttribution | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        external_id = self.external_id

        email = self.email

        name = self.name

        country = self.country

        currency = self.currency

        attribution: dict[str, Any] | Unset = UNSET
        if not isinstance(self.attribution, Unset):
            attribution = self.attribution.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "external_id": external_id,
                "email": email,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if country is not UNSET:
            field_dict["country"] = country
        if currency is not UNSET:
            field_dict["currency"] = currency
        if attribution is not UNSET:
            field_dict["attribution"] = attribution

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_customer_create_attribution import PartnerCustomerCreateAttribution  # noqa: PLC0415

        d = dict(src_dict)
        external_id = d.pop("external_id")

        email = d.pop("email")

        name = d.pop("name", UNSET)

        country = d.pop("country", UNSET)

        currency = d.pop("currency", UNSET)

        _attribution = d.pop("attribution", UNSET)
        attribution: PartnerCustomerCreateAttribution | Unset
        if isinstance(_attribution, Unset):
            attribution = UNSET
        else:
            attribution = PartnerCustomerCreateAttribution.from_dict(_attribution)

        partner_customer_create = cls(
            external_id=external_id,
            email=email,
            name=name,
            country=country,
            currency=currency,
            attribution=attribution,
        )

        partner_customer_create.additional_properties = d
        return partner_customer_create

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
