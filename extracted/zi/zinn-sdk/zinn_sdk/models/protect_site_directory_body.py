from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ProtectSiteDirectoryBody")


@_attrs_define
class ProtectSiteDirectoryBody:
    """
    Attributes:
        directory (str): The folder to protect, relative to the document root. It is normalised before it is compared
            with what the vendor holds, so what is protected is the folder the customer meant. Exactly `/` protects the
            WHOLE SITE: every page answers 401 without the credential, while `wp-cron.php` and `/.well-known/acme-
            challenge/` stay open so scheduled tasks and certificate renewals keep working. A blank value, `..` or `/a/..`
            (which only resolve to the root) is refused with 422. Example: /staging.
        username (str): The name a visitor types. No colon and no space, because this is written into an `.htpasswd`
            file where `:` is the field separator. Example: preview.
        password (str | Unset): Optional. Omitting it means *generate one for me*, which is the path that guarantees a
            strong value. Write-only: whatever is sent here appears in no response, no log line and no error body.
    """

    directory: str
    username: str
    password: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        directory = self.directory

        username = self.username

        password = self.password

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "directory": directory,
                "username": username,
            }
        )
        if password is not UNSET:
            field_dict["password"] = password

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        directory = d.pop("directory")

        username = d.pop("username")

        password = d.pop("password", UNSET)

        protect_site_directory_body = cls(
            directory=directory,
            username=username,
            password=password,
        )

        return protect_site_directory_body
