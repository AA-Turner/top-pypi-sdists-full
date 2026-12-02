from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cleanup_board_scheduled_item_kind import SiteCleanupBoardScheduledItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCleanupBoardScheduledItem")


@_attrs_define
class SiteCleanupBoardScheduledItem:
    """
    Attributes:
        id (UUID):
        kind (SiteCleanupBoardScheduledItemKind):
        org_id (UUID):
        label (str):
        extended_days (int):
        purge_at (datetime.datetime | None):
        notice_14_sent_at (datetime.datetime | None | Unset):
        notice_3_sent_at (datetime.datetime | None | Unset):
        extended_by (str | Unset):
        last_outcome (str | Unset):
    """

    id: UUID
    kind: SiteCleanupBoardScheduledItemKind
    org_id: UUID
    label: str
    extended_days: int
    purge_at: datetime.datetime | None
    notice_14_sent_at: datetime.datetime | None | Unset = UNSET
    notice_3_sent_at: datetime.datetime | None | Unset = UNSET
    extended_by: str | Unset = UNSET
    last_outcome: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        org_id = str(self.org_id)

        label = self.label

        extended_days = self.extended_days

        purge_at: None | str
        if isinstance(self.purge_at, datetime.datetime):
            purge_at = self.purge_at.isoformat()
        else:
            purge_at = self.purge_at

        notice_14_sent_at: None | str | Unset
        if isinstance(self.notice_14_sent_at, Unset):
            notice_14_sent_at = UNSET
        elif isinstance(self.notice_14_sent_at, datetime.datetime):
            notice_14_sent_at = self.notice_14_sent_at.isoformat()
        else:
            notice_14_sent_at = self.notice_14_sent_at

        notice_3_sent_at: None | str | Unset
        if isinstance(self.notice_3_sent_at, Unset):
            notice_3_sent_at = UNSET
        elif isinstance(self.notice_3_sent_at, datetime.datetime):
            notice_3_sent_at = self.notice_3_sent_at.isoformat()
        else:
            notice_3_sent_at = self.notice_3_sent_at

        extended_by = self.extended_by

        last_outcome = self.last_outcome

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "org_id": org_id,
                "label": label,
                "extended_days": extended_days,
                "purge_at": purge_at,
            }
        )
        if notice_14_sent_at is not UNSET:
            field_dict["notice_14_sent_at"] = notice_14_sent_at
        if notice_3_sent_at is not UNSET:
            field_dict["notice_3_sent_at"] = notice_3_sent_at
        if extended_by is not UNSET:
            field_dict["extended_by"] = extended_by
        if last_outcome is not UNSET:
            field_dict["last_outcome"] = last_outcome

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SiteCleanupBoardScheduledItemKind(d.pop("kind"))

        org_id = UUID(d.pop("org_id"))

        label = d.pop("label")

        extended_days = d.pop("extended_days")

        def _parse_purge_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purge_at_type_0 = datetime.datetime.fromisoformat(data)

                return purge_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        purge_at = _parse_purge_at(d.pop("purge_at"))

        def _parse_notice_14_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notice_14_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return notice_14_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        notice_14_sent_at = _parse_notice_14_sent_at(d.pop("notice_14_sent_at", UNSET))

        def _parse_notice_3_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notice_3_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return notice_3_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        notice_3_sent_at = _parse_notice_3_sent_at(d.pop("notice_3_sent_at", UNSET))

        extended_by = d.pop("extended_by", UNSET)

        last_outcome = d.pop("last_outcome", UNSET)

        site_cleanup_board_scheduled_item = cls(
            id=id,
            kind=kind,
            org_id=org_id,
            label=label,
            extended_days=extended_days,
            purge_at=purge_at,
            notice_14_sent_at=notice_14_sent_at,
            notice_3_sent_at=notice_3_sent_at,
            extended_by=extended_by,
            last_outcome=last_outcome,
        )

        site_cleanup_board_scheduled_item.additional_properties = d
        return site_cleanup_board_scheduled_item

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
