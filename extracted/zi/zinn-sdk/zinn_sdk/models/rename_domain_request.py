from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RenameDomainRequest")


@_attrs_define
class RenameDomainRequest:
    """
    Attributes:
        new_domain (str): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a real top-
            level domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also accepted).
            Example: acme.example.com.
        keep_old_as_alias (bool | Unset): Keep serving the old domain as an alias of the site after the flip. Left out,
            the old domain is kept; send `false` to stop it serving the site and remove the DNS and CDN zones we made for
            it. Forced true when the old and new names share one registrable zone (`example.com` to `www.example.com`, or
            two names under one zone): dropping the old name there would tear down the zone the site has just moved into.
            Default: True.
    """

    new_domain: str
    keep_old_as_alias: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        new_domain = self.new_domain

        keep_old_as_alias = self.keep_old_as_alias

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "new_domain": new_domain,
            }
        )
        if keep_old_as_alias is not UNSET:
            field_dict["keep_old_as_alias"] = keep_old_as_alias

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        new_domain = d.pop("new_domain")

        keep_old_as_alias = d.pop("keep_old_as_alias", UNSET)

        rename_domain_request = cls(
            new_domain=new_domain,
            keep_old_as_alias=keep_old_as_alias,
        )

        rename_domain_request.additional_properties = d
        return rename_domain_request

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
