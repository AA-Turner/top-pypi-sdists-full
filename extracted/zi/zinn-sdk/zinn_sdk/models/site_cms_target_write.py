from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cms_target_write_auth_scheme import SiteCmsTargetWriteAuthScheme
from ..models.site_cms_target_write_kind import SiteCmsTargetWriteKind
from ..models.site_cms_target_write_preset import SiteCmsTargetWritePreset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cms_target_write_field_map import SiteCmsTargetWriteFieldMap


T = TypeVar("T", bound="SiteCmsTargetWrite")


@_attrs_define
class SiteCmsTargetWrite:
    """
    Attributes:
        kind (SiteCmsTargetWriteKind):
        preset (SiteCmsTargetWritePreset | Unset):
        base_url (str | Unset):
        collection (str | Unset):
        auth_scheme (SiteCmsTargetWriteAuthScheme | Unset):
        auth_header (str | Unset):
        field_map (SiteCmsTargetWriteFieldMap | Unset):
        enabled (bool | Unset):  Default: True.
        secret (str | Unset): The API key. ⛔ Write-only, and **omitting it keeps the credential you already have**
            rather than clearing it. It is written to Vault before the row is saved, and the row is only saved if that
            succeeded.
    """

    kind: SiteCmsTargetWriteKind
    preset: SiteCmsTargetWritePreset | Unset = UNSET
    base_url: str | Unset = UNSET
    collection: str | Unset = UNSET
    auth_scheme: SiteCmsTargetWriteAuthScheme | Unset = UNSET
    auth_header: str | Unset = UNSET
    field_map: SiteCmsTargetWriteFieldMap | Unset = UNSET
    enabled: bool | Unset = True
    secret: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        preset: str | Unset = UNSET
        if not isinstance(self.preset, Unset):
            preset = self.preset.value

        base_url = self.base_url

        collection = self.collection

        auth_scheme: str | Unset = UNSET
        if not isinstance(self.auth_scheme, Unset):
            auth_scheme = self.auth_scheme.value

        auth_header = self.auth_header

        field_map: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_map, Unset):
            field_map = self.field_map.to_dict()

        enabled = self.enabled

        secret = self.secret

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if preset is not UNSET:
            field_dict["preset"] = preset
        if base_url is not UNSET:
            field_dict["base_url"] = base_url
        if collection is not UNSET:
            field_dict["collection"] = collection
        if auth_scheme is not UNSET:
            field_dict["auth_scheme"] = auth_scheme
        if auth_header is not UNSET:
            field_dict["auth_header"] = auth_header
        if field_map is not UNSET:
            field_dict["field_map"] = field_map
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if secret is not UNSET:
            field_dict["secret"] = secret

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cms_target_write_field_map import SiteCmsTargetWriteFieldMap  # noqa: PLC0415

        d = dict(src_dict)
        kind = SiteCmsTargetWriteKind(d.pop("kind"))

        _preset = d.pop("preset", UNSET)
        preset: SiteCmsTargetWritePreset | Unset
        if isinstance(_preset, Unset):
            preset = UNSET
        else:
            preset = SiteCmsTargetWritePreset(_preset)

        base_url = d.pop("base_url", UNSET)

        collection = d.pop("collection", UNSET)

        _auth_scheme = d.pop("auth_scheme", UNSET)
        auth_scheme: SiteCmsTargetWriteAuthScheme | Unset
        if isinstance(_auth_scheme, Unset):
            auth_scheme = UNSET
        else:
            auth_scheme = SiteCmsTargetWriteAuthScheme(_auth_scheme)

        auth_header = d.pop("auth_header", UNSET)

        _field_map = d.pop("field_map", UNSET)
        field_map: SiteCmsTargetWriteFieldMap | Unset
        if isinstance(_field_map, Unset):
            field_map = UNSET
        else:
            field_map = SiteCmsTargetWriteFieldMap.from_dict(_field_map)

        enabled = d.pop("enabled", UNSET)

        secret = d.pop("secret", UNSET)

        site_cms_target_write = cls(
            kind=kind,
            preset=preset,
            base_url=base_url,
            collection=collection,
            auth_scheme=auth_scheme,
            auth_header=auth_header,
            field_map=field_map,
            enabled=enabled,
            secret=secret,
        )

        site_cms_target_write.additional_properties = d
        return site_cms_target_write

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
