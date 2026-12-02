from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_sender_block_create_kind import SupportSenderBlockCreateKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SupportSenderBlockCreate")


@_attrs_define
class SupportSenderBlockCreate:
    """
    Attributes:
        kind (SupportSenderBlockCreateKind):
        value (str):
        reason (str):
        duration_hours (int | None | Unset):
    """

    kind: SupportSenderBlockCreateKind
    value: str
    reason: str
    duration_hours: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        value = self.value

        reason = self.reason

        duration_hours: int | None | Unset
        if isinstance(self.duration_hours, Unset):
            duration_hours = UNSET
        else:
            duration_hours = self.duration_hours

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "value": value,
                "reason": reason,
            }
        )
        if duration_hours is not UNSET:
            field_dict["duration_hours"] = duration_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SupportSenderBlockCreateKind(d.pop("kind"))

        value = d.pop("value")

        reason = d.pop("reason")

        def _parse_duration_hours(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_hours = _parse_duration_hours(d.pop("duration_hours", UNSET))

        support_sender_block_create = cls(
            kind=kind,
            value=value,
            reason=reason,
            duration_hours=duration_hours,
        )

        support_sender_block_create.additional_properties = d
        return support_sender_block_create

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
