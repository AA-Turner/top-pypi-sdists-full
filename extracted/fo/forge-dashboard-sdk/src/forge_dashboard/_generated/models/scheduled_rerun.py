from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.scheduled_rerun_code import ScheduledRerunCode
from ..types import UNSET, Unset






T = TypeVar("T", bound="ScheduledRerun")



@_attrs_define
class ScheduledRerun:
    """ Whether a failed scheduled run can be rerun with POST
    /api/v1/scheduled-workflows/rerun-checks, going by what the server
    already knows. It doesn't ask the forge, so a connection that lacks the
    permission to rerun still says it is available.

        Attributes:
            run_id (int): The failed run's id on the forge.
            available (bool): Whether it can be rerun.
            code (ScheduledRerunCode | Unset): Why it can't. Absent when it can. `rerun_unsupported` is a forge with
                no rerun route, such as Forgejo older than version 17.
                `run_too_old` is a GitHub run that finished more than 30 days ago.
            reason (str | Unset): The same in words, to show as written. Absent when it can.
     """

    run_id: int
    available: bool
    code: ScheduledRerunCode | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        run_id = self.run_id

        available = self.available

        code: str | Unset = UNSET
        if not isinstance(self.code, Unset):
            code = self.code.value


        reason = self.reason


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "runId": run_id,
            "available": available,
        })
        if code is not UNSET:
            field_dict["code"] = code
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        run_id = d.pop("runId")

        available = d.pop("available")

        _code = d.pop("code", UNSET)
        code: ScheduledRerunCode | Unset
        if isinstance(_code,  Unset):
            code = UNSET
        else:
            code = ScheduledRerunCode(_code)




        reason = d.pop("reason", UNSET)

        scheduled_rerun = cls(
            run_id=run_id,
            available=available,
            code=code,
            reason=reason,
        )


        scheduled_rerun.additional_properties = d
        return scheduled_rerun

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
