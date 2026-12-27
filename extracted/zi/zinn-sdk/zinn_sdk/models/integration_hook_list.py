from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.integration_hook import IntegrationHook


T = TypeVar("T", bound="IntegrationHookList")


@_attrs_define
class IntegrationHookList:
    """
    Attributes:
        results (list[IntegrationHook]):
        available_events (list[str]): Every event you may subscribe a hook to.
    """

    results: list[IntegrationHook]
    available_events: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        available_events = self.available_events

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "results": results,
                "available_events": available_events,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.integration_hook import IntegrationHook  # noqa: PLC0415

        d = dict(src_dict)
        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = IntegrationHook.from_dict(results_item_data)

            results.append(results_item)

        available_events = cast(list[str], d.pop("available_events"))

        integration_hook_list = cls(
            results=results,
            available_events=available_events,
        )

        integration_hook_list.additional_properties = d
        return integration_hook_list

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
