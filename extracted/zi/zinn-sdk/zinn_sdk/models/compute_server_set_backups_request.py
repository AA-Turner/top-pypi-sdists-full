from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerSetBackupsRequest")


@_attrs_define
class ComputeServerSetBackupsRequest:
    """⛔⛔ **Chargeable in one direction and destructive in the other.** Enabling automatic backups costs a percentage of
    the machine's price for as long as it is on; disabling **deletes the existing restore points** at the provider,
    irreversibly. Both belong behind a confirmation that says which.

        Attributes:
            enabled (bool): Whether automatic backups should run.
    """

    enabled: bool

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        compute_server_set_backups_request = cls(
            enabled=enabled,
        )

        return compute_server_set_backups_request
