from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminSupportStatsTickets")


@_attrs_define
class AdminSupportStatsTickets:
    """
    Attributes:
        submitted (int):
        solved_by_ai (int):
        handed_to_staff (int):
        avg_first_reply_seconds (int | None):
        avg_resolution_seconds (int | None):
    """

    submitted: int
    solved_by_ai: int
    handed_to_staff: int
    avg_first_reply_seconds: int | None
    avg_resolution_seconds: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        submitted = self.submitted

        solved_by_ai = self.solved_by_ai

        handed_to_staff = self.handed_to_staff

        avg_first_reply_seconds: int | None
        avg_first_reply_seconds = self.avg_first_reply_seconds

        avg_resolution_seconds: int | None
        avg_resolution_seconds = self.avg_resolution_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "submitted": submitted,
                "solved_by_ai": solved_by_ai,
                "handed_to_staff": handed_to_staff,
                "avg_first_reply_seconds": avg_first_reply_seconds,
                "avg_resolution_seconds": avg_resolution_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        submitted = d.pop("submitted")

        solved_by_ai = d.pop("solved_by_ai")

        handed_to_staff = d.pop("handed_to_staff")

        def _parse_avg_first_reply_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        avg_first_reply_seconds = _parse_avg_first_reply_seconds(d.pop("avg_first_reply_seconds"))

        def _parse_avg_resolution_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        avg_resolution_seconds = _parse_avg_resolution_seconds(d.pop("avg_resolution_seconds"))

        admin_support_stats_tickets = cls(
            submitted=submitted,
            solved_by_ai=solved_by_ai,
            handed_to_staff=handed_to_staff,
            avg_first_reply_seconds=avg_first_reply_seconds,
            avg_resolution_seconds=avg_resolution_seconds,
        )

        admin_support_stats_tickets.additional_properties = d
        return admin_support_stats_tickets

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
