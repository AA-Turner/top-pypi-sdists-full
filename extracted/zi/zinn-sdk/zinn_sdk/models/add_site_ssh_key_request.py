from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AddSiteSshKeyRequest")


@_attrs_define
class AddSiteSshKeyRequest:
    """⛔ Shape only. What makes a public key valid is checked in the engine, deliberately: those rules are facts about what
    OpenSSH and the vendor accept, they must hold for a management command as well as for this endpoint, and the
    sentence a customer reads must be the same whichever door they came through — including the one that says *"that is
    your private key"*.

        Attributes:
            handle (str): What to file the key under. Constrained to `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`; anything else is
                refused with our wording rather than the vendor's. Example: laptop-2026.
            key (str): The public key line, as OpenSSH writes it.
    """

    handle: str
    key: str

    def to_dict(self) -> dict[str, Any]:
        handle = self.handle

        key = self.key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "handle": handle,
                "key": key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        handle = d.pop("handle")

        key = d.pop("key")

        add_site_ssh_key_request = cls(
            handle=handle,
            key=key,
        )

        return add_site_ssh_key_request
