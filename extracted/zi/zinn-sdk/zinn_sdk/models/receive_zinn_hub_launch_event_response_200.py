from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.receive_zinn_hub_launch_event_response_200_result import ReceiveZinnHubLaunchEventResponse200Result

T = TypeVar("T", bound="ReceiveZinnHubLaunchEventResponse200")


@_attrs_define
class ReceiveZinnHubLaunchEventResponse200:
    """
    Attributes:
        result (ReceiveZinnHubLaunchEventResponse200Result):
    """

    result: ReceiveZinnHubLaunchEventResponse200Result
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        result = self.result.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "result": result,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        result = ReceiveZinnHubLaunchEventResponse200Result(d.pop("result"))

        receive_zinn_hub_launch_event_response_200 = cls(
            result=result,
        )

        receive_zinn_hub_launch_event_response_200.additional_properties = d
        return receive_zinn_hub_launch_event_response_200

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
