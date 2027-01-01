from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.workflow_input import WorkflowInput





T = TypeVar("T", bound="RunnableWorkflow")



@_attrs_define
class RunnableWorkflow:
    """ 
        Attributes:
            file (str): The workflow's file name, which is what runs it.
            name (str): The workflow's own name, or its file name when it has none.
            url (str): The workflow's page on its forge.
            inputs (list[WorkflowInput]): What the workflow asks for, in the order the file declares it.
     """

    file: str
    name: str
    url: str
    inputs: list[WorkflowInput]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.workflow_input import WorkflowInput # noqa: PLC0415
        file = self.file

        name = self.name

        url = self.url

        inputs = []
        for inputs_item_data in self.inputs:
            inputs_item = inputs_item_data.to_dict()
            inputs.append(inputs_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "file": file,
            "name": name,
            "url": url,
            "inputs": inputs,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.workflow_input import WorkflowInput # noqa: PLC0415
        d = dict(src_dict)
        file = d.pop("file")

        name = d.pop("name")

        url = d.pop("url")

        inputs = []
        _inputs = d.pop("inputs")
        for inputs_item_data in (_inputs):
            inputs_item = WorkflowInput.from_dict(inputs_item_data)



            inputs.append(inputs_item)


        runnable_workflow = cls(
            file=file,
            name=name,
            url=url,
            inputs=inputs,
        )


        runnable_workflow.additional_properties = d
        return runnable_workflow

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
