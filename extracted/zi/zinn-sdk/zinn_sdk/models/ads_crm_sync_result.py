from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsCrmSyncResult")


@_attrs_define
class AdsCrmSyncResult:
    """
    Attributes:
        read (int):
        stored (int):
        not_consented (int):
        unmapped (int):
        short_calls (int):
        no_click_id (int):
        more (bool):
        failure (str):
        skipped (str):
        list_changes (int | Unset): za-95: people who joined or left a CRM-fed Customer Match list (CSV uploads).
    """

    read: int
    stored: int
    not_consented: int
    unmapped: int
    short_calls: int
    no_click_id: int
    more: bool
    failure: str
    skipped: str
    list_changes: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        read = self.read

        stored = self.stored

        not_consented = self.not_consented

        unmapped = self.unmapped

        short_calls = self.short_calls

        no_click_id = self.no_click_id

        more = self.more

        failure = self.failure

        skipped = self.skipped

        list_changes = self.list_changes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "read": read,
                "stored": stored,
                "not_consented": not_consented,
                "unmapped": unmapped,
                "short_calls": short_calls,
                "no_click_id": no_click_id,
                "more": more,
                "failure": failure,
                "skipped": skipped,
            }
        )
        if list_changes is not UNSET:
            field_dict["list_changes"] = list_changes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        read = d.pop("read")

        stored = d.pop("stored")

        not_consented = d.pop("not_consented")

        unmapped = d.pop("unmapped")

        short_calls = d.pop("short_calls")

        no_click_id = d.pop("no_click_id")

        more = d.pop("more")

        failure = d.pop("failure")

        skipped = d.pop("skipped")

        list_changes = d.pop("list_changes", UNSET)

        ads_crm_sync_result = cls(
            read=read,
            stored=stored,
            not_consented=not_consented,
            unmapped=unmapped,
            short_calls=short_calls,
            no_click_id=no_click_id,
            more=more,
            failure=failure,
            skipped=skipped,
            list_changes=list_changes,
        )

        ads_crm_sync_result.additional_properties = d
        return ads_crm_sync_result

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
