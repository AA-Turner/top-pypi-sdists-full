from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_media_offload_status import SiteMediaOffloadStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.media_storage_terms import MediaStorageTerms


T = TypeVar("T", bound="SiteMediaOffload")


@_attrs_define
class SiteMediaOffload:
    """
    Attributes:
        configured (bool): `false` when this site has no offload set up. The rest of the fields are then absent — except
            `plan`, which is present in both states on purpose.
        plan (MediaStorageTerms | Unset): What this site's organisation gets included for media storage, what it is
            using, and what more would cost. Present on **every** media-offload response, including `configured: false` —
            the state in which a customer is deciding whether to switch a metered feature on is the one state in which the
            price has to be legible, and a price you can only learn by incurring it is not a disclosed price.

            Media offload is **not a separate add-on**. It is an allowance in the plan plus metered overage beyond it.
        id (UUID | Unset):
        site_id (UUID | Unset):
        bucket_id (UUID | Unset):
        status (SiteMediaOffloadStatus | Unset):
        prefix (str | Unset): The key prefix this site's objects live under.
        rewrite_urls (bool | Unset): Whether the plugin points media URLs at the bucket. Off means "upload a copy but
            keep serving locally", which is how a cautious customer migrates.
        delete_local (bool | Unset): Whether the plugin removes the local file after a confirmed upload. Defaults to
            off, and even when on the plugin refuses to delete after a partial upload.
        custom_domain (str | Unset): The site's OWN media domain, as the customer typed it, or `""`. This is what
            belongs in the settings input box. See `public_base_url` for where media is actually served from — the two
            differ, and the difference is meaningful.
        public_base_url (str | Unset): Where this site's media is actually served from, after the site's own domain, the
            footprint rule and the bucket's shared hostname have been resolved. `""` means no URL is rewritten and the site
            goes on serving its own copies.
            A footprint-free site with no domain of its own reports `""` here **by design**: serving a private blog
            network's images from a shared Zinn® hostname would publish the link between every site the customer owns. Set
            `custom_domain` to turn rewriting on for such a site.
        needs_custom_domain (bool | Unset): `true` when this site is serving media locally only because it has no media
            domain of its own — a footprint-free site awaiting a CNAME. Distinguishes the one empty-`public_base_url` state
            the customer can act on from the ones they cannot, so a screen can offer the fix instead of reporting a fault.
        accepts_uploads (bool | Unset): Whether the plugin may currently upload. Requires both an active offload and a
            usable bucket.
        paired (bool | Unset): Whether a plugin token has been issued. The token and its hash are never returned.
        plugin_version (str | Unset):
        last_seen_at (datetime.datetime | None | Unset): When the plugin last called. `null` means it never has.
        objects_offloaded (int | Unset): What the plugin reports it has moved. A diagnostic for the screen, never an
            input to billing — storage is metered by measuring the bucket.
        bytes_offloaded (int | Unset):
        created_at (datetime.datetime | Unset):
    """

    configured: bool
    plan: MediaStorageTerms | Unset = UNSET
    id: UUID | Unset = UNSET
    site_id: UUID | Unset = UNSET
    bucket_id: UUID | Unset = UNSET
    status: SiteMediaOffloadStatus | Unset = UNSET
    prefix: str | Unset = UNSET
    rewrite_urls: bool | Unset = UNSET
    delete_local: bool | Unset = UNSET
    custom_domain: str | Unset = UNSET
    public_base_url: str | Unset = UNSET
    needs_custom_domain: bool | Unset = UNSET
    accepts_uploads: bool | Unset = UNSET
    paired: bool | Unset = UNSET
    plugin_version: str | Unset = UNSET
    last_seen_at: datetime.datetime | None | Unset = UNSET
    objects_offloaded: int | Unset = UNSET
    bytes_offloaded: int | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        configured = self.configured

        plan: dict[str, Any] | Unset = UNSET
        if not isinstance(self.plan, Unset):
            plan = self.plan.to_dict()

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        bucket_id: str | Unset = UNSET
        if not isinstance(self.bucket_id, Unset):
            bucket_id = str(self.bucket_id)

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        prefix = self.prefix

        rewrite_urls = self.rewrite_urls

        delete_local = self.delete_local

        custom_domain = self.custom_domain

        public_base_url = self.public_base_url

        needs_custom_domain = self.needs_custom_domain

        accepts_uploads = self.accepts_uploads

        paired = self.paired

        plugin_version = self.plugin_version

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        objects_offloaded = self.objects_offloaded

        bytes_offloaded = self.bytes_offloaded

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
            }
        )
        if plan is not UNSET:
            field_dict["plan"] = plan
        if id is not UNSET:
            field_dict["id"] = id
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if bucket_id is not UNSET:
            field_dict["bucket_id"] = bucket_id
        if status is not UNSET:
            field_dict["status"] = status
        if prefix is not UNSET:
            field_dict["prefix"] = prefix
        if rewrite_urls is not UNSET:
            field_dict["rewrite_urls"] = rewrite_urls
        if delete_local is not UNSET:
            field_dict["delete_local"] = delete_local
        if custom_domain is not UNSET:
            field_dict["custom_domain"] = custom_domain
        if public_base_url is not UNSET:
            field_dict["public_base_url"] = public_base_url
        if needs_custom_domain is not UNSET:
            field_dict["needs_custom_domain"] = needs_custom_domain
        if accepts_uploads is not UNSET:
            field_dict["accepts_uploads"] = accepts_uploads
        if paired is not UNSET:
            field_dict["paired"] = paired
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at
        if objects_offloaded is not UNSET:
            field_dict["objects_offloaded"] = objects_offloaded
        if bytes_offloaded is not UNSET:
            field_dict["bytes_offloaded"] = bytes_offloaded
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.media_storage_terms import MediaStorageTerms  # noqa: PLC0415

        d = dict(src_dict)
        configured = d.pop("configured")

        _plan = d.pop("plan", UNSET)
        plan: MediaStorageTerms | Unset
        if isinstance(_plan, Unset):
            plan = UNSET
        else:
            plan = MediaStorageTerms.from_dict(_plan)

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _bucket_id = d.pop("bucket_id", UNSET)
        bucket_id: UUID | Unset
        if isinstance(_bucket_id, Unset):
            bucket_id = UNSET
        else:
            bucket_id = UUID(_bucket_id)

        _status = d.pop("status", UNSET)
        status: SiteMediaOffloadStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = SiteMediaOffloadStatus(_status)

        prefix = d.pop("prefix", UNSET)

        rewrite_urls = d.pop("rewrite_urls", UNSET)

        delete_local = d.pop("delete_local", UNSET)

        custom_domain = d.pop("custom_domain", UNSET)

        public_base_url = d.pop("public_base_url", UNSET)

        needs_custom_domain = d.pop("needs_custom_domain", UNSET)

        accepts_uploads = d.pop("accepts_uploads", UNSET)

        paired = d.pop("paired", UNSET)

        plugin_version = d.pop("plugin_version", UNSET)

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        objects_offloaded = d.pop("objects_offloaded", UNSET)

        bytes_offloaded = d.pop("bytes_offloaded", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        site_media_offload = cls(
            configured=configured,
            plan=plan,
            id=id,
            site_id=site_id,
            bucket_id=bucket_id,
            status=status,
            prefix=prefix,
            rewrite_urls=rewrite_urls,
            delete_local=delete_local,
            custom_domain=custom_domain,
            public_base_url=public_base_url,
            needs_custom_domain=needs_custom_domain,
            accepts_uploads=accepts_uploads,
            paired=paired,
            plugin_version=plugin_version,
            last_seen_at=last_seen_at,
            objects_offloaded=objects_offloaded,
            bytes_offloaded=bytes_offloaded,
            created_at=created_at,
        )

        site_media_offload.additional_properties = d
        return site_media_offload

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
