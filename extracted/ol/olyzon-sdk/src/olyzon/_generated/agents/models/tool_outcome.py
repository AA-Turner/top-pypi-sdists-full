from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tool_outcome_status import ToolOutcomeStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tool_outcome_data import ToolOutcomeData


T = TypeVar("T", bound="ToolOutcome")


@_attrs_define
class ToolOutcome:
    """What one tool answered: its data, or why it failed.

    Attributes:
        tool (str): A tool of an integration, as Composio names it: `GMAIL_SEND_EMAIL`.
        status (ToolOutcomeStatus): `completed`, or `failed` (its `error` says why), or `blocked` by Composio.
        data (ToolOutcomeData | Unset):
        error (str | Unset):
    """

    tool: str
    status: ToolOutcomeStatus
    data: ToolOutcomeData | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.tool_outcome_data import ToolOutcomeData  # noqa: PLC0415

        tool = self.tool

        status = self.status.value

        data: dict[str, Any] | Unset = UNSET
        if not isinstance(self.data, Unset):
            data = self.data.to_dict()

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tool": tool,
                "status": status,
            }
        )
        if data is not UNSET:
            field_dict["data"] = data
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tool_outcome_data import ToolOutcomeData  # noqa: PLC0415

        d = dict(src_dict)
        tool = d.pop("tool")

        status = ToolOutcomeStatus(d.pop("status"))

        _data = d.pop("data", UNSET)
        data: ToolOutcomeData | Unset
        if isinstance(_data, Unset):
            data = UNSET
        else:
            data = ToolOutcomeData.from_dict(_data)

        error = d.pop("error", UNSET)

        tool_outcome = cls(
            tool=tool,
            status=status,
            data=data,
            error=error,
        )

        tool_outcome.additional_properties = d
        return tool_outcome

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
