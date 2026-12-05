from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCloneRequest")


@_attrs_define
class SiteCloneRequest:
    """Send exactly one of `primary_domain` or `temporary_domain: true` (P2c-089). Both or neither is a 422.

    Attributes:
        primary_domain (str | Unset): The new site's domain. It must not be in use by any site.
        temporary_domain (bool | Unset): `true` puts the copy on a free preview address (`t-<12 hex>.<preview domain>`),
            the same address `POST /v1/sites` mints with `temporary_domain`. It is served by our existing wildcard: no per-
            site DNS record is created, and none is left behind when the copy is deleted. A domain can be attached later.
            Default: False.
        name (str | Unset): A name for the new site in your site list. Defaults to the domain.
    """

    primary_domain: str | Unset = UNSET
    temporary_domain: bool | Unset = False
    name: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        primary_domain = self.primary_domain

        temporary_domain = self.temporary_domain

        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if primary_domain is not UNSET:
            field_dict["primary_domain"] = primary_domain
        if temporary_domain is not UNSET:
            field_dict["temporary_domain"] = temporary_domain
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        primary_domain = d.pop("primary_domain", UNSET)

        temporary_domain = d.pop("temporary_domain", UNSET)

        name = d.pop("name", UNSET)

        site_clone_request = cls(
            primary_domain=primary_domain,
            temporary_domain=temporary_domain,
            name=name,
        )

        return site_clone_request
