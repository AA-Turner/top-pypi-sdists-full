from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_abuse_identity_ban_create_reason_code import AdminAbuseIdentityBanCreateReasonCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAbuseIdentityBanCreate")


@_attrs_define
class AdminAbuseIdentityBanCreate:
    """At least one of `emails` or `payer_ids`. The values are hashed on arrival and never returned.

    Attributes:
        reason_code (AdminAbuseIdentityBanCreateReasonCode):
        reason (str):
        emails (list[str] | Unset):
        payer_ids (list[str] | Unset):
        label (str | Unset): Staff's name for the person (e.g. the V1 customer number).
    """

    reason_code: AdminAbuseIdentityBanCreateReasonCode
    reason: str
    emails: list[str] | Unset = UNSET
    payer_ids: list[str] | Unset = UNSET
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason_code = self.reason_code.value

        reason = self.reason

        emails: list[str] | Unset = UNSET
        if not isinstance(self.emails, Unset):
            emails = self.emails

        payer_ids: list[str] | Unset = UNSET
        if not isinstance(self.payer_ids, Unset):
            payer_ids = self.payer_ids

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason_code": reason_code,
                "reason": reason,
            }
        )
        if emails is not UNSET:
            field_dict["emails"] = emails
        if payer_ids is not UNSET:
            field_dict["payer_ids"] = payer_ids
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason_code = AdminAbuseIdentityBanCreateReasonCode(d.pop("reason_code"))

        reason = d.pop("reason")

        emails = cast(list[str], d.pop("emails", UNSET))

        payer_ids = cast(list[str], d.pop("payer_ids", UNSET))

        label = d.pop("label", UNSET)

        admin_abuse_identity_ban_create = cls(
            reason_code=reason_code,
            reason=reason,
            emails=emails,
            payer_ids=payer_ids,
            label=label,
        )

        admin_abuse_identity_ban_create.additional_properties = d
        return admin_abuse_identity_ban_create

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
