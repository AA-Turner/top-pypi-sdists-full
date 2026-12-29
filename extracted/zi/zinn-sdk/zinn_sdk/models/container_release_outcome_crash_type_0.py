from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_release_outcome_crash_type_0_kind import ContainerReleaseOutcomeCrashType0Kind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerReleaseOutcomeCrashType0")


@_attrs_define
class ContainerReleaseOutcomeCrashType0:
    """How the app's process ended, or why it is not up yet.

    Attributes:
        kind (ContainerReleaseOutcomeCrashType0Kind):
        exit_code (int | None):
        reason (str):
        limit_mb (int | Unset): Set when the app went over its own memory limit.
    """

    kind: ContainerReleaseOutcomeCrashType0Kind
    exit_code: int | None
    reason: str
    limit_mb: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        exit_code: int | None
        exit_code = self.exit_code

        reason = self.reason

        limit_mb = self.limit_mb

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "exit_code": exit_code,
                "reason": reason,
            }
        )
        if limit_mb is not UNSET:
            field_dict["limit_mb"] = limit_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = ContainerReleaseOutcomeCrashType0Kind(d.pop("kind"))

        def _parse_exit_code(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        exit_code = _parse_exit_code(d.pop("exit_code"))

        reason = d.pop("reason")

        limit_mb = d.pop("limit_mb", UNSET)

        container_release_outcome_crash_type_0 = cls(
            kind=kind,
            exit_code=exit_code,
            reason=reason,
            limit_mb=limit_mb,
        )

        container_release_outcome_crash_type_0.additional_properties = d
        return container_release_outcome_crash_type_0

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
