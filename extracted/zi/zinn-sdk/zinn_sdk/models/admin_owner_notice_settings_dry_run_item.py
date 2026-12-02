from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_owner_notice_settings_dry_run_item_kind import AdminOwnerNoticeSettingsDryRunItemKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_owner_notice_settings_dry_run_item_by_switch import AdminOwnerNoticeSettingsDryRunItemBySwitch


T = TypeVar("T", bound="AdminOwnerNoticeSettingsDryRunItem")


@_attrs_define
class AdminOwnerNoticeSettingsDryRunItem:
    """
    Attributes:
        kind (AdminOwnerNoticeSettingsDryRunItemKind | Unset):
        trial_id (str | Unset):
        org_id (str | Unset): The org's uuid; empty for the batched business_live message (see org_ids).
        items (int | Unset): business_live only: how many events the message covers.
        by_switch (AdminOwnerNoticeSettingsDryRunItemBySwitch | Unset): business_live only: events per switch.
        org_ids (list[UUID] | Unset): business_live only: every customer the message names.
        lines (list[str] | Unset): business_live only: the message body, line by line (capped).
        subject (str | Unset):
        channels (list[str] | Unset):
        test (bool | Unset):
    """

    kind: AdminOwnerNoticeSettingsDryRunItemKind | Unset = UNSET
    trial_id: str | Unset = UNSET
    org_id: str | Unset = UNSET
    items: int | Unset = UNSET
    by_switch: AdminOwnerNoticeSettingsDryRunItemBySwitch | Unset = UNSET
    org_ids: list[UUID] | Unset = UNSET
    lines: list[str] | Unset = UNSET
    subject: str | Unset = UNSET
    channels: list[str] | Unset = UNSET
    test: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        trial_id = self.trial_id

        org_id = self.org_id

        items = self.items

        by_switch: dict[str, Any] | Unset = UNSET
        if not isinstance(self.by_switch, Unset):
            by_switch = self.by_switch.to_dict()

        org_ids: list[str] | Unset = UNSET
        if not isinstance(self.org_ids, Unset):
            org_ids = []
            for org_ids_item_data in self.org_ids:
                org_ids_item = str(org_ids_item_data)
                org_ids.append(org_ids_item)

        lines: list[str] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = self.lines

        subject = self.subject

        channels: list[str] | Unset = UNSET
        if not isinstance(self.channels, Unset):
            channels = self.channels

        test = self.test

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if kind is not UNSET:
            field_dict["kind"] = kind
        if trial_id is not UNSET:
            field_dict["trial_id"] = trial_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if items is not UNSET:
            field_dict["items"] = items
        if by_switch is not UNSET:
            field_dict["by_switch"] = by_switch
        if org_ids is not UNSET:
            field_dict["org_ids"] = org_ids
        if lines is not UNSET:
            field_dict["lines"] = lines
        if subject is not UNSET:
            field_dict["subject"] = subject
        if channels is not UNSET:
            field_dict["channels"] = channels
        if test is not UNSET:
            field_dict["test"] = test

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_owner_notice_settings_dry_run_item_by_switch import (
            AdminOwnerNoticeSettingsDryRunItemBySwitch,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _kind = d.pop("kind", UNSET)
        kind: AdminOwnerNoticeSettingsDryRunItemKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AdminOwnerNoticeSettingsDryRunItemKind(_kind)

        trial_id = d.pop("trial_id", UNSET)

        org_id = d.pop("org_id", UNSET)

        items = d.pop("items", UNSET)

        _by_switch = d.pop("by_switch", UNSET)
        by_switch: AdminOwnerNoticeSettingsDryRunItemBySwitch | Unset
        if isinstance(_by_switch, Unset):
            by_switch = UNSET
        else:
            by_switch = AdminOwnerNoticeSettingsDryRunItemBySwitch.from_dict(_by_switch)

        _org_ids = d.pop("org_ids", UNSET)
        org_ids: list[UUID] | Unset = UNSET
        if _org_ids is not UNSET:
            org_ids = []
            for org_ids_item_data in _org_ids:
                org_ids_item = UUID(org_ids_item_data)

                org_ids.append(org_ids_item)

        lines = cast(list[str], d.pop("lines", UNSET))

        subject = d.pop("subject", UNSET)

        channels = cast(list[str], d.pop("channels", UNSET))

        test = d.pop("test", UNSET)

        admin_owner_notice_settings_dry_run_item = cls(
            kind=kind,
            trial_id=trial_id,
            org_id=org_id,
            items=items,
            by_switch=by_switch,
            org_ids=org_ids,
            lines=lines,
            subject=subject,
            channels=channels,
            test=test,
        )

        admin_owner_notice_settings_dry_run_item.additional_properties = d
        return admin_owner_notice_settings_dry_run_item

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
