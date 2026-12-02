from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ExternalSiteRemoval")


@_attrs_define
class ExternalSiteRemoval:
    """
    Attributes:
        site_id (UUID):
        primary_domain (str):
        charges_stopped (int): Monthly add-on charges for this site that were stopped.
        backups_kept_until (datetime.datetime | None): When the newest archive we hold for the site is deleted by
            retention; null if none.
    """

    site_id: UUID
    primary_domain: str
    charges_stopped: int
    backups_kept_until: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        charges_stopped = self.charges_stopped

        backups_kept_until: None | str
        if isinstance(self.backups_kept_until, datetime.datetime):
            backups_kept_until = self.backups_kept_until.isoformat()
        else:
            backups_kept_until = self.backups_kept_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "charges_stopped": charges_stopped,
                "backups_kept_until": backups_kept_until,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        charges_stopped = d.pop("charges_stopped")

        def _parse_backups_kept_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                backups_kept_until_type_0 = datetime.datetime.fromisoformat(data)

                return backups_kept_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        backups_kept_until = _parse_backups_kept_until(d.pop("backups_kept_until"))

        external_site_removal = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            charges_stopped=charges_stopped,
            backups_kept_until=backups_kept_until,
        )

        external_site_removal.additional_properties = d
        return external_site_removal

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
