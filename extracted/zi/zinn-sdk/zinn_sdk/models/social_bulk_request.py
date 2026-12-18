from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_bulk_request_blank_time import SocialBulkRequestBlankTime
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialBulkRequest")


@_attrs_define
class SocialBulkRequest:
    """
    Attributes:
        csv (str): The CSV file text, header row first.
        org_id (UUID | Unset):
        timezone (str | Unset): IANA zone for a time with no offset when the row has no timezone column. Default: 'UTC'.
        blank_time (SocialBulkRequestBlankTime | Unset): What a row with no time becomes, the next free queue slot or a
            draft. Default: SocialBulkRequestBlankTime.QUEUE.
        dry_run (bool | Unset):  Default: True.
    """

    csv: str
    org_id: UUID | Unset = UNSET
    timezone: str | Unset = "UTC"
    blank_time: SocialBulkRequestBlankTime | Unset = SocialBulkRequestBlankTime.QUEUE
    dry_run: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        csv = self.csv

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        timezone = self.timezone

        blank_time: str | Unset = UNSET
        if not isinstance(self.blank_time, Unset):
            blank_time = self.blank_time.value

        dry_run = self.dry_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "csv": csv,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if blank_time is not UNSET:
            field_dict["blank_time"] = blank_time
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        csv = d.pop("csv")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        timezone = d.pop("timezone", UNSET)

        _blank_time = d.pop("blank_time", UNSET)
        blank_time: SocialBulkRequestBlankTime | Unset
        if isinstance(_blank_time, Unset):
            blank_time = UNSET
        else:
            blank_time = SocialBulkRequestBlankTime(_blank_time)

        dry_run = d.pop("dry_run", UNSET)

        social_bulk_request = cls(
            csv=csv,
            org_id=org_id,
            timezone=timezone,
            blank_time=blank_time,
            dry_run=dry_run,
        )

        social_bulk_request.additional_properties = d
        return social_bulk_request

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
