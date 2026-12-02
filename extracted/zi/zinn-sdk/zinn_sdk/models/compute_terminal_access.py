from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTerminalAccess")


@_attrs_define
class ComputeTerminalAccess:
    """
    Attributes:
        enabled (bool):
        public_key (str): The one line to add to `authorized_keys` on a machine built before the terminal was turned on.
            Public by definition — not a secret. `""` when the terminal was never on.
        fingerprint (str):
    """

    enabled: bool
    public_key: str
    fingerprint: str

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        public_key = self.public_key

        fingerprint = self.fingerprint

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
                "public_key": public_key,
                "fingerprint": fingerprint,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        public_key = d.pop("public_key")

        fingerprint = d.pop("fingerprint")

        compute_terminal_access = cls(
            enabled=enabled,
            public_key=public_key,
            fingerprint=fingerprint,
        )

        return compute_terminal_access
