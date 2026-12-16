from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_feed_mode import SocialFeedMode
from ..models.social_feed_source_kind import SocialFeedSourceKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialFeedCreate")


@_attrs_define
class SocialFeedCreate:
    """
    Attributes:
        url (str):
        org_id (UUID | Unset):
        name (str | Unset):
        connection_ids (list[UUID] | Unset):
        mode (SocialFeedMode | Unset):
        site_id (None | Unset | UUID): The organisation's hosting site this source was found on
            (`detectSocialFeedSources`).
        source_kind (SocialFeedSourceKind | Unset): What the feed address is: an RSS / Atom feed, a JSON Feed, the
            WordPress posts API, the
            WooCommerce Store API products, a `/products.json` store catalogue, or an XML sitemap (a
            new address is a new item; its first path segment is its section).
        categories (list[str] | Unset): Only items in one of these categories / sections are posted (values from
            detection, lower-cased). Empty = everything.
    """

    url: str
    org_id: UUID | Unset = UNSET
    name: str | Unset = UNSET
    connection_ids: list[UUID] | Unset = UNSET
    mode: SocialFeedMode | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    source_kind: SocialFeedSourceKind | Unset = UNSET
    categories: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        name = self.name

        connection_ids: list[str] | Unset = UNSET
        if not isinstance(self.connection_ids, Unset):
            connection_ids = []
            for connection_ids_item_data in self.connection_ids:
                connection_ids_item = str(connection_ids_item_data)
                connection_ids.append(connection_ids_item)

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        source_kind: str | Unset = UNSET
        if not isinstance(self.source_kind, Unset):
            source_kind = self.source_kind.value

        categories: list[str] | Unset = UNSET
        if not isinstance(self.categories, Unset):
            categories = self.categories

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if name is not UNSET:
            field_dict["name"] = name
        if connection_ids is not UNSET:
            field_dict["connection_ids"] = connection_ids
        if mode is not UNSET:
            field_dict["mode"] = mode
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if source_kind is not UNSET:
            field_dict["source_kind"] = source_kind
        if categories is not UNSET:
            field_dict["categories"] = categories

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        name = d.pop("name", UNSET)

        _connection_ids = d.pop("connection_ids", UNSET)
        connection_ids: list[UUID] | Unset = UNSET
        if _connection_ids is not UNSET:
            connection_ids = []
            for connection_ids_item_data in _connection_ids:
                connection_ids_item = UUID(connection_ids_item_data)

                connection_ids.append(connection_ids_item)

        _mode = d.pop("mode", UNSET)
        mode: SocialFeedMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = SocialFeedMode(_mode)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        _source_kind = d.pop("source_kind", UNSET)
        source_kind: SocialFeedSourceKind | Unset
        if isinstance(_source_kind, Unset):
            source_kind = UNSET
        else:
            source_kind = SocialFeedSourceKind(_source_kind)

        categories = cast(list[str], d.pop("categories", UNSET))

        social_feed_create = cls(
            url=url,
            org_id=org_id,
            name=name,
            connection_ids=connection_ids,
            mode=mode,
            site_id=site_id,
            source_kind=source_kind,
            categories=categories,
        )

        social_feed_create.additional_properties = d
        return social_feed_create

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
