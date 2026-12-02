from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteHotlinkProtectionBody")


@_attrs_define
class SetSiteHotlinkProtectionBody:
    """
    Attributes:
        allow_direct (bool): Whether a request with no referrer — somebody opening the file's URL directly, and every
            search-engine image crawler — is allowed through. Example: True.
        allowed_hostnames (list[str]): The sites permitted to embed these files. The customer's own domain is included
            by the vendor; list the others. Example: ['cdn.example.com'].
        extensions (list[str]): The file extensions the rule covers, without a leading dot. An empty array means the
            rule covers nothing and is therefore off. Example: ['jpg', 'png', 'webp'].
        redirect_url (str | Unset): Where a refused request is sent instead. Empty means the request is refused outright
            rather than redirected.
    """

    allow_direct: bool
    allowed_hostnames: list[str]
    extensions: list[str]
    redirect_url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        allow_direct = self.allow_direct

        allowed_hostnames = self.allowed_hostnames

        extensions = self.extensions

        redirect_url = self.redirect_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "allow_direct": allow_direct,
                "allowed_hostnames": allowed_hostnames,
                "extensions": extensions,
            }
        )
        if redirect_url is not UNSET:
            field_dict["redirect_url"] = redirect_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allow_direct = d.pop("allow_direct")

        allowed_hostnames = cast(list[str], d.pop("allowed_hostnames"))

        extensions = cast(list[str], d.pop("extensions"))

        redirect_url = d.pop("redirect_url", UNSET)

        set_site_hotlink_protection_body = cls(
            allow_direct=allow_direct,
            allowed_hostnames=allowed_hostnames,
            extensions=extensions,
            redirect_url=redirect_url,
        )

        return set_site_hotlink_protection_body
