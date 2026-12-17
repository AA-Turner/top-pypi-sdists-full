from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.signup_accepted_status import SignupAcceptedStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SignupAccepted")


@_attrs_define
class SignupAccepted:
    """
    Attributes:
        status (SignupAcceptedStatus): VERIFYOFF (owner 2026-12-15): `POST /v1/public/signup` sends NO mail. It answers
            `ready` with a `token` (the page goes straight to choosing a password with it) or `exists` when the address
            already has an account (the page offers sign-in). `sent` is the resend answer for an older mailed link.
        resend_after_seconds (int): How long the page waits before offering "Resend" again.
        token (str | Unset): Present with `ready` only. The single-use sign-up token for `completeSignup`.
    """

    status: SignupAcceptedStatus
    resend_after_seconds: int
    token: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        resend_after_seconds = self.resend_after_seconds

        token = self.token

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "resend_after_seconds": resend_after_seconds,
            }
        )
        if token is not UNSET:
            field_dict["token"] = token

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = SignupAcceptedStatus(d.pop("status"))

        resend_after_seconds = d.pop("resend_after_seconds")

        token = d.pop("token", UNSET)

        signup_accepted = cls(
            status=status,
            resend_after_seconds=resend_after_seconds,
            token=token,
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
