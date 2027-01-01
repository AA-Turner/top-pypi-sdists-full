from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.auto_update_failure_code import AutoUpdateFailureCode
from typing import cast
import datetime






T = TypeVar("T", bound="AutoUpdateFailure")



@_attrs_define
class AutoUpdateFailure:
    """ 
        Attributes:
            code (AutoUpdateFailureCode):
            reason (str): A sentence a client can show as it is.
            failed_at (datetime.datetime):
            retry_at (datetime.datetime): The earliest the update is tried again, sooner if the pull request
                moves, or its base branch does after a conflict.
     """

    code: AutoUpdateFailureCode
    reason: str
    failed_at: datetime.datetime
    retry_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        reason = self.reason

        failed_at = self.failed_at.isoformat()

        retry_at = self.retry_at.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "code": code,
            "reason": reason,
            "failedAt": failed_at,
            "retryAt": retry_at,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = AutoUpdateFailureCode(d.pop("code"))




        reason = d.pop("reason")

        failed_at = datetime.datetime.fromisoformat(d.pop("failedAt"))




        retry_at = datetime.datetime.fromisoformat(d.pop("retryAt"))




        auto_update_failure = cls(
            code=code,
            reason=reason,
            failed_at=failed_at,
            retry_at=retry_at,
        )


        auto_update_failure.additional_properties = d
        return auto_update_failure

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
