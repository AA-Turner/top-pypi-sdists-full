from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="DeleteSiteBody")


@_attrs_define
class DeleteSiteBody:
    """
    Attributes:
        confirm_domain (str): The site's primary domain, as the customer typed it. Read the value to prompt for from
            `SiteDeletion.primary_domain` rather than from a `Site` object already on screen: one value on both sides is
            what stops the instruction and the check drifting apart. Example: example.com.
    """

    confirm_domain: str

    def to_dict(self) -> dict[str, Any]:
        confirm_domain = self.confirm_domain

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "confirm_domain": confirm_domain,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirm_domain = d.pop("confirm_domain")

        delete_site_body = cls(
            confirm_domain=confirm_domain,
        )

        return delete_site_body
