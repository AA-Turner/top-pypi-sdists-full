from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.start_container_domain_one_step_response_200_record_type import (
    StartContainerDomainOneStepResponse200RecordType,
)

T = TypeVar("T", bound="StartContainerDomainOneStepResponse200Record")


@_attrs_define
class StartContainerDomainOneStepResponse200Record:
    """
    Attributes:
        type_ (StartContainerDomainOneStepResponse200RecordType):
        name (str): The full name of the record.
        value (str):
    """

    type_: StartContainerDomainOneStepResponse200RecordType
    name: str
    value: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        name = self.name

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "name": name,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = StartContainerDomainOneStepResponse200RecordType(d.pop("type"))

        name = d.pop("name")

        value = d.pop("value")

        start_container_domain_one_step_response_200_record = cls(
            type_=type_,
            name=name,
            value=value,
        )

        start_container_domain_one_step_response_200_record.additional_properties = d
        return start_container_domain_one_step_response_200_record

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
