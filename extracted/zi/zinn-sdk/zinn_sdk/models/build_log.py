from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.build_log_line import BuildLogLine


T = TypeVar("T", bound="BuildLog")


@_attrs_define
class BuildLog:
    """
    Attributes:
        lines (list[BuildLogLine]):
        complete (bool): Whether the build has finished producing lines. Read from the deployment's terminal state,
            never from "no new lines this time" — a stalled build and a finished one produce the same line count.
        total (int): Lines the provider says exist, or `-1` where it publishes no total. Never `0` for unknown, which
            would read as an empty log.
    """

    lines: list[BuildLogLine]
    complete: bool
    total: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        complete = self.complete

        total = self.total

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lines": lines,
                "complete": complete,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.build_log_line import BuildLogLine  # noqa: PLC0415

        d = dict(src_dict)
        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = BuildLogLine.from_dict(lines_item_data)

            lines.append(lines_item)

        complete = d.pop("complete")

        total = d.pop("total")

        build_log = cls(
            lines=lines,
            complete=complete,
            total=total,
        )

        build_log.additional_properties = d
        return build_log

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
