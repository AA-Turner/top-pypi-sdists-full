from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.runnable_workflow import RunnableWorkflow





T = TypeVar("T", bound="RunnableWorkflows")



@_attrs_define
class RunnableWorkflows:
    """ 
        Attributes:
            workflows (list[RunnableWorkflow]):
            can_run (bool): `false` when the connection is known to lack the permission to start
                a run. `true` otherwise, and the forge still has the final say.
            reason (str | Unset): Which permission is missing, when `canRun` is `false`. Left out
                otherwise.
     """

    workflows: list[RunnableWorkflow]
    can_run: bool
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.runnable_workflow import RunnableWorkflow # noqa: PLC0415
        workflows = []
        for workflows_item_data in self.workflows:
            workflows_item = workflows_item_data.to_dict()
            workflows.append(workflows_item)



        can_run = self.can_run

        reason = self.reason


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "workflows": workflows,
            "canRun": can_run,
        })
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.runnable_workflow import RunnableWorkflow # noqa: PLC0415
        d = dict(src_dict)
        workflows = []
        _workflows = d.pop("workflows")
        for workflows_item_data in (_workflows):
            workflows_item = RunnableWorkflow.from_dict(workflows_item_data)



            workflows.append(workflows_item)


        can_run = d.pop("canRun")

        reason = d.pop("reason", UNSET)

        runnable_workflows = cls(
            workflows=workflows,
            can_run=can_run,
            reason=reason,
        )


        runnable_workflows.additional_properties = d
        return runnable_workflows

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
