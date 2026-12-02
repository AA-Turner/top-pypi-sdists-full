from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DomainEmailRoutingAddress")


@_attrs_define
class DomainEmailRoutingAddress:
    """A destination a rule may forward to. **Account-scoped at the provider**, so one address book serves every domain on
    the account.

        Attributes:
            address_id (str):
            email (str):
            verified (bool): A fact about the **recipient's** action, never ours: the provider emails a verification link
                and will not deliver until it is clicked. Example: False.
            created (str):
    """

    address_id: str
    email: str
    verified: bool
    created: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        address_id = self.address_id

        email = self.email

        verified = self.verified

        created = self.created

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "address_id": address_id,
                "email": email,
                "verified": verified,
                "created": created,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        address_id = d.pop("address_id")

        email = d.pop("email")

        verified = d.pop("verified")

        created = d.pop("created")

        domain_email_routing_address = cls(
            address_id=address_id,
            email=email,
            verified=verified,
            created=created,
        )

        domain_email_routing_address.additional_properties = d
        return domain_email_routing_address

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
