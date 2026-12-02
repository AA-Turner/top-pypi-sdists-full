from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteMediaOffloadWrite")


@_attrs_define
class SiteMediaOffloadWrite:
    """
    Attributes:
        bucket_id (None | Unset | UUID): Which bucket to use. Omit to use the organisation's own, provisioning one on
            first use. Changing this on a live offload is refused.
        enabled (bool | Unset): Pause or resume a paired site. Ignored before the plugin has paired.
        rewrite_urls (bool | Unset):
        delete_local (bool | Unset):
        prefix (str | Unset): The folder the site's media is written under. Empty means the site's default folder. In
            storage we host this must stay inside the site's own folder (`sites/<site id>/`); anything else answers `422`
            with refusal key `refusal.objectstorage.prefixOutsideSiteFolder`. A customer's own bucket accepts any valid
            folder.
        custom_domain (str | Unset): A media domain of the site's own, replacing the shared Zinn® hostname. Must be
            `https://` and a bare domain with no path. Send `""` to clear it.
            Required to turn on URL rewriting for a footprint-free site, which never uses the shared hostname.
    """

    bucket_id: None | Unset | UUID = UNSET
    enabled: bool | Unset = UNSET
    rewrite_urls: bool | Unset = UNSET
    delete_local: bool | Unset = UNSET
    prefix: str | Unset = UNSET
    custom_domain: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        bucket_id: None | str | Unset
        if isinstance(self.bucket_id, Unset):
            bucket_id = UNSET
        elif isinstance(self.bucket_id, UUID):
            bucket_id = str(self.bucket_id)
        else:
            bucket_id = self.bucket_id

        enabled = self.enabled

        rewrite_urls = self.rewrite_urls

        delete_local = self.delete_local

        prefix = self.prefix

        custom_domain = self.custom_domain

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if bucket_id is not UNSET:
            field_dict["bucket_id"] = bucket_id
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if rewrite_urls is not UNSET:
            field_dict["rewrite_urls"] = rewrite_urls
        if delete_local is not UNSET:
            field_dict["delete_local"] = delete_local
        if prefix is not UNSET:
            field_dict["prefix"] = prefix
        if custom_domain is not UNSET:
            field_dict["custom_domain"] = custom_domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_bucket_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                bucket_id_type_0 = UUID(data)

                return bucket_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        bucket_id = _parse_bucket_id(d.pop("bucket_id", UNSET))

        enabled = d.pop("enabled", UNSET)

        rewrite_urls = d.pop("rewrite_urls", UNSET)

        delete_local = d.pop("delete_local", UNSET)

        prefix = d.pop("prefix", UNSET)

        custom_domain = d.pop("custom_domain", UNSET)

        site_media_offload_write = cls(
            bucket_id=bucket_id,
            enabled=enabled,
            rewrite_urls=rewrite_urls,
            delete_local=delete_local,
            prefix=prefix,
            custom_domain=custom_domain,
        )

        site_media_offload_write.additional_properties = d
        return site_media_offload_write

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
