from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteFtpUser")


@_attrs_define
class SiteFtpUser:
    """One FTP account on a site's hosting package. It carries **no password and no way to obtain one**: the vendor will
    hand back the primary account's live credentials in cleartext, and this platform deliberately never asks.

        Attributes:
            id (str): The account's identifier at the vendor, used to delete it. Example: 8471.
            username (str): The name that signs in. The vendor namespaces it per package on some package types, so this —
                not what was requested — is what the client shows. Example: example-deploy.
            path (str): The directory the account is confined to, relative to the package root. `/` is the whole site.
                Example: /public_html.
            enabled (bool): Whether the account may currently sign in.
            is_primary (bool): Whether this is the package's own built-in account. It is listed so the customer can see it
                exists, and it can never be deleted here — removing it takes the package's own access with it and nothing the
                customer can do restores it.
    """

    id: str
    username: str
    path: str
    enabled: bool
    is_primary: bool

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        username = self.username

        path = self.path

        enabled = self.enabled

        is_primary = self.is_primary

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "username": username,
                "path": path,
                "enabled": enabled,
                "is_primary": is_primary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        username = d.pop("username")

        path = d.pop("path")

        enabled = d.pop("enabled")

        is_primary = d.pop("is_primary")

        site_ftp_user = cls(
            id=id,
            username=username,
            path=path,
            enabled=enabled,
            is_primary=is_primary,
        )

        return site_ftp_user
