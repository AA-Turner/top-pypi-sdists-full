from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_incident_story_steps_item_code import UptimeIncidentStoryStepsItemCode

if TYPE_CHECKING:
    from ..models.uptime_incident_story_steps_item_params import UptimeIncidentStoryStepsItemParams


T = TypeVar("T", bound="UptimeIncidentStoryStepsItem")


@_attrs_define
class UptimeIncidentStoryStepsItem:
    """
    Attributes:
        code (UptimeIncidentStoryStepsItemCode):
        at (datetime.datetime | None):
        params (UptimeIncidentStoryStepsItemParams):
    """

    code: UptimeIncidentStoryStepsItemCode
    at: datetime.datetime | None
    params: UptimeIncidentStoryStepsItemParams
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        at: None | str
        if isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "at": at,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.uptime_incident_story_steps_item_params import UptimeIncidentStoryStepsItemParams  # noqa: PLC0415

        d = dict(src_dict)
        code = UptimeIncidentStoryStepsItemCode(d.pop("code"))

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

        params = UptimeIncidentStoryStepsItemParams.from_dict(d.pop("params"))

        uptime_incident_story_steps_item = cls(
            code=code,
            at=at,
            params=params,
        )

        uptime_incident_story_steps_item.additional_properties = d
        return uptime_incident_story_steps_item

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
