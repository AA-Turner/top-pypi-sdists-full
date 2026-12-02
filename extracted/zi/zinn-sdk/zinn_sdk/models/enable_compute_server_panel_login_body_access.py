from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="EnableComputeServerPanelLoginBodyAccess")


@_attrs_define
class EnableComputeServerPanelLoginBodyAccess:
    """One-time access to the machine, as for an add-on install on a running machine. ⛔⛔ Write-only. Supply `private_key`
    **or** `password`.

        Attributes:
            private_key (str | Unset):
            private_key_passphrase (str | Unset):
            password (str | Unset):
            username (str | Unset): Defaults to the machine's own sign-in account, else `root`.
    """

    private_key: str | Unset = UNSET
    private_key_passphrase: str | Unset = UNSET
    password: str | Unset = UNSET
    username: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        private_key = self.private_key

        private_key_passphrase = self.private_key_passphrase

        password = self.password

        username = self.username

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if private_key is not UNSET:
            field_dict["private_key"] = private_key
        if private_key_passphrase is not UNSET:
            field_dict["private_key_passphrase"] = private_key_passphrase
        if password is not UNSET:
            field_dict["password"] = password
        if username is not UNSET:
            field_dict["username"] = username

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        private_key = d.pop("private_key", UNSET)

        private_key_passphrase = d.pop("private_key_passphrase", UNSET)

        password = d.pop("password", UNSET)

        username = d.pop("username", UNSET)

        enable_compute_server_panel_login_body_access = cls(
            private_key=private_key,
            private_key_passphrase=private_key_passphrase,
            password=password,
            username=username,
        )

        return enable_compute_server_panel_login_body_access
