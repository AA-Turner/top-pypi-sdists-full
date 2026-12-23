from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_release_status import ContainerReleaseStatus

if TYPE_CHECKING:
    from ..models.container_health_summary import ContainerHealthSummary


T = TypeVar("T", bound="DeployContainerResponse202")


@_attrs_define
class DeployContainerResponse202:
    """
    Attributes:
        number (int):
        image (str):
        status (ContainerReleaseStatus):
        detail (str):
        rollback_of (int | None):
        created_at (datetime.datetime):
        health (ContainerHealthSummary): The app's last health report in short: the worst level, the counts and the top
            three findings. The full report is getContainerHealth. Never scanned is `scanned: false` with `worst: unknown`,
            never shown as clean.
    """

    number: int
    image: str
    status: ContainerReleaseStatus
    detail: str
    rollback_of: int | None
    created_at: datetime.datetime
    health: ContainerHealthSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        number = self.number

        image = self.image

        status = self.status.value

        detail = self.detail

        rollback_of: int | None
        rollback_of = self.rollback_of

        created_at = self.created_at.isoformat()

        health = self.health.to_dict()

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
                "health": health,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_health_summary import ContainerHealthSummary  # noqa: PLC0415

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

        health = ContainerHealthSummary.from_dict(d.pop("health"))

        deploy_container_response_202 = cls(
            number=number,
            image=image,
            status=status,
            detail=detail,
            rollback_of=rollback_of,
            created_at=created_at,
            health=health,
        )

        deploy_container_response_202.additional_properties = d
        return deploy_container_response_202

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
