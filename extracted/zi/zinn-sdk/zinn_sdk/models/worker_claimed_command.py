from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.worker_claimed_command_payload import WorkerClaimedCommandPayload


T = TypeVar("T", bound="WorkerClaimedCommand")


@_attrs_define
class WorkerClaimedCommand:
    """
    Attributes:
        id (UUID | Unset):
        action (str | Unset):
        payload (WorkerClaimedCommandPayload | Unset):
    """

    id: UUID | Unset = UNSET
    action: str | Unset = UNSET
    payload: WorkerClaimedCommandPayload | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        action = self.action

        payload: dict[str, Any] | Unset = UNSET
        if not isinstance(self.payload, Unset):
            payload = self.payload.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if action is not UNSET:
            field_dict["action"] = action
        if payload is not UNSET:
            field_dict["payload"] = payload

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.worker_claimed_command_payload import WorkerClaimedCommandPayload  # noqa: PLC0415

        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        action = d.pop("action", UNSET)

        _payload = d.pop("payload", UNSET)
        payload: WorkerClaimedCommandPayload | Unset
        if isinstance(_payload, Unset):
            payload = UNSET
        else:
            payload = WorkerClaimedCommandPayload.from_dict(_payload)

        worker_claimed_command = cls(
            id=id,
            action=action,
            payload=payload,
        )

        worker_claimed_command.additional_properties = d
        return worker_claimed_command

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
