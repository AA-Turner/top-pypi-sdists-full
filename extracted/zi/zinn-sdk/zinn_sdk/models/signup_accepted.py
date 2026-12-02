from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.signup_accepted_status import SignupAcceptedStatus

T = TypeVar("T", bound="SignupAccepted")


@_attrs_define
class SignupAccepted:
    """
    Attributes:
        status (SignupAcceptedStatus):
        resend_after_seconds (int): How long the page waits before offering "Resend" again.
    """

    status: SignupAcceptedStatus
    resend_after_seconds: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        resend_after_seconds = self.resend_after_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "resend_after_seconds": resend_after_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = SignupAcceptedStatus(d.pop("status"))

        resend_after_seconds = d.pop("resend_after_seconds")

        signup_accepted = cls(
            status=status,
            resend_after_seconds=resend_after_seconds,
        )

        signup_accepted.additional_properties = d
        return signup_accepted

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
