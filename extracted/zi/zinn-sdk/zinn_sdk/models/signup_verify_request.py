from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.signup_verify_request_after import SignupVerifyRequestAfter
from ..types import UNSET, Unset

T = TypeVar("T", bound="SignupVerifyRequest")


@_attrs_define
class SignupVerifyRequest:
    """
    Attributes:
        token (str):
        after (SignupVerifyRequestAfter | Unset): Set only by a page that asks after its password step failed on its
            side: no readable answer arrived, the answer was a server error, the check who is signed in could not run, or
            the sign-in link could not be followed.
    """

    token: str
    after: SignupVerifyRequestAfter | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        after: str | Unset = UNSET
        if not isinstance(self.after, Unset):
            after = self.after.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "token": token,
            }
        )
        if after is not UNSET:
            field_dict["after"] = after

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        token = d.pop("token")

        _after = d.pop("after", UNSET)
        after: SignupVerifyRequestAfter | Unset
        if isinstance(_after, Unset):
            after = UNSET
        else:
            after = SignupVerifyRequestAfter(_after)

        signup_verify_request = cls(
            token=token,
            after=after,
        )

        return signup_verify_request
