from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Registrant")


@_attrs_define
class Registrant:
    """Who a domain is registered to — the ICANN registrant. Validated as a registrar would: every field except `org_name`
    and `state` is required, `country` is ISO 3166-1 alpha-2, and `phone` must be international with its country code.

        Attributes:
            first (str):
            last (str):
            email (str):
            phone (str): International form with the country code (`+44 20 7946 0000`, `0044…` also accepted), or the
                national form (`020 7946 0000`) when it is a valid number in the registrant's own `country`. Stored and returned
                as EPP `+CC.NUMBER` (`+44.2079460000`). Example: +44.2079460000.
            street (list[str]):
            city (str):
            postcode (str):
            country (str):  Example: GB.
            org_name (str | Unset):
            state (str | Unset): May be blank — most of the world has no state.
    """

    first: str
    last: str
    email: str
    phone: str
    street: list[str]
    city: str
    postcode: str
    country: str
    org_name: str | Unset = UNSET
    state: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        first = self.first

        last = self.last

        email = self.email

        phone = self.phone

        street = self.street

        city = self.city

        postcode = self.postcode

        country = self.country

        org_name = self.org_name

        state = self.state

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "first": first,
                "last": last,
                "email": email,
                "phone": phone,
                "street": street,
                "city": city,
                "postcode": postcode,
                "country": country,
            }
        )
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if state is not UNSET:
            field_dict["state"] = state

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        first = d.pop("first")

        last = d.pop("last")

        email = d.pop("email")

        phone = d.pop("phone")

        street = cast(list[str], d.pop("street"))

        city = d.pop("city")

        postcode = d.pop("postcode")

        country = d.pop("country")

        org_name = d.pop("org_name", UNSET)

        state = d.pop("state", UNSET)

        registrant = cls(
            first=first,
            last=last,
            email=email,
            phone=phone,
            street=street,
            city=city,
            postcode=postcode,
            country=country,
            org_name=org_name,
            state=state,
        )

        registrant.additional_properties = d
        return registrant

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
