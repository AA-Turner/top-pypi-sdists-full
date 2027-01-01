from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.approval_run import ApprovalRun





T = TypeVar("T", bound="Approval")



@_attrs_define
class Approval:
    """ One "Needs you" approval line: the runs of one pull request's or default
    branch's head commit that wait for an approval the linked user can
    give, or, under a branch row's `deploymentApprovals`, one run with a
    deployment waiting for that user. GitHub only. Approve each with POST /api/v1/checks/approve-run,
    sending its `runId` and `headSha`, and the pull request's number for a
    pull request. An approved run leaves the list at once.

        Attributes:
            hide_id (str): Names this line to POST /api/v1/needs-you/hide and /unhide, as kind
                `approval`. It names the commit, so a hidden line comes back
                after a new push; a deployment line names its run too. Send it back as it is, and don't read anything
                into it.
            runs (list[ApprovalRun]):
            hidden (bool | Unset): True while this line is hidden. Absent otherwise.
            hidden_until (datetime.datetime | Unset): When the hide ends. Absent for a hide with no end.
     """

    hide_id: str
    runs: list[ApprovalRun]
    hidden: bool | Unset = UNSET
    hidden_until: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.approval_run import ApprovalRun # noqa: PLC0415
        hide_id = self.hide_id

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)



        hidden = self.hidden

        hidden_until: str | Unset = UNSET
        if not isinstance(self.hidden_until, Unset):
            hidden_until = self.hidden_until.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "hideId": hide_id,
            "runs": runs,
        })
        if hidden is not UNSET:
            field_dict["hidden"] = hidden
        if hidden_until is not UNSET:
            field_dict["hiddenUntil"] = hidden_until

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.approval_run import ApprovalRun # noqa: PLC0415
        d = dict(src_dict)
        hide_id = d.pop("hideId")

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in (_runs):
            runs_item = ApprovalRun.from_dict(runs_item_data)



            runs.append(runs_item)


        hidden = d.pop("hidden", UNSET)

        _hidden_until = d.pop("hiddenUntil", UNSET)
        hidden_until: datetime.datetime | Unset
        if isinstance(_hidden_until,  Unset):
            hidden_until = UNSET
        else:
            hidden_until = datetime.datetime.fromisoformat(_hidden_until)




        approval = cls(
            hide_id=hide_id,
            runs=runs,
            hidden=hidden,
            hidden_until=hidden_until,
        )


        approval.additional_properties = d
        return approval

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
