from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_last_apply_action import FleetLastApplyAction
from ..models.fleet_last_apply_status import FleetLastApplyStatus

T = TypeVar("T", bound="FleetLastApply")


@_attrs_define
class FleetLastApply:
    """The newest apply of one action on one box.

    Attributes:
        action (FleetLastApplyAction):
        status (FleetLastApplyStatus):
        result (str): The updater's own words. For a failure this is the only diagnosis there is.
        finished_at (datetime.datetime | None):
    """

    action: FleetLastApplyAction
    status: FleetLastApplyStatus
    result: str
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        status = self.status.value

        result = self.result

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "status": status,
                "result": result,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = FleetLastApplyAction(d.pop("action"))

        status = FleetLastApplyStatus(d.pop("status"))

        result = d.pop("result")

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        fleet_last_apply = cls(
            action=action,
            status=status,
            result=result,
            finished_at=finished_at,
        )

        fleet_last_apply.additional_properties = d
        return fleet_last_apply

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
