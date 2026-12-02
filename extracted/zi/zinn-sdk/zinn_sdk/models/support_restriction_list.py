from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.support_restriction import SupportRestriction


T = TypeVar("T", bound="SupportRestrictionList")


@_attrs_define
class SupportRestrictionList:
    """
    Attributes:
        active (None | SupportRestriction): The restriction biting right now, or null.
        history (list[SupportRestriction]): Every restriction ever applied to this organization, including lifted and
            expired ones — kept because "has this customer been restricted before" is the question the next agent will have.
        durations_hours (list[int | None]): The durations staff may choose, in hours. `null` is permanent. An explicit
            list rather than a free-text field: a form accepting any integer is one somebody types 720 into meaning days.
    """

    active: None | SupportRestriction
    history: list[SupportRestriction]
    durations_hours: list[int | None]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.support_restriction import SupportRestriction  # noqa: PLC0415

        active: dict[str, Any] | None
        if isinstance(self.active, SupportRestriction):
            active = self.active.to_dict()
        else:
            active = self.active

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        durations_hours = []
        for durations_hours_item_data in self.durations_hours:
            durations_hours_item: int | None
            durations_hours_item = durations_hours_item_data
            durations_hours.append(durations_hours_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "active": active,
                "history": history,
                "durations_hours": durations_hours,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_restriction import SupportRestriction  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_active(data: object) -> None | SupportRestriction:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                active_type_0 = SupportRestriction.from_dict(data)

                return active_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SupportRestriction, data)

        active = _parse_active(d.pop("active"))

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = SupportRestriction.from_dict(history_item_data)

            history.append(history_item)

        durations_hours = []
        _durations_hours = d.pop("durations_hours")
        for durations_hours_item_data in _durations_hours:

            def _parse_durations_hours_item(data: object) -> int | None:
                if data is None:
                    return data
                return cast(int | None, data)

            durations_hours_item = _parse_durations_hours_item(durations_hours_item_data)

            durations_hours.append(durations_hours_item)

        support_restriction_list = cls(
            active=active,
            history=history,
            durations_hours=durations_hours,
        )

        support_restriction_list.additional_properties = d
        return support_restriction_list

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
