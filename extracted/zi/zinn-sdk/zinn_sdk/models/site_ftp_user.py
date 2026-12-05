from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_ftp_user_key import SiteFtpUserKey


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
            keys (list[SiteFtpUserKey] | Unset): The keys this login opens with, the switch-on key first. Empty on a plan
                whose SSH access carries SFTP (those keys are listed under SSH keys) and on vendor packages. Never the key
                material.
            allowed_from (list[str] | Unset): The IP addresses or CIDR ranges this login's keys may connect from
                (`setSiteFtpUserAllowlist`). Empty means any address.
    """

    id: str
    username: str
    path: str
    enabled: bool
    is_primary: bool
    keys: list[SiteFtpUserKey] | Unset = UNSET
    allowed_from: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        username = self.username

        path = self.path

        enabled = self.enabled

        is_primary = self.is_primary

        keys: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.keys, Unset):
            keys = []
            for keys_item_data in self.keys:
                keys_item = keys_item_data.to_dict()
                keys.append(keys_item)

        allowed_from: list[str] | Unset = UNSET
        if not isinstance(self.allowed_from, Unset):
            allowed_from = self.allowed_from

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
        if keys is not UNSET:
            field_dict["keys"] = keys
        if allowed_from is not UNSET:
            field_dict["allowed_from"] = allowed_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_ftp_user_key import SiteFtpUserKey  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        username = d.pop("username")

        path = d.pop("path")

        enabled = d.pop("enabled")

        is_primary = d.pop("is_primary")

        _keys = d.pop("keys", UNSET)
        keys: list[SiteFtpUserKey] | Unset = UNSET
        if _keys is not UNSET:
            keys = []
            for keys_item_data in _keys:
                keys_item = SiteFtpUserKey.from_dict(keys_item_data)

                keys.append(keys_item)

        allowed_from = cast(list[str], d.pop("allowed_from", UNSET))

        site_ftp_user = cls(
            id=id,
            username=username,
            path=path,
            enabled=enabled,
            is_primary=is_primary,
            keys=keys,
            allowed_from=allowed_from,
        )

        return site_ftp_user
