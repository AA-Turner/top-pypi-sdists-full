from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LocalBusiness")


@_attrs_define
class LocalBusiness:
    """
    Attributes:
        cid (str): Google's own id for the place — the only handle that tells branches apart.
        name (str):
        domain (str | Unset):
        address (str | Unset):
        category (str | Unset):
    """

    cid: str
    name: str
    domain: str | Unset = UNSET
    address: str | Unset = UNSET
    category: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cid = self.cid

        name = self.name

        domain = self.domain

        address = self.address

        category = self.category

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cid": cid,
                "name": name,
            }
        )
        if domain is not UNSET:
            field_dict["domain"] = domain
        if address is not UNSET:
            field_dict["address"] = address
        if category is not UNSET:
            field_dict["category"] = category

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cid = d.pop("cid")

        name = d.pop("name")

        domain = d.pop("domain", UNSET)

        address = d.pop("address", UNSET)

        category = d.pop("category", UNSET)

        local_business = cls(
            cid=cid,
            name=name,
            domain=domain,
            address=address,
            category=category,
        )

        local_business.additional_properties = d
        return local_business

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
