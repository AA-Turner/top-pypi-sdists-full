from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.offsite_copy_kind import OffsiteCopyKind
from ..models.offsite_copy_status import OffsiteCopyStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="OffsiteCopy")


@_attrs_define
class OffsiteCopy:
    """
    Attributes:
        id (UUID):
        backup_id (UUID):
        destination_id (UUID):
        taken_at (datetime.datetime):
        kind (OffsiteCopyKind):
        status (OffsiteCopyStatus):
        size_bytes (int):
        attempts (int):
        restorable (bool):
        stored_at (datetime.datetime | None | Unset):
        object_key (str | Unset): Where the ciphertext is at the destination.
        error_code (str | Unset):
    """

    id: UUID
    backup_id: UUID
    destination_id: UUID
    taken_at: datetime.datetime
    kind: OffsiteCopyKind
    status: OffsiteCopyStatus
    size_bytes: int
    attempts: int
    restorable: bool
    stored_at: datetime.datetime | None | Unset = UNSET
    object_key: str | Unset = UNSET
    error_code: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        backup_id = str(self.backup_id)

        destination_id = str(self.destination_id)

        taken_at = self.taken_at.isoformat()

        kind = self.kind.value

        status = self.status.value

        size_bytes = self.size_bytes

        attempts = self.attempts

        restorable = self.restorable

        stored_at: None | str | Unset
        if isinstance(self.stored_at, Unset):
            stored_at = UNSET
        elif isinstance(self.stored_at, datetime.datetime):
            stored_at = self.stored_at.isoformat()
        else:
            stored_at = self.stored_at

        object_key = self.object_key

        error_code = self.error_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "backup_id": backup_id,
                "destination_id": destination_id,
                "taken_at": taken_at,
                "kind": kind,
                "status": status,
                "size_bytes": size_bytes,
                "attempts": attempts,
                "restorable": restorable,
            }
        )
        if stored_at is not UNSET:
            field_dict["stored_at"] = stored_at
        if object_key is not UNSET:
            field_dict["object_key"] = object_key
        if error_code is not UNSET:
            field_dict["error_code"] = error_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        backup_id = UUID(d.pop("backup_id"))

        destination_id = UUID(d.pop("destination_id"))

        taken_at = datetime.datetime.fromisoformat(d.pop("taken_at"))

        kind = OffsiteCopyKind(d.pop("kind"))

        status = OffsiteCopyStatus(d.pop("status"))

        size_bytes = d.pop("size_bytes")

        attempts = d.pop("attempts")

        restorable = d.pop("restorable")

        def _parse_stored_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                stored_at_type_0 = datetime.datetime.fromisoformat(data)

                return stored_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        stored_at = _parse_stored_at(d.pop("stored_at", UNSET))

        object_key = d.pop("object_key", UNSET)

        error_code = d.pop("error_code", UNSET)

        offsite_copy = cls(
            id=id,
            backup_id=backup_id,
            destination_id=destination_id,
            taken_at=taken_at,
            kind=kind,
            status=status,
            size_bytes=size_bytes,
            attempts=attempts,
            restorable=restorable,
            stored_at=stored_at,
            object_key=object_key,
            error_code=error_code,
        )

        offsite_copy.additional_properties = d
        return offsite_copy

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
