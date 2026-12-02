from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ChatWidgetLimits")


@_attrs_define
class ChatWidgetLimits:
    """
    Attributes:
        operator_seats (int | None):
        history_days (int | None):
        branding_removable (bool):
        team_features (bool):
    """

    operator_seats: int | None
    history_days: int | None
    branding_removable: bool
    team_features: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        operator_seats: int | None
        operator_seats = self.operator_seats

        history_days: int | None
        history_days = self.history_days

        branding_removable = self.branding_removable

        team_features = self.team_features

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "operator_seats": operator_seats,
                "history_days": history_days,
                "branding_removable": branding_removable,
                "team_features": team_features,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_operator_seats(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        operator_seats = _parse_operator_seats(d.pop("operator_seats"))

        def _parse_history_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        history_days = _parse_history_days(d.pop("history_days"))

        branding_removable = d.pop("branding_removable")

        team_features = d.pop("team_features")

        chat_widget_limits = cls(
            operator_seats=operator_seats,
            history_days=history_days,
            branding_removable=branding_removable,
            team_features=team_features,
        )

        chat_widget_limits.additional_properties = d
        return chat_widget_limits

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
