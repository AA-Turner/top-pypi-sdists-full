from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="VerifyNotificationConnectionResponse200")


@_attrs_define
class VerifyNotificationConnectionResponse200:
    """
    Attributes:
        verified (bool | Unset):
        awaiting_confirmation (bool | Unset): An e-mail destination has been sent its confirmation link and is waiting
            for the recipient to click it. Not verified, and not a failure.
        unknown (bool | Unset): ⛔⛔ We could not CHECK - which is not the same as *it failed*, and until W39-AM this
            response could not say the difference. Both were `verified: false`, so a credential-store blip reported every
            customer's Slack and webhook as broken.

            When this is true, `verified` retains its previous value and NOTHING may be concluded from the call. Show *"we
            could not check just now"*, never an error - the two sentences send the reader to two different systems and only
            one of them is theirs to fix.
        error (str | Unset): Safe to display - never contains a credential.
    """

    verified: bool | Unset = UNSET
    awaiting_confirmation: bool | Unset = UNSET
    unknown: bool | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verified = self.verified

        awaiting_confirmation = self.awaiting_confirmation

        unknown = self.unknown

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if verified is not UNSET:
            field_dict["verified"] = verified
        if awaiting_confirmation is not UNSET:
            field_dict["awaiting_confirmation"] = awaiting_confirmation
        if unknown is not UNSET:
            field_dict["unknown"] = unknown
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        verified = d.pop("verified", UNSET)

        awaiting_confirmation = d.pop("awaiting_confirmation", UNSET)

        unknown = d.pop("unknown", UNSET)

        error = d.pop("error", UNSET)

        verify_notification_connection_response_200 = cls(
            verified=verified,
            awaiting_confirmation=awaiting_confirmation,
            unknown=unknown,
            error=error,
        )

        verify_notification_connection_response_200.additional_properties = d
        return verify_notification_connection_response_200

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
