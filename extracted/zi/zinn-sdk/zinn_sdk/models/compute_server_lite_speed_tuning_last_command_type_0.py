from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_lite_speed_tuning_last_command_type_0_action import (
    ComputeServerLiteSpeedTuningLastCommandType0Action,
)
from ..models.compute_server_lite_speed_tuning_last_command_type_0_status import (
    ComputeServerLiteSpeedTuningLastCommandType0Status,
)

T = TypeVar("T", bound="ComputeServerLiteSpeedTuningLastCommandType0")


@_attrs_define
class ComputeServerLiteSpeedTuningLastCommandType0:
    """The latest apply or rollback on the server; null when there has been none.

    Attributes:
        action (ComputeServerLiteSpeedTuningLastCommandType0Action):
        status (ComputeServerLiteSpeedTuningLastCommandType0Status):
        result (str): What the server said, at most 255 characters.
        at (datetime.datetime | None):
    """

    action: ComputeServerLiteSpeedTuningLastCommandType0Action
    status: ComputeServerLiteSpeedTuningLastCommandType0Status
    result: str
    at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        status = self.status.value

        result = self.result

        at: None | str
        if isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "status": status,
                "result": result,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = ComputeServerLiteSpeedTuningLastCommandType0Action(d.pop("action"))

        status = ComputeServerLiteSpeedTuningLastCommandType0Status(d.pop("status"))

        result = d.pop("result")

        def _parse_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        at = _parse_at(d.pop("at"))

        compute_server_lite_speed_tuning_last_command_type_0 = cls(
            action=action,
            status=status,
            result=result,
            at=at,
        )

        compute_server_lite_speed_tuning_last_command_type_0.additional_properties = d
        return compute_server_lite_speed_tuning_last_command_type_0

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
