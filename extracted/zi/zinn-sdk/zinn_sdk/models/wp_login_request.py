from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WpLoginRequest")


@_attrs_define
class WpLoginRequest:
    """Optional body for the one-click WordPress login mint.

    Attributes:
        wp_username (str | Unset): The WordPress user to sign in as. Omit or leave blank for the site's primary
            administrator (the plugin resolves it). Default: ''.
        blog_id (int | Unset): On a WordPress multisite network, the sub-site whose admin to open (its id from
            listSiteWordPressNetworkSites). Omit or 1 for the main site. A sub-site whose address is not the site's own
            domain, a subdomain of it or a domain attached to the site answers 404. A sub-site login network-activates the
            one-click login plugin if it is active on the main site only, and, when wp_username is empty, signs in as the
            network's super admin (a sub-site rarely has an administrator of its own). Default: 1.
    """

    wp_username: str | Unset = ""
    blog_id: int | Unset = 1
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wp_username = self.wp_username

        blog_id = self.blog_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if wp_username is not UNSET:
            field_dict["wp_username"] = wp_username
        if blog_id is not UNSET:
            field_dict["blog_id"] = blog_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        wp_username = d.pop("wp_username", UNSET)

        blog_id = d.pop("blog_id", UNSET)

        wp_login_request = cls(
            wp_username=wp_username,
            blog_id=blog_id,
        )

        wp_login_request.additional_properties = d
        return wp_login_request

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
