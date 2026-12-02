from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCloneRequest")


@_attrs_define
class SiteCloneRequest:
    """
    Attributes:
        primary_domain (str): The new site's domain. It must not be in use by any site.
        name (str | Unset): A name for the new site in your site list. Defaults to the domain.
    """

    primary_domain: str
    name: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        primary_domain = self.primary_domain

        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "primary_domain": primary_domain,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        primary_domain = d.pop("primary_domain")

        name = d.pop("name", UNSET)

        site_clone_request = cls(
            primary_domain=primary_domain,
            name=name,
        )

        return site_clone_request
