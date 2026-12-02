from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminScannerBlock")


@_attrs_define
class AdminScannerBlock:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        address (str):  Example: 195.178.110.247.
        reason (str):  Example: 20 different scanner-probe paths in 5 min on one box.
        boxes (list[str]):
        hours (int):  Example: 24.
        created_at (datetime.datetime):
        until (datetime.datetime):
        by (str):  Example: auto.
        enforced (bool): Read back as held on at least one server, on both layers.
        enforced_boxes (list[str]):
        lifted_at (datetime.datetime | None | Unset):
    """

    id: UUID
    address: str
    reason: str
    boxes: list[str]
    hours: int
    created_at: datetime.datetime
    until: datetime.datetime
    by: str
    enforced: bool
    enforced_boxes: list[str]
    lifted_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        address = self.address

        reason = self.reason

        boxes = self.boxes

        hours = self.hours

        created_at = self.created_at.isoformat()

        until = self.until.isoformat()

        by = self.by

        enforced = self.enforced

        enforced_boxes = self.enforced_boxes

        lifted_at: None | str | Unset
        if isinstance(self.lifted_at, Unset):
            lifted_at = UNSET
        elif isinstance(self.lifted_at, datetime.datetime):
            lifted_at = self.lifted_at.isoformat()
        else:
            lifted_at = self.lifted_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "address": address,
                "reason": reason,
                "boxes": boxes,
                "hours": hours,
                "created_at": created_at,
                "until": until,
                "by": by,
                "enforced": enforced,
                "enforced_boxes": enforced_boxes,
            }
        )
        if lifted_at is not UNSET:
            field_dict["lifted_at"] = lifted_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        address = d.pop("address")

        reason = d.pop("reason")

        boxes = cast(list[str], d.pop("boxes"))

        hours = d.pop("hours")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        until = datetime.datetime.fromisoformat(d.pop("until"))

        by = d.pop("by")

        enforced = d.pop("enforced")

        enforced_boxes = cast(list[str], d.pop("enforced_boxes"))

        def _parse_lifted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                lifted_at_type_0 = datetime.datetime.fromisoformat(data)

                return lifted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        lifted_at = _parse_lifted_at(d.pop("lifted_at", UNSET))

        admin_scanner_block = cls(
            id=id,
            address=address,
            reason=reason,
            boxes=boxes,
            hours=hours,
            created_at=created_at,
            until=until,
            by=by,
            enforced=enforced,
            enforced_boxes=enforced_boxes,
            lifted_at=lifted_at,
        )

        admin_scanner_block.additional_properties = d
        return admin_scanner_block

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
