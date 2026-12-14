from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_release_status import ContainerReleaseStatus

T = TypeVar("T", bound="ContainerRelease")


@_attrs_define
class ContainerRelease:
    """
    Attributes:
        number (int):
        image (str):
        status (ContainerReleaseStatus):
        detail (str):
        rollback_of (int | None):
        created_at (datetime.datetime):
    """

    number: int
    image: str
    status: ContainerReleaseStatus
    detail: str
    rollback_of: int | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        number = self.number

        image = self.image

        status = self.status.value

        detail = self.detail

        rollback_of: int | None
        rollback_of = self.rollback_of

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "number": number,
                "image": image,
                "status": status,
                "detail": detail,
                "rollback_of": rollback_of,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        number = d.pop("number")

        image = d.pop("image")

        status = ContainerReleaseStatus(d.pop("status"))

        detail = d.pop("detail")

        def _parse_rollback_of(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        rollback_of = _parse_rollback_of(d.pop("rollback_of"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        container_release = cls(
            number=number,
            image=image,
            status=status,
            detail=detail,
            rollback_of=rollback_of,
            created_at=created_at,
        )

        container_release.additional_properties = d
        return container_release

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
