from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.box_incident_events_item_outcome import BoxIncidentEventsItemOutcome
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoxIncidentEventsItem")


@_attrs_define
class BoxIncidentEventsItem:
    """
    Attributes:
        at (datetime.datetime | None | Unset):
        step (str | Unset):
        outcome (BoxIncidentEventsItemOutcome | Unset):
        detail (str | Unset):
    """

    at: datetime.datetime | None | Unset = UNSET
    step: str | Unset = UNSET
    outcome: BoxIncidentEventsItemOutcome | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at: None | str | Unset
        if isinstance(self.at, Unset):
            at = UNSET
        elif isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        step = self.step

        outcome: str | Unset = UNSET
        if not isinstance(self.outcome, Unset):
            outcome = self.outcome.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if at is not UNSET:
            field_dict["at"] = at
        if step is not UNSET:
            field_dict["step"] = step
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        at = _parse_at(d.pop("at", UNSET))

        step = d.pop("step", UNSET)

        _outcome = d.pop("outcome", UNSET)
        outcome: BoxIncidentEventsItemOutcome | Unset
        if isinstance(_outcome, Unset):
            outcome = UNSET
        else:
            outcome = BoxIncidentEventsItemOutcome(_outcome)

        detail = d.pop("detail", UNSET)

        box_incident_events_item = cls(
            at=at,
            step=step,
            outcome=outcome,
            detail=detail,
        )

        box_incident_events_item.additional_properties = d
        return box_incident_events_item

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
