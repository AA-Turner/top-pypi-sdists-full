from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectReturnResponse200")


@_attrs_define
class ConnectReturnResponse200:
    """
    Attributes:
        channel (Union[Unset, str]):
        opener_origin (Union[Unset, str]):
    """

    channel: Union[Unset, str] = UNSET
    opener_origin: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        channel = self.channel
        opener_origin = self.opener_origin

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if channel is not UNSET:
            field_dict["channel"] = channel
        if opener_origin is not UNSET:
            field_dict["opener_origin"] = opener_origin

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        channel = d.pop("channel", UNSET)

        opener_origin = d.pop("opener_origin", UNSET)

        connect_return_response_200 = cls(
            channel=channel,
            opener_origin=opener_origin,
        )

        connect_return_response_200.additional_properties = d
        return connect_return_response_200

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
