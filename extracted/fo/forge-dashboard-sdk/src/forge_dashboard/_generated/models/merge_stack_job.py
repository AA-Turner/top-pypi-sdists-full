from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.merge_stack_job_phase import MergeStackJobPhase
from ..models.merge_stack_job_status import MergeStackJobStatus
from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="MergeStackJob")



@_attrs_define
class MergeStackJob:
    """ A stack being merged in order.

        Attributes:
            id (str): Opaque. What GET /api/v1/merge-stack-jobs/{id} takes.
            forge (Forge):
            full_name (str):
            base (str): The branch the bottom member targets, and the one each child is pointed at once its parent merges.
            members (list[int]): The pull request numbers, bottom first. Fixed when the job starts.
            merged (int): How many members have merged. Below the length of `members` on a
                `done` job whose last member is only in the merge queue.
            status (MergeStackJobStatus): `queued` and `running` are live. `done` merged every member, or
                put the last one in its merge queue, which `message` says.
                `refused` changed nothing because the stack isn't one the job
                merges. `failed` stopped at a member for a reason a person has
                to act on; `code` and `message` say which.
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
            phase (MergeStackJobPhase | Unset): What a running job is doing at its current member.
            code (str | Unset): Why the job stopped or waits, from the `ActionError.code` set. A
                client treats a code it doesn't know like `unknown`.
            message (str | Unset): Plain words naming the member and the reason. A `done` job has one
                only when its last member is in the merge queue.
            retry_at (datetime.datetime | Unset): When a job backing off (rate limit, forge down) next asks the forge.
            finished_at (datetime.datetime | Unset): Set once the status is final.
     """

    id: str
    forge: Forge
    full_name: str
    base: str
    members: list[int]
    merged: int
    status: MergeStackJobStatus
    created_at: datetime.datetime
    updated_at: datetime.datetime
    phase: MergeStackJobPhase | Unset = UNSET
    code: str | Unset = UNSET
    message: str | Unset = UNSET
    retry_at: datetime.datetime | Unset = UNSET
    finished_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        id = self.id

        forge = self.forge.value

        full_name = self.full_name

        base = self.base

        members = self.members



        merged = self.merged

        status = self.status.value

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        phase: str | Unset = UNSET
        if not isinstance(self.phase, Unset):
            phase = self.phase.value


        code = self.code

        message = self.message

        retry_at: str | Unset = UNSET
        if not isinstance(self.retry_at, Unset):
            retry_at = self.retry_at.isoformat()

        finished_at: str | Unset = UNSET
        if not isinstance(self.finished_at, Unset):
            finished_at = self.finished_at.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "id": id,
            "forge": forge,
            "fullName": full_name,
            "base": base,
            "members": members,
            "merged": merged,
            "status": status,
            "createdAt": created_at,
            "updatedAt": updated_at,
        })
        if phase is not UNSET:
            field_dict["phase"] = phase
        if code is not UNSET:
            field_dict["code"] = code
        if message is not UNSET:
            field_dict["message"] = message
        if retry_at is not UNSET:
            field_dict["retryAt"] = retry_at
        if finished_at is not UNSET:
            field_dict["finishedAt"] = finished_at

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        base = d.pop("base")

        members = cast(list[int], d.pop("members"))


        merged = d.pop("merged")

        status = MergeStackJobStatus(d.pop("status"))




        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))




        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))




        _phase = d.pop("phase", UNSET)
        phase: MergeStackJobPhase | Unset
        if isinstance(_phase,  Unset):
            phase = UNSET
        else:
            phase = MergeStackJobPhase(_phase)




        code = d.pop("code", UNSET)

        message = d.pop("message", UNSET)

        _retry_at = d.pop("retryAt", UNSET)
        retry_at: datetime.datetime | Unset
        if isinstance(_retry_at,  Unset):
            retry_at = UNSET
        else:
            retry_at = datetime.datetime.fromisoformat(_retry_at)




        _finished_at = d.pop("finishedAt", UNSET)
        finished_at: datetime.datetime | Unset
        if isinstance(_finished_at,  Unset):
            finished_at = UNSET
        else:
            finished_at = datetime.datetime.fromisoformat(_finished_at)




        merge_stack_job = cls(
            id=id,
            forge=forge,
            full_name=full_name,
            base=base,
            members=members,
            merged=merged,
            status=status,
            created_at=created_at,
            updated_at=updated_at,
            phase=phase,
            code=code,
            message=message,
            retry_at=retry_at,
            finished_at=finished_at,
        )


        merge_stack_job.additional_properties = d
        return merge_stack_job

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
