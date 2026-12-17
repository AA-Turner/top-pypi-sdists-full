from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingColdEnrolResult")


@_attrs_define
class EmailMarketingColdEnrolResult:
    """
    Attributes:
        added (int):
        already_enrolled (int):
        suppressed (int):
        invalid (int): Leads the address check found invalid; they are never enrolled (P5-026).
        bought_google_signin (int): Leads bought through Find leads that were not enrolled because every mailbox on the
            sequence is connected with Sign in with Google; bought leads are never sent through the Google sign-in (connect
            an SMTP or Microsoft mailbox to email them).
    """

    added: int
    already_enrolled: int
    suppressed: int
    invalid: int
    bought_google_signin: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        added = self.added

        already_enrolled = self.already_enrolled

        suppressed = self.suppressed

        invalid = self.invalid

        bought_google_signin = self.bought_google_signin

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "added": added,
                "already_enrolled": already_enrolled,
                "suppressed": suppressed,
                "invalid": invalid,
                "bought_google_signin": bought_google_signin,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        added = d.pop("added")

        already_enrolled = d.pop("already_enrolled")

        suppressed = d.pop("suppressed")

        invalid = d.pop("invalid")

        bought_google_signin = d.pop("bought_google_signin")

        email_marketing_cold_enrol_result = cls(
            added=added,
            already_enrolled=already_enrolled,
            suppressed=suppressed,
            invalid=invalid,
            bought_google_signin=bought_google_signin,
        )

        email_marketing_cold_enrol_result.additional_properties = d
        return email_marketing_cold_enrol_result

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
