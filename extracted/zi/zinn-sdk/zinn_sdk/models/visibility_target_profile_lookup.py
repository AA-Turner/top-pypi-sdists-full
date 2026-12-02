from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_target_profile_lookup_status import VisibilityTargetProfileLookupStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisibilityTargetProfileLookup")


@_attrs_define
class VisibilityTargetProfileLookup:
    """The last review-profile search's state. Empty when none was ever run.

    Attributes:
        status (VisibilityTargetProfileLookupStatus | Unset):
        query (str | Unset):
        location (str | Unset):
        at (datetime.datetime | Unset):
        error (str | Unset): A sentence for the customer when the search failed.
    """

    status: VisibilityTargetProfileLookupStatus | Unset = UNSET
    query: str | Unset = UNSET
    location: str | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        query = self.query

        location = self.location

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if status is not UNSET:
            field_dict["status"] = status
        if query is not UNSET:
            field_dict["query"] = query
        if location is not UNSET:
            field_dict["location"] = location
        if at is not UNSET:
            field_dict["at"] = at
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _status = d.pop("status", UNSET)
        status: VisibilityTargetProfileLookupStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = VisibilityTargetProfileLookupStatus(_status)

        query = d.pop("query", UNSET)

        location = d.pop("location", UNSET)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        error = d.pop("error", UNSET)

        visibility_target_profile_lookup = cls(
            status=status,
            query=query,
            location=location,
            at=at,
            error=error,
        )

        visibility_target_profile_lookup.additional_properties = d
        return visibility_target_profile_lookup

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
