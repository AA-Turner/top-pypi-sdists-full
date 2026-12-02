from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.alert import Alert


T = TypeVar("T", bound="AlertList")


@_attrs_define
class AlertList:
    """
    Attributes:
        data (list[Alert]):
        unread_action_count (int): The badge. Unread `critical` + `action` items only. ⛔ Computed server-side rather
            than by counting `data` in the client — a second copy of "which severities count" is a copy that agrees until
            one of them is edited.
        degraded (list[str]): ⛔⛔ **Non-empty means the list above is INCOMPLETE.** Alert providers that raised, by name.
            A failing provider contributes nothing, and nothing is the reassuring value — without this field *"you have no
            alerts"* and *"we could not look"* render identically (§2.44). The panel says so rather than showing a confident
            empty state.
    """

    data: list[Alert]
    unread_action_count: int
    degraded: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        unread_action_count = self.unread_action_count

        degraded = self.degraded

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "unread_action_count": unread_action_count,
                "degraded": degraded,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.alert import Alert  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = Alert.from_dict(data_item_data)

            data.append(data_item)

        unread_action_count = d.pop("unread_action_count")

        degraded = cast(list[str], d.pop("degraded"))

        alert_list = cls(
            data=data,
            unread_action_count=unread_action_count,
            degraded=degraded,
        )

        alert_list.additional_properties = d
        return alert_list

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
