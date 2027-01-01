from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.scheduled_workflow import ScheduledWorkflow
  from ..models.unread_schedule_repository import UnreadScheduleRepository





T = TypeVar("T", bound="ScheduledWorkflows")



@_attrs_define
class ScheduledWorkflows:
    """ 
        Attributes:
            workflows (list[ScheduledWorkflow]): Ordered by forge, repository and file name.
            unread (list[UnreadScheduleRepository]): The tracked repositories whose workflows the newest try could not
                list, or has not come to yet. One with a `readAt` keeps the
                workflows of that read in `workflows`; one without may have any
                number of them.
     """

    workflows: list[ScheduledWorkflow]
    unread: list[UnreadScheduleRepository]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.scheduled_workflow import ScheduledWorkflow # noqa: PLC0415
        from ..models.unread_schedule_repository import UnreadScheduleRepository # noqa: PLC0415
        workflows = []
        for workflows_item_data in self.workflows:
            workflows_item = workflows_item_data.to_dict()
            workflows.append(workflows_item)



        unread = []
        for unread_item_data in self.unread:
            unread_item = unread_item_data.to_dict()
            unread.append(unread_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "workflows": workflows,
            "unread": unread,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.scheduled_workflow import ScheduledWorkflow # noqa: PLC0415
        from ..models.unread_schedule_repository import UnreadScheduleRepository # noqa: PLC0415
        d = dict(src_dict)
        workflows = []
        _workflows = d.pop("workflows")
        for workflows_item_data in (_workflows):
            workflows_item = ScheduledWorkflow.from_dict(workflows_item_data)



            workflows.append(workflows_item)


        unread = []
        _unread = d.pop("unread")
        for unread_item_data in (_unread):
            unread_item = UnreadScheduleRepository.from_dict(unread_item_data)



            unread.append(unread_item)


        scheduled_workflows = cls(
            workflows=workflows,
            unread=unread,
        )


        scheduled_workflows.additional_properties = d
        return scheduled_workflows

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
