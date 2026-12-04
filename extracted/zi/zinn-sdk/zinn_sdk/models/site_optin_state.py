from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_optin_state_changed_via import SiteOptinStateChangedVia
from ..models.site_optin_state_mode import SiteOptinStateMode

T = TypeVar("T", bound="SiteOptinState")


@_attrs_define
class SiteOptinState:
    """
    Attributes:
        site_id (UUID):
        enabled (bool): Whether the box shows right now.
        mode (SiteOptinStateMode):
        category (str):
        notice_sent_at (datetime.datetime | None):
        changed_via (SiteOptinStateChangedVia):
        updated_at (datetime.datetime | None):
    """

    site_id: UUID
    enabled: bool
    mode: SiteOptinStateMode
    category: str
    notice_sent_at: datetime.datetime | None
    changed_via: SiteOptinStateChangedVia
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        enabled = self.enabled

        mode = self.mode.value

        category = self.category

        notice_sent_at: None | str
        if isinstance(self.notice_sent_at, datetime.datetime):
            notice_sent_at = self.notice_sent_at.isoformat()
        else:
            notice_sent_at = self.notice_sent_at

        changed_via = self.changed_via.value

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "enabled": enabled,
                "mode": mode,
                "category": category,
                "notice_sent_at": notice_sent_at,
                "changed_via": changed_via,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        enabled = d.pop("enabled")

        mode = SiteOptinStateMode(d.pop("mode"))

        category = d.pop("category")

        def _parse_notice_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notice_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return notice_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        notice_sent_at = _parse_notice_sent_at(d.pop("notice_sent_at"))

        changed_via = SiteOptinStateChangedVia(d.pop("changed_via"))

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        site_optin_state = cls(
            site_id=site_id,
            enabled=enabled,
            mode=mode,
            category=category,
            notice_sent_at=notice_sent_at,
            changed_via=changed_via,
            updated_at=updated_at,
        )

        site_optin_state.additional_properties = d
        return site_optin_state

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
