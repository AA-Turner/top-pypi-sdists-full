from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareLookupBodyItemsItem")


@_attrs_define
class PostLeadStoreShareLookupBodyItemsItem:
    """Exactly one of `email`, `email_hash`, `domain`, or `name` with `company`.

    Attributes:
        ref (str): The caller's id for the item; echoed back.
        email (str | Unset):
        email_hash (str | Unset):
        domain (str | Unset): A host or URL; reduced to its registrable domain.
        name (str | Unset): A full name of at least two words.
        company (str | Unset): The company's name or domain.
    """

    ref: str
    email: str | Unset = UNSET
    email_hash: str | Unset = UNSET
    domain: str | Unset = UNSET
    name: str | Unset = UNSET
    company: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        email = self.email

        email_hash = self.email_hash

        domain = self.domain

        name = self.name

        company = self.company

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
            }
        )
        if email is not UNSET:
            field_dict["email"] = email
        if email_hash is not UNSET:
            field_dict["email_hash"] = email_hash
        if domain is not UNSET:
            field_dict["domain"] = domain
        if name is not UNSET:
            field_dict["name"] = name
        if company is not UNSET:
            field_dict["company"] = company

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref = d.pop("ref")

        email = d.pop("email", UNSET)

        email_hash = d.pop("email_hash", UNSET)

        domain = d.pop("domain", UNSET)

        name = d.pop("name", UNSET)

        company = d.pop("company", UNSET)

        post_lead_store_share_lookup_body_items_item = cls(
            ref=ref,
            email=email,
            email_hash=email_hash,
            domain=domain,
            name=name,
            company=company,
        )

        post_lead_store_share_lookup_body_items_item.additional_properties = d
        return post_lead_store_share_lookup_body_items_item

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
