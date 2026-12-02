from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.external_site_backup import ExternalSiteBackup


T = TypeVar("T", bound="ExternalSite")


@_attrs_define
class ExternalSite:
    """
    Attributes:
        site_id (UUID):
        primary_domain (str):
        name (str):
        is_external (bool): Always true here. The same site appears in `/v1/sites` badged External.
        base_url (str): The address we publish to, including any path (e.g. `https://example.com/blog`).
        backup (ExternalSiteBackup): Whether we can back this site up, and whether we can put it back. Served on the
            list so a screen showing a customer's whole external estate makes one request rather than one per row.
        reachable (bool | None | Unset): What the last check found. **`null` means we have not checked**, which is not
            the same as "it does not work" — an unchecked site is never rendered as broken.
        checked_at (datetime.datetime | None | Unset):
        detail (str | Unset): What the site said last time, verbatim. Shown on the site's own screen.
        detected_identity (str | Unset):
    """

    site_id: UUID
    primary_domain: str
    name: str
    is_external: bool
    base_url: str
    backup: ExternalSiteBackup
    reachable: bool | None | Unset = UNSET
    checked_at: datetime.datetime | None | Unset = UNSET
    detail: str | Unset = UNSET
    detected_identity: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        name = self.name

        is_external = self.is_external

        base_url = self.base_url

        backup = self.backup.to_dict()

        reachable: bool | None | Unset
        if isinstance(self.reachable, Unset):
            reachable = UNSET
        else:
            reachable = self.reachable

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        detail = self.detail

        detected_identity = self.detected_identity

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "name": name,
                "is_external": is_external,
                "base_url": base_url,
                "backup": backup,
            }
        )
        if reachable is not UNSET:
            field_dict["reachable"] = reachable
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at
        if detail is not UNSET:
            field_dict["detail"] = detail
        if detected_identity is not UNSET:
            field_dict["detected_identity"] = detected_identity

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.external_site_backup import ExternalSiteBackup  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        name = d.pop("name")

        is_external = d.pop("is_external")

        base_url = d.pop("base_url")

        backup = ExternalSiteBackup.from_dict(d.pop("backup"))

        def _parse_reachable(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        reachable = _parse_reachable(d.pop("reachable", UNSET))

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

        checked_at = _parse_checked_at(d.pop("checked_at", UNSET))

        detail = d.pop("detail", UNSET)

        detected_identity = d.pop("detected_identity", UNSET)

        external_site = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            name=name,
            is_external=is_external,
            base_url=base_url,
            backup=backup,
            reachable=reachable,
            checked_at=checked_at,
            detail=detail,
            detected_identity=detected_identity,
        )

        external_site.additional_properties = d
        return external_site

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
