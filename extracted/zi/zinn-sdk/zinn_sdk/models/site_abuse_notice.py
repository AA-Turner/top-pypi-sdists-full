from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.abuse_appeal import AbuseAppeal


T = TypeVar("T", bound="SiteAbuseNotice")


@_attrs_define
class SiteAbuseNotice:
    """
    Attributes:
        suspended_for_abuse (bool):
        category (str | Unset):
        summary (str | Unset):
        notified_at (datetime.datetime | None | Unset):
        appeal (AbuseAppeal | None | Unset):
    """

    suspended_for_abuse: bool
    category: str | Unset = UNSET
    summary: str | Unset = UNSET
    notified_at: datetime.datetime | None | Unset = UNSET
    appeal: AbuseAppeal | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.abuse_appeal import AbuseAppeal  # noqa: PLC0415

        suspended_for_abuse = self.suspended_for_abuse

        category = self.category

        summary = self.summary

        notified_at: None | str | Unset
        if isinstance(self.notified_at, Unset):
            notified_at = UNSET
        elif isinstance(self.notified_at, datetime.datetime):
            notified_at = self.notified_at.isoformat()
        else:
            notified_at = self.notified_at

        appeal: dict[str, Any] | None | Unset
        if isinstance(self.appeal, Unset):
            appeal = UNSET
        elif isinstance(self.appeal, AbuseAppeal):
            appeal = self.appeal.to_dict()
        else:
            appeal = self.appeal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "suspended_for_abuse": suspended_for_abuse,
            }
        )
        if category is not UNSET:
            field_dict["category"] = category
        if summary is not UNSET:
            field_dict["summary"] = summary
        if notified_at is not UNSET:
            field_dict["notified_at"] = notified_at
        if appeal is not UNSET:
            field_dict["appeal"] = appeal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.abuse_appeal import AbuseAppeal  # noqa: PLC0415

        d = dict(src_dict)
        suspended_for_abuse = d.pop("suspended_for_abuse")

        category = d.pop("category", UNSET)

        summary = d.pop("summary", UNSET)

        def _parse_notified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        notified_at = _parse_notified_at(d.pop("notified_at", UNSET))

        def _parse_appeal(data: object) -> AbuseAppeal | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                appeal_type_0 = AbuseAppeal.from_dict(data)

                return appeal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AbuseAppeal | None | Unset, data)

        appeal = _parse_appeal(d.pop("appeal", UNSET))

        site_abuse_notice = cls(
            suspended_for_abuse=suspended_for_abuse,
            category=category,
            summary=summary,
            notified_at=notified_at,
            appeal=appeal,
        )

        site_abuse_notice.additional_properties = d
        return site_abuse_notice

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
