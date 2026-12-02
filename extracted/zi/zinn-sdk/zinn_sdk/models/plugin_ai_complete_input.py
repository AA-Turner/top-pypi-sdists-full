from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plugin_ai_complete_input_requests_item import PluginAiCompleteInputRequestsItem


T = TypeVar("T", bound="PluginAiCompleteInput")


@_attrs_define
class PluginAiCompleteInput:
    """
    Attributes:
        requests (list[PluginAiCompleteInputRequestsItem]):
        purpose (str | Unset): What the plugin used it for (usage log only).
    """

    requests: list[PluginAiCompleteInputRequestsItem]
    purpose: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        requests = []
        for requests_item_data in self.requests:
            requests_item = requests_item_data.to_dict()
            requests.append(requests_item)

        purpose = self.purpose

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "requests": requests,
            }
        )
        if purpose is not UNSET:
            field_dict["purpose"] = purpose

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_ai_complete_input_requests_item import PluginAiCompleteInputRequestsItem  # noqa: PLC0415

        d = dict(src_dict)
        requests = []
        _requests = d.pop("requests")
        for requests_item_data in _requests:
            requests_item = PluginAiCompleteInputRequestsItem.from_dict(requests_item_data)

            requests.append(requests_item)

        purpose = d.pop("purpose", UNSET)

        plugin_ai_complete_input = cls(
            requests=requests,
            purpose=purpose,
        )

        plugin_ai_complete_input.additional_properties = d
        return plugin_ai_complete_input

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
