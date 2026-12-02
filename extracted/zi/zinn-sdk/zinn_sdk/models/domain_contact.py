from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainContact")


@_attrs_define
class DomainContact:
    """An ICANN registrant contact. Every field is required on write — a registrant change is one record, not a set of
    independently patchable fields.

        Attributes:
            first (str):
            last (str):
            email (str):
            phone (str): E.164-ish. Validated permissively on purpose — the registry is the authority on what it accepts,
                and a client-side rule that refused a legitimate international number would be a bug a customer cannot work
                around.
            street (list[str]):
            city (str):
            postcode (str):
            country (str):
            org_name (str | Unset):
            state (str | Unset): May be blank — most of the world has no state. The Cloudflare adapter substitutes the city
                where its API demands one.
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

        domain_contact = cls(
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

        domain_contact.additional_properties = d
        return domain_contact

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
