from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.content_campaign_planned_post import ContentCampaignPlannedPost
    from ..models.content_campaign_targets import ContentCampaignTargets


T = TypeVar("T", bound="ContentCampaignPlan")


@_attrs_define
class ContentCampaignPlan:
    """
    Attributes:
        campaign_id (str):
        targets (ContentCampaignTargets):
        posts (list[ContentCampaignPlannedPost]):
        total_articles (int): Articles written. One per topic.
        total_placements (int): Individual publications — articles times sites. The number that reads as *"how much am I
            about to do"*, and the one the spend estimate is built on.
        first_at (datetime.datetime | None | Unset):
        last_at (datetime.datetime | None | Unset):
    """

    campaign_id: str
    targets: ContentCampaignTargets
    posts: list[ContentCampaignPlannedPost]
    total_articles: int
    total_placements: int
    first_at: datetime.datetime | None | Unset = UNSET
    last_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        targets = self.targets.to_dict()

        posts = []
        for posts_item_data in self.posts:
            posts_item = posts_item_data.to_dict()
            posts.append(posts_item)

        total_articles = self.total_articles

        total_placements = self.total_placements

        first_at: None | str | Unset
        if isinstance(self.first_at, Unset):
            first_at = UNSET
        elif isinstance(self.first_at, datetime.datetime):
            first_at = self.first_at.isoformat()
        else:
            first_at = self.first_at

        last_at: None | str | Unset
        if isinstance(self.last_at, Unset):
            last_at = UNSET
        elif isinstance(self.last_at, datetime.datetime):
            last_at = self.last_at.isoformat()
        else:
            last_at = self.last_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "targets": targets,
                "posts": posts,
                "total_articles": total_articles,
                "total_placements": total_placements,
            }
        )
        if first_at is not UNSET:
            field_dict["first_at"] = first_at
        if last_at is not UNSET:
            field_dict["last_at"] = last_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.content_campaign_planned_post import ContentCampaignPlannedPost  # noqa: PLC0415
        from ..models.content_campaign_targets import ContentCampaignTargets  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        targets = ContentCampaignTargets.from_dict(d.pop("targets"))

        posts = []
        _posts = d.pop("posts")
        for posts_item_data in _posts:
            posts_item = ContentCampaignPlannedPost.from_dict(posts_item_data)

            posts.append(posts_item)

        total_articles = d.pop("total_articles")

        total_placements = d.pop("total_placements")

        def _parse_first_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_at = _parse_first_at(d.pop("first_at", UNSET))

        def _parse_last_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_at = _parse_last_at(d.pop("last_at", UNSET))

        content_campaign_plan = cls(
            campaign_id=campaign_id,
            targets=targets,
            posts=posts,
            total_articles=total_articles,
            total_placements=total_placements,
            first_at=first_at,
            last_at=last_at,
        )

        content_campaign_plan.additional_properties = d
        return content_campaign_plan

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
