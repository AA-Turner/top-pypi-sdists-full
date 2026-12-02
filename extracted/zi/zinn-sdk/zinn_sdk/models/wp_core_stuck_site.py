from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WpCoreStuckSite")


@_attrs_define
class WpCoreStuckSite:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str):
        target (str): The release the site should have reached.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        behind_since (datetime.datetime | None | Unset):
        failure (str | Unset): The `error_code` WordPress stored in `auto_core_update_failed` (`failed` when it stored
            none); empty when WordPress recorded no failure (e.g. it could not take its update lock).
        checked_at (datetime.datetime | None | Unset):
    """

    site_id: UUID
    domain: str
    target: str
    org_id: UUID | Unset = UNSET
    behind_since: datetime.datetime | None | Unset = UNSET
    failure: str | Unset = UNSET
    checked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        domain = self.domain

        target = self.target

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        behind_since: None | str | Unset
        if isinstance(self.behind_since, Unset):
            behind_since = UNSET
        elif isinstance(self.behind_since, datetime.datetime):
            behind_since = self.behind_since.isoformat()
        else:
            behind_since = self.behind_since

        failure = self.failure

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "siteId": site_id,
                "domain": domain,
                "target": target,
            }
        )
        if org_id is not UNSET:
            field_dict["orgId"] = org_id
        if behind_since is not UNSET:
            field_dict["behindSince"] = behind_since
        if failure is not UNSET:
            field_dict["failure"] = failure
        if checked_at is not UNSET:
            field_dict["checkedAt"] = checked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("siteId"))

        domain = d.pop("domain")

        target = d.pop("target")

        _org_id = d.pop("orgId", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        def _parse_behind_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                behind_since_type_0 = datetime.datetime.fromisoformat(data)

                return behind_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        behind_since = _parse_behind_since(d.pop("behindSince", UNSET))

        failure = d.pop("failure", UNSET)

        def _parse_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        checked_at = _parse_checked_at(d.pop("checkedAt", UNSET))

        wp_core_stuck_site = cls(
            site_id=site_id,
            domain=domain,
            target=target,
            org_id=org_id,
            behind_since=behind_since,
            failure=failure,
            checked_at=checked_at,
        )

        wp_core_stuck_site.additional_properties = d
        return wp_core_stuck_site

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
