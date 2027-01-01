from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.run_workflow_request_inputs import RunWorkflowRequestInputs





T = TypeVar("T", bound="RunWorkflowRequest")



@_attrs_define
class RunWorkflowRequest:
    """ 
        Attributes:
            forge (Forge):
            full_name (str): The repository, as "owner/repo".
            workflow (str): A workflow's `file` from GET /api/v1/workflows.
            ref (str): The branch or tag to run it on.
            inputs (RunWorkflowRequestInputs | Unset): The inputs by name, each as text. A boolean is "true" or "false".
     """

    forge: Forge
    full_name: str
    workflow: str
    ref: str
    inputs: RunWorkflowRequestInputs | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.run_workflow_request_inputs import RunWorkflowRequestInputs # noqa: PLC0415
        forge = self.forge.value

        full_name = self.full_name

        workflow = self.workflow

        ref = self.ref

        inputs: dict[str, Any] | Unset = UNSET
        if not isinstance(self.inputs, Unset):
            inputs = self.inputs.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "workflow": workflow,
            "ref": ref,
        })
        if inputs is not UNSET:
            field_dict["inputs"] = inputs

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.run_workflow_request_inputs import RunWorkflowRequestInputs # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        workflow = d.pop("workflow")

        ref = d.pop("ref")

        _inputs = d.pop("inputs", UNSET)
        inputs: RunWorkflowRequestInputs | Unset
        if isinstance(_inputs,  Unset):
            inputs = UNSET
        else:
            inputs = RunWorkflowRequestInputs.from_dict(_inputs)




        run_workflow_request = cls(
            forge=forge,
            full_name=full_name,
            workflow=workflow,
            ref=ref,
            inputs=inputs,
        )


        run_workflow_request.additional_properties = d
        return run_workflow_request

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
