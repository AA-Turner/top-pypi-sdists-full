from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_google_ads_audience_key import AdminGoogleAdsAudienceKey
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminGoogleAdsAudience")


@_attrs_define
class AdminGoogleAdsAudience:
    """
    Attributes:
        key (AdminGoogleAdsAudienceKey):
        label (str):
        last_status (str):
        local_size (int):
        description (str | Unset):
        resource_name (str | Unset):
        last_run_at (datetime.datetime | None | Unset):
        last_ok_at (datetime.datetime | None | Unset):
        last_error (str | Unset):
        added_last (int | Unset):
        removed_last (int | Unset):
        google_size_search (int | None | Unset):
        google_size_display (int | None | Unset):
        match_rate (int | None | Unset):
        upload_match_range (str | Unset):
        waiting (bool | Unset):
    """

    key: AdminGoogleAdsAudienceKey
    label: str
    last_status: str
    local_size: int
    description: str | Unset = UNSET
    resource_name: str | Unset = UNSET
    last_run_at: datetime.datetime | None | Unset = UNSET
    last_ok_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    added_last: int | Unset = UNSET
    removed_last: int | Unset = UNSET
    google_size_search: int | None | Unset = UNSET
    google_size_display: int | None | Unset = UNSET
    match_rate: int | None | Unset = UNSET
    upload_match_range: str | Unset = UNSET
    waiting: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        label = self.label

        last_status = self.last_status

        local_size = self.local_size

        description = self.description

        resource_name = self.resource_name

        last_run_at: None | str | Unset
        if isinstance(self.last_run_at, Unset):
            last_run_at = UNSET
        elif isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        last_ok_at: None | str | Unset
        if isinstance(self.last_ok_at, Unset):
            last_ok_at = UNSET
        elif isinstance(self.last_ok_at, datetime.datetime):
            last_ok_at = self.last_ok_at.isoformat()
        else:
            last_ok_at = self.last_ok_at

        last_error = self.last_error

        added_last = self.added_last

        removed_last = self.removed_last

        google_size_search: int | None | Unset
        if isinstance(self.google_size_search, Unset):
            google_size_search = UNSET
        else:
            google_size_search = self.google_size_search

        google_size_display: int | None | Unset
        if isinstance(self.google_size_display, Unset):
            google_size_display = UNSET
        else:
            google_size_display = self.google_size_display

        match_rate: int | None | Unset
        if isinstance(self.match_rate, Unset):
            match_rate = UNSET
        else:
            match_rate = self.match_rate

        upload_match_range = self.upload_match_range

        waiting = self.waiting

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "last_status": last_status,
                "local_size": local_size,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if resource_name is not UNSET:
            field_dict["resource_name"] = resource_name
        if last_run_at is not UNSET:
            field_dict["last_run_at"] = last_run_at
        if last_ok_at is not UNSET:
            field_dict["last_ok_at"] = last_ok_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if added_last is not UNSET:
            field_dict["added_last"] = added_last
        if removed_last is not UNSET:
            field_dict["removed_last"] = removed_last
        if google_size_search is not UNSET:
            field_dict["google_size_search"] = google_size_search
        if google_size_display is not UNSET:
            field_dict["google_size_display"] = google_size_display
        if match_rate is not UNSET:
            field_dict["match_rate"] = match_rate
        if upload_match_range is not UNSET:
            field_dict["upload_match_range"] = upload_match_range
        if waiting is not UNSET:
            field_dict["waiting"] = waiting

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = AdminGoogleAdsAudienceKey(d.pop("key"))

        label = d.pop("label")

        last_status = d.pop("last_status")

        local_size = d.pop("local_size")

        description = d.pop("description", UNSET)

        resource_name = d.pop("resource_name", UNSET)

        def _parse_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at", UNSET))

        def _parse_last_ok_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_ok_at = _parse_last_ok_at(d.pop("last_ok_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        added_last = d.pop("added_last", UNSET)

        removed_last = d.pop("removed_last", UNSET)

        def _parse_google_size_search(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        google_size_search = _parse_google_size_search(d.pop("google_size_search", UNSET))

        def _parse_google_size_display(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        google_size_display = _parse_google_size_display(d.pop("google_size_display", UNSET))

        def _parse_match_rate(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        match_rate = _parse_match_rate(d.pop("match_rate", UNSET))

        upload_match_range = d.pop("upload_match_range", UNSET)

        waiting = d.pop("waiting", UNSET)

        admin_google_ads_audience = cls(
            key=key,
            label=label,
            last_status=last_status,
            local_size=local_size,
            description=description,
            resource_name=resource_name,
            last_run_at=last_run_at,
            last_ok_at=last_ok_at,
            last_error=last_error,
            added_last=added_last,
            removed_last=removed_last,
            google_size_search=google_size_search,
            google_size_display=google_size_display,
            match_rate=match_rate,
            upload_match_range=upload_match_range,
            waiting=waiting,
        )

        admin_google_ads_audience.additional_properties = d
        return admin_google_ads_audience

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
