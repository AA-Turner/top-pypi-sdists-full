from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.xero_connection import XeroConnection


T = TypeVar("T", bound="MyXeroSyncRun")


@_attrs_define
class MyXeroSyncRun:
    """What one manual sync did.

    Attributes:
        pushed (int):
        failed (int):
        remaining (int): Still outstanding after this batch. ⛔ Reported so a client never infers "finished" from a short
            batch — some rows may have failed rather than completed.
        connection (XeroConnection | Unset): An organization's link to its own Xero. ⛔ `needs_reconnect` is a distinct
            state from `not_connected` on purpose — see `getMyXeroConnection`.
    """

    pushed: int
    failed: int
    remaining: int
    connection: XeroConnection | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pushed = self.pushed

        failed = self.failed

        remaining = self.remaining

        connection: dict[str, Any] | Unset = UNSET
        if not isinstance(self.connection, Unset):
            connection = self.connection.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pushed": pushed,
                "failed": failed,
                "remaining": remaining,
            }
        )
        if connection is not UNSET:
            field_dict["connection"] = connection

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.xero_connection import XeroConnection  # noqa: PLC0415

        d = dict(src_dict)
        pushed = d.pop("pushed")

        failed = d.pop("failed")

        remaining = d.pop("remaining")

        _connection = d.pop("connection", UNSET)
        connection: XeroConnection | Unset
        if isinstance(_connection, Unset):
            connection = UNSET
        else:
            connection = XeroConnection.from_dict(_connection)

        my_xero_sync_run = cls(
            pushed=pushed,
            failed=failed,
            remaining=remaining,
            connection=connection,
        )

        my_xero_sync_run.additional_properties = d
        return my_xero_sync_run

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
