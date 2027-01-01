from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.issue_close_request_reason import IssueCloseRequestReason
from ..types import UNSET, Unset






T = TypeVar("T", bound="IssueCloseRequest")



@_attrs_define
class IssueCloseRequest:
    """ Which issue to close, and why.

        Attributes:
            forge (Forge):
            full_name (str): "owner/repo", matching an Issue.repo from GET /api/v1/dashboard.
            number (int): Matching an Issue.number from GET /api/v1/dashboard.
            reason (IssueCloseRequestReason | Unset): Why the issue is closing. Optional, and only for an issue whose
                details say `closeReasonSupported`.
     """

    forge: Forge
    full_name: str
    number: int
    reason: IssueCloseRequestReason | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        full_name = self.full_name

        number = self.number

        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value



        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "number": number,
        })
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        number = d.pop("number")

        _reason = d.pop("reason", UNSET)
        reason: IssueCloseRequestReason | Unset
        if isinstance(_reason,  Unset):
            reason = UNSET
        else:
            reason = IssueCloseRequestReason(_reason)




        issue_close_request = cls(
            forge=forge,
            full_name=full_name,
            number=number,
            reason=reason,
        )


        issue_close_request.additional_properties = d
        return issue_close_request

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
