from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.rival_last_status import RivalLastStatus
from ..models.rival_source import RivalSource
from ..models.rival_tier import RivalTier

T = TypeVar("T", bound="Rival")


@_attrs_define
class Rival:
    """One competitor plugin the rival release watch follows (platform data).

    Attributes:
        id (UUID):
        name (str):
        our_products (list[str]): Keys of our products this rival competes with.
        source (RivalSource):
        tier (RivalTier):
        wporg_slug (str):
        changelog_url (str):
        heading_prefix (str): Vendor pages only - a release heading must start with this text.
        active (bool): `false` = paused: listed, not read.
        link (str): Where a person reads this rival's changelog.
        last_status (RivalLastStatus):
        last_error (str): Why the last check failed
        last_checked_at (datetime.datetime | None):
        last_attempted_at (datetime.datetime | None):
        last_version_seen (str):
        created_at (datetime.datetime):
    """

    id: UUID
    name: str
    our_products: list[str]
    source: RivalSource
    tier: RivalTier
    wporg_slug: str
    changelog_url: str
    heading_prefix: str
    active: bool
    link: str
    last_status: RivalLastStatus
    last_error: str
    last_checked_at: datetime.datetime | None
    last_attempted_at: datetime.datetime | None
    last_version_seen: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        our_products = self.our_products

        source = self.source.value

        tier = self.tier.value

        wporg_slug = self.wporg_slug

        changelog_url = self.changelog_url

        heading_prefix = self.heading_prefix

        active = self.active

        link = self.link

        last_status = self.last_status.value

        last_error = self.last_error

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_attempted_at: None | str
        if isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_version_seen = self.last_version_seen

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "our_products": our_products,
                "source": source,
                "tier": tier,
                "wporg_slug": wporg_slug,
                "changelog_url": changelog_url,
                "heading_prefix": heading_prefix,
                "active": active,
                "link": link,
                "last_status": last_status,
                "last_error": last_error,
                "last_checked_at": last_checked_at,
                "last_attempted_at": last_attempted_at,
                "last_version_seen": last_version_seen,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        our_products = cast(list[str], d.pop("our_products"))

        source = RivalSource(d.pop("source"))

        tier = RivalTier(d.pop("tier"))

        wporg_slug = d.pop("wporg_slug")

        changelog_url = d.pop("changelog_url")

        heading_prefix = d.pop("heading_prefix")

        active = d.pop("active")

        link = d.pop("link")

        last_status = RivalLastStatus(d.pop("last_status"))

        last_error = d.pop("last_error")

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at"))

        last_version_seen = d.pop("last_version_seen")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        rival = cls(
            id=id,
            name=name,
            our_products=our_products,
            source=source,
            tier=tier,
            wporg_slug=wporg_slug,
            changelog_url=changelog_url,
            heading_prefix=heading_prefix,
            active=active,
            link=link,
            last_status=last_status,
            last_error=last_error,
            last_checked_at=last_checked_at,
            last_attempted_at=last_attempted_at,
            last_version_seen=last_version_seen,
            created_at=created_at,
        )

        rival.additional_properties = d
        return rival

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
