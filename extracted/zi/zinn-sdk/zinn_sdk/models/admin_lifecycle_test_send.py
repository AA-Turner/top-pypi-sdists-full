from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminLifecycleTestSend")


@_attrs_define
class AdminLifecycleTestSend:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        sequence (str):
        step (int):
        target (str):
        event_id (None | UUID):
        claimed_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    sequence: str
    step: int
    target: str
    event_id: None | UUID
    claimed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        sequence = self.sequence

        step = self.step

        target = self.target

        event_id: None | str
        if isinstance(self.event_id, UUID):
            event_id = str(self.event_id)
        else:
            event_id = self.event_id

        claimed_at = self.claimed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "sequence": sequence,
                "step": step,
                "target": target,
                "event_id": event_id,
                "claimed_at": claimed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        sequence = d.pop("sequence")

        step = d.pop("step")

        target = d.pop("target")

        def _parse_event_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                event_id_type_0 = UUID(data)

                return event_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        event_id = _parse_event_id(d.pop("event_id"))

        claimed_at = datetime.datetime.fromisoformat(d.pop("claimed_at"))

        admin_lifecycle_test_send = cls(
            id=id,
            org_id=org_id,
            sequence=sequence,
            step=step,
            target=target,
            event_id=event_id,
            claimed_at=claimed_at,
        )

        admin_lifecycle_test_send.additional_properties = d
        return admin_lifecycle_test_send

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
