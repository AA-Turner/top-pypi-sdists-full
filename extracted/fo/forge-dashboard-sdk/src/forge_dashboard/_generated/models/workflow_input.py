from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast






T = TypeVar("T", bound="WorkflowInput")



@_attrs_define
class WorkflowInput:
    """ 
        Attributes:
            name (str):
            required (bool):
            type_ (str): The forge's word for the input: `string`, `boolean`, `choice`,
                `number` or `environment`. `string` when the file names none.
            description (str | Unset):
            default (str | Unset): The declared default, as written. Left out when there is none.
            options (list[str] | Unset): The values a `choice` input takes.
     """

    name: str
    required: bool
    type_: str
    description: str | Unset = UNSET
    default: str | Unset = UNSET
    options: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        name = self.name

        required = self.required

        type_ = self.type_

        description = self.description

        default = self.default

        options: list[str] | Unset = UNSET
        if not isinstance(self.options, Unset):
            options = self.options




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
            "required": required,
            "type": type_,
        })
        if description is not UNSET:
            field_dict["description"] = description
        if default is not UNSET:
            field_dict["default"] = default
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        required = d.pop("required")

        type_ = d.pop("type")

        description = d.pop("description", UNSET)

        default = d.pop("default", UNSET)

        options = cast(list[str], d.pop("options", UNSET))


        workflow_input = cls(
            name=name,
            required=required,
            type_=type_,
            description=description,
            default=default,
            options=options,
        )


        workflow_input.additional_properties = d
        return workflow_input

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
