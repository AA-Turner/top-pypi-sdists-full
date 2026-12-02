from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_staff_queue_key import AdminStaffQueueKey

T = TypeVar("T", bound="AdminStaffQueue")


@_attrs_define
class AdminStaffQueue:
    """
    Attributes:
        key (AdminStaffQueueKey):
        nav_id (str): The admin nav entry this count belongs on.
        label (str): Operator-facing English description (staff console).
        count (int):
        oldest (datetime.datetime | None): When the longest-waiting item started waiting; null when the queue is empty.
    """

    key: AdminStaffQueueKey
    nav_id: str
    label: str
    count: int
    oldest: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        nav_id = self.nav_id

        label = self.label

        count = self.count

        oldest: None | str
        if isinstance(self.oldest, datetime.datetime):
            oldest = self.oldest.isoformat()
        else:
            oldest = self.oldest

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "nav_id": nav_id,
                "label": label,
                "count": count,
                "oldest": oldest,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = AdminStaffQueueKey(d.pop("key"))

        nav_id = d.pop("nav_id")

        label = d.pop("label")

        count = d.pop("count")

        def _parse_oldest(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                oldest_type_0 = datetime.datetime.fromisoformat(data)

                return oldest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        oldest = _parse_oldest(d.pop("oldest"))

        admin_staff_queue = cls(
            key=key,
            nav_id=nav_id,
            label=label,
            count=count,
            oldest=oldest,
        )

        admin_staff_queue.additional_properties = d
        return admin_staff_queue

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
