from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.launch_network_card_launch_on import LaunchNetworkCardLaunchOn
    from ..models.launch_network_card_newest_item import LaunchNetworkCardNewestItem


T = TypeVar("T", bound="LaunchNetworkCard")


@_attrs_define
class LaunchNetworkCard:
    """
    Attributes:
        newest (list[LaunchNetworkCardNewestItem]):
        launch_on (LaunchNetworkCardLaunchOn):
    """

    newest: list[LaunchNetworkCardNewestItem]
    launch_on: LaunchNetworkCardLaunchOn
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        newest = []
        for newest_item_data in self.newest:
            newest_item = newest_item_data.to_dict()
            newest.append(newest_item)

        launch_on = self.launch_on.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "newest": newest,
                "launch_on": launch_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.launch_network_card_launch_on import LaunchNetworkCardLaunchOn  # noqa: PLC0415
        from ..models.launch_network_card_newest_item import LaunchNetworkCardNewestItem  # noqa: PLC0415

        d = dict(src_dict)
        newest = []
        _newest = d.pop("newest")
        for newest_item_data in _newest:
            newest_item = LaunchNetworkCardNewestItem.from_dict(newest_item_data)

            newest.append(newest_item)

        launch_on = LaunchNetworkCardLaunchOn.from_dict(d.pop("launch_on"))

        launch_network_card = cls(
            newest=newest,
            launch_on=launch_on,
        )

        launch_network_card.additional_properties = d
        return launch_network_card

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
