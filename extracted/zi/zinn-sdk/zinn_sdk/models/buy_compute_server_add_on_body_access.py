from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="BuyComputeServerAddOnBodyAccess")


@_attrs_define
class BuyComputeServerAddOnBodyAccess:
    """One-time root access to the machine, required for any add-on whose `applies_at` is `running` or `running_reboot` and
    ignored for the rest.

    ⛔⛔ **Write-only. Never echoed in a response, never logged, never recorded in an audit entry.** It is stored in Vault
    under a path scoped to this assignment and destroyed the moment the install reaches a terminal state. Supply
    `private_key` **or** `password`, or send `{}` (P3-041, "sign in for me"): with the organisation's web terminal on,
    we sign in with its key as the machine's own account (sudo) and store no secret; with it off, `{}` is refused 422
    before anything is stored or charged.

        Attributes:
            private_key (str | Unset): PEM private key. Preferred — the customer can revoke it.
            private_key_passphrase (str | Unset):
            password (str | Unset): Root password. Accepted because much of this range is handed over with keys the customer
                holds and some have only ever set a password.
            username (str | Unset): Defaults to `root`. Carried so a machine whose root login is disabled can be reached
                through a sudo-capable account.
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

        buy_compute_server_add_on_body_access = cls(
            private_key=private_key,
            private_key_passphrase=private_key_passphrase,
            password=password,
            username=username,
        )

        return buy_compute_server_add_on_body_access
