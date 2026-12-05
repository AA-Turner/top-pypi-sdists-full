from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareVerdictsBodyReportItem")


@_attrs_define
class PostLeadStoreShareVerdictsBodyReportItem:
    """
    Attributes:
        hash_ (str):
        status (str): ZeroBounce's raw status (valid, invalid, catch-all, unknown, spamtrap, abuse, do_not_mail).
        sub_status (str | Unset):
        checked_at (datetime.datetime | Unset): When the check ran; omitted = now.
    """

    hash_: str
    status: str
    sub_status: str | Unset = UNSET
    checked_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hash_ = self.hash_

        status = self.status

        sub_status = self.sub_status

        checked_at: str | Unset = UNSET
        if not isinstance(self.checked_at, Unset):
            checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hash": hash_,
                "status": status,
            }
        )
        if sub_status is not UNSET:
            field_dict["sub_status"] = sub_status
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hash_ = d.pop("hash")

        status = d.pop("status")

        sub_status = d.pop("sub_status", UNSET)

        _checked_at = d.pop("checked_at", UNSET)
        checked_at: datetime.datetime | Unset
        if isinstance(_checked_at, Unset):
            checked_at = UNSET
        else:
            checked_at = datetime.datetime.fromisoformat(_checked_at)

        post_lead_store_share_verdicts_body_report_item = cls(
            hash_=hash_,
            status=status,
            sub_status=sub_status,
            checked_at=checked_at,
        )

        post_lead_store_share_verdicts_body_report_item.additional_properties = d
        return post_lead_store_share_verdicts_body_report_item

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
