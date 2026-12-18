from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_post_create_mode import SocialPostCreateMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_variant_create import SocialVariantCreate


T = TypeVar("T", bound="SocialPostCreate")


@_attrs_define
class SocialPostCreate:
    """
    Attributes:
        mode (SocialPostCreateMode):
        variants (list[SocialVariantCreate]):
        org_id (UUID | Unset):
        body (str | Unset):
        link (str | Unset): Optional. Required only on Pinterest, Reddit and Dev.to.
        timezone (str | Unset): IANA zone the customer scheduled in.
        media_ids (list[UUID] | Unset):
    """

    mode: SocialPostCreateMode
    variants: list[SocialVariantCreate]
    org_id: UUID | Unset = UNSET
    body: str | Unset = UNSET
    link: str | Unset = UNSET
    timezone: str | Unset = UNSET
    media_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        variants = []
        for variants_item_data in self.variants:
            variants_item = variants_item_data.to_dict()
            variants.append(variants_item)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        body = self.body

        link = self.link

        timezone = self.timezone

        media_ids: list[str] | Unset = UNSET
        if not isinstance(self.media_ids, Unset):
            media_ids = []
            for media_ids_item_data in self.media_ids:
                media_ids_item = str(media_ids_item_data)
                media_ids.append(media_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "variants": variants,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if body is not UNSET:
            field_dict["body"] = body
        if link is not UNSET:
            field_dict["link"] = link
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if media_ids is not UNSET:
            field_dict["media_ids"] = media_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_variant_create import SocialVariantCreate  # noqa: PLC0415

        d = dict(src_dict)
        mode = SocialPostCreateMode(d.pop("mode"))

        variants = []
        _variants = d.pop("variants")
        for variants_item_data in _variants:
            variants_item = SocialVariantCreate.from_dict(variants_item_data)

            variants.append(variants_item)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        body = d.pop("body", UNSET)

        link = d.pop("link", UNSET)

        timezone = d.pop("timezone", UNSET)

        _media_ids = d.pop("media_ids", UNSET)
        media_ids: list[UUID] | Unset = UNSET
        if _media_ids is not UNSET:
            media_ids = []
            for media_ids_item_data in _media_ids:
                media_ids_item = UUID(media_ids_item_data)

                media_ids.append(media_ids_item)

        social_post_create = cls(
            mode=mode,
            variants=variants,
            org_id=org_id,
            body=body,
            link=link,
            timezone=timezone,
            media_ids=media_ids,
        )

        social_post_create.additional_properties = d
        return social_post_create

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
