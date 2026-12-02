from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_cart_item_create_kind import PublicCartItemCreateKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicCartItemCreate")


@_attrs_define
class PublicCartItemCreate:
    """
    Attributes:
        kind (PublicCartItemCreateKind):
        domain (str): The full FQDN (`acme.com`) or just the second-level label (`acme`) alongside `tld`. Both resolve
            to the same name; a sub-domain is rejected.
        tld (str):
        years (int):
        availability_token (str): The `token` from a search result **for this exact name**. Required — it is what proves
            the item came from a real search, so nothing that search declines to sell can be added by hand.
        privacy (bool | Unset):  Default: True.
    """

    kind: PublicCartItemCreateKind
    domain: str
    tld: str
    years: int
    availability_token: str
    privacy: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        domain = self.domain

        tld = self.tld

        years = self.years

        availability_token = self.availability_token

        privacy = self.privacy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "domain": domain,
                "tld": tld,
                "years": years,
                "availability_token": availability_token,
            }
        )
        if privacy is not UNSET:
            field_dict["privacy"] = privacy

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = PublicCartItemCreateKind(d.pop("kind"))

        domain = d.pop("domain")

        tld = d.pop("tld")

        years = d.pop("years")

        availability_token = d.pop("availability_token")

        privacy = d.pop("privacy", UNSET)

        public_cart_item_create = cls(
            kind=kind,
            domain=domain,
            tld=tld,
            years=years,
            availability_token=availability_token,
            privacy=privacy,
        )

        public_cart_item_create.additional_properties = d
        return public_cart_item_create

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
