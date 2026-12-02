from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cms_target_auth_scheme import SiteCmsTargetAuthScheme
from ..models.site_cms_target_kind import SiteCmsTargetKind
from ..models.site_cms_target_preset import SiteCmsTargetPreset

if TYPE_CHECKING:
    from ..models.site_cms_target_field_map import SiteCmsTargetFieldMap


T = TypeVar("T", bound="SiteCmsTarget")


@_attrs_define
class SiteCmsTarget:
    """Where one site's posts go. ⛔ **No secret is ever returned, in any form** — not masked, not last-four.
    `has_credential` is a boolean and the only consumer of the value is the adapter making the call.

        Attributes:
            site_id (UUID):
            kind (SiteCmsTargetKind): Empty when nothing claims this site. For a site with no configured row this is the
                **derived** target — most WordPress sites on our own fleet need no configuration at all, because we hold a
                managed shell on the box.
            preset (SiteCmsTargetPreset):
            base_url (str): The CMS's API root. Empty for a target whose address is derived from the site (fleet WordPress,
                a connected Git repository).
            collection (str): The collection posts are created in — `posts` on Payload, a blog id on Shopify, a collection
                id on Webflow, the content directory on a Git target.
            auth_scheme (SiteCmsTargetAuthScheme):
            auth_header (str): For the `header` auth scheme — which header the key is sent in.
            field_map (SiteCmsTargetFieldMap): Renames, for a destination that spells our fields differently. ⛔ It
                **renames**; it never adds a capability. A field map cannot make a target able to carry a tag it has no field
                for.
            enabled (bool): A disabled target is skipped and reads as `needs_setup` — kept rather than deleted so pausing
                publishing to a site does not lose its set-up.
            has_credential (bool):
            capabilities (list[str]):
            detected_identity (str): What the destination said it was, last time it answered.
            last_probe_at (datetime.datetime | None):
            last_probe_reachable (bool | None): ⛔ `null` means **never probed**; `false` means probed and could not be
                reached. Those are different facts and a client must not render them the same.
            last_probe_code (str):
            last_probe_detail (str):
    """

    site_id: UUID
    kind: SiteCmsTargetKind
    preset: SiteCmsTargetPreset
    base_url: str
    collection: str
    auth_scheme: SiteCmsTargetAuthScheme
    auth_header: str
    field_map: SiteCmsTargetFieldMap
    enabled: bool
    has_credential: bool
    capabilities: list[str]
    detected_identity: str
    last_probe_at: datetime.datetime | None
    last_probe_reachable: bool | None
    last_probe_code: str
    last_probe_detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        kind = self.kind.value

        preset = self.preset.value

        base_url = self.base_url

        collection = self.collection

        auth_scheme = self.auth_scheme.value

        auth_header = self.auth_header

        field_map = self.field_map.to_dict()

        enabled = self.enabled

        has_credential = self.has_credential

        capabilities = self.capabilities

        detected_identity = self.detected_identity

        last_probe_at: None | str
        if isinstance(self.last_probe_at, datetime.datetime):
            last_probe_at = self.last_probe_at.isoformat()
        else:
            last_probe_at = self.last_probe_at

        last_probe_reachable: bool | None
        last_probe_reachable = self.last_probe_reachable

        last_probe_code = self.last_probe_code

        last_probe_detail = self.last_probe_detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "kind": kind,
                "preset": preset,
                "base_url": base_url,
                "collection": collection,
                "auth_scheme": auth_scheme,
                "auth_header": auth_header,
                "field_map": field_map,
                "enabled": enabled,
                "has_credential": has_credential,
                "capabilities": capabilities,
                "detected_identity": detected_identity,
                "last_probe_at": last_probe_at,
                "last_probe_reachable": last_probe_reachable,
                "last_probe_code": last_probe_code,
                "last_probe_detail": last_probe_detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cms_target_field_map import SiteCmsTargetFieldMap  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        kind = SiteCmsTargetKind(d.pop("kind"))

        preset = SiteCmsTargetPreset(d.pop("preset"))

        base_url = d.pop("base_url")

        collection = d.pop("collection")

        auth_scheme = SiteCmsTargetAuthScheme(d.pop("auth_scheme"))

        auth_header = d.pop("auth_header")

        field_map = SiteCmsTargetFieldMap.from_dict(d.pop("field_map"))

        enabled = d.pop("enabled")

        has_credential = d.pop("has_credential")

        capabilities = cast(list[str], d.pop("capabilities"))

        detected_identity = d.pop("detected_identity")

        def _parse_last_probe_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_probe_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_probe_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_probe_at = _parse_last_probe_at(d.pop("last_probe_at"))

        def _parse_last_probe_reachable(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        last_probe_reachable = _parse_last_probe_reachable(d.pop("last_probe_reachable"))

        last_probe_code = d.pop("last_probe_code")

        last_probe_detail = d.pop("last_probe_detail")

        site_cms_target = cls(
            site_id=site_id,
            kind=kind,
            preset=preset,
            base_url=base_url,
            collection=collection,
            auth_scheme=auth_scheme,
            auth_header=auth_header,
            field_map=field_map,
            enabled=enabled,
            has_credential=has_credential,
            capabilities=capabilities,
            detected_identity=detected_identity,
            last_probe_at=last_probe_at,
            last_probe_reachable=last_probe_reachable,
            last_probe_code=last_probe_code,
            last_probe_detail=last_probe_detail,
        )

        site_cms_target.additional_properties = d
        return site_cms_target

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
