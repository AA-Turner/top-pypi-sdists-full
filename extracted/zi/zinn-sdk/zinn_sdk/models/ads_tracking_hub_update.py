from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_tracking_hub_update_conversions import AdsTrackingHubUpdateConversions
    from ..models.ads_tracking_hub_update_tags import AdsTrackingHubUpdateTags


T = TypeVar("T", bound="AdsTrackingHubUpdate")


@_attrs_define
class AdsTrackingHubUpdate:
    """
    Attributes:
        org_id (UUID | Unset):
        tags (AdsTrackingHubUpdateTags | Unset):
        conversions (AdsTrackingHubUpdateConversions | Unset): Network -> {outcome kind: conversion id}. A LinkedIn
            conversion id is numeric and an X event id is tw-PIXEL-EVENT (for example tw-o1abc-o1xyz); any other shape for
            those two is refused (badConversion), since the page could never fire it.
    """

    org_id: UUID | Unset = UNSET
    tags: AdsTrackingHubUpdateTags | Unset = UNSET
    conversions: AdsTrackingHubUpdateConversions | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        tags: dict[str, Any] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = self.tags.to_dict()

        conversions: dict[str, Any] | Unset = UNSET
        if not isinstance(self.conversions, Unset):
            conversions = self.conversions.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if tags is not UNSET:
            field_dict["tags"] = tags
        if conversions is not UNSET:
            field_dict["conversions"] = conversions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_hub_update_conversions import AdsTrackingHubUpdateConversions  # noqa: PLC0415
        from ..models.ads_tracking_hub_update_tags import AdsTrackingHubUpdateTags  # noqa: PLC0415

        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _tags = d.pop("tags", UNSET)
        tags: AdsTrackingHubUpdateTags | Unset
        if isinstance(_tags, Unset):
            tags = UNSET
        else:
            tags = AdsTrackingHubUpdateTags.from_dict(_tags)

        _conversions = d.pop("conversions", UNSET)
        conversions: AdsTrackingHubUpdateConversions | Unset
        if isinstance(_conversions, Unset):
            conversions = UNSET
        else:
            conversions = AdsTrackingHubUpdateConversions.from_dict(_conversions)

        ads_tracking_hub_update = cls(
            org_id=org_id,
            tags=tags,
            conversions=conversions,
        )

        return ads_tracking_hub_update
