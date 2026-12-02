from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.content_run_publish_policy import ContentRunPublishPolicy
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.content_run_anchor import ContentRunAnchor


T = TypeVar("T", bound="ContentCampaignWrite")


@_attrs_define
class ContentCampaignWrite:
    """Exactly one of `site_ids` or `site_group_id` must be given. Both, or neither, is refused with one sentence — from
    the customer's chair they are the same mistake: they have not said where to post.

        Attributes:
            brief (str): The standing instruction — voice, audience, what the sites are about.
            posts (int): How many ARTICLES to write. Each is placed on every target site, so the number of publications is
                this times the site count.
            topics (list[str] | Unset): One subject per article, so N articles are N articles rather than N paraphrases. A
                shorter list cycles; an empty one means the brief alone.
            site_ids (list[UUID] | Unset):
            site_group_id (None | Unset | UUID): A site group, **resolved when the campaign is created** rather than copied.
                A recurring schedule pointed at a group re-resolves it on every firing, so sites added later are included; an
                in-flight campaign keeps the sites it started with, so what was shown on the confirm step is what happens.
            drip_days (int | Unset): Spread the articles across this many days. `0` publishes them together. Default: 0.
            drip_jitter_minutes (int | Unset): Randomise each moment by up to this many minutes either way. Perfectly even
                spacing is more detectable than posting all at once — nothing a person does is that regular — so this is part of
                the product rather than a refinement. Default: 90.
            anchors (list[ContentRunAnchor] | Unset):
            category (str | Unset):
            publish_policy (ContentRunPublishPolicy | Unset): How far a run may go on its own. `draft_only` is the default
                and puts nothing live.
            recipe_id (None | Unset | UUID):
    """

    brief: str
    posts: int
    topics: list[str] | Unset = UNSET
    site_ids: list[UUID] | Unset = UNSET
    site_group_id: None | Unset | UUID = UNSET
    drip_days: int | Unset = 0
    drip_jitter_minutes: int | Unset = 90
    anchors: list[ContentRunAnchor] | Unset = UNSET
    category: str | Unset = UNSET
    publish_policy: ContentRunPublishPolicy | Unset = UNSET
    recipe_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        brief = self.brief

        posts = self.posts

        topics: list[str] | Unset = UNSET
        if not isinstance(self.topics, Unset):
            topics = self.topics

        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

        site_group_id: None | str | Unset
        if isinstance(self.site_group_id, Unset):
            site_group_id = UNSET
        elif isinstance(self.site_group_id, UUID):
            site_group_id = str(self.site_group_id)
        else:
            site_group_id = self.site_group_id

        drip_days = self.drip_days

        drip_jitter_minutes = self.drip_jitter_minutes

        anchors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.anchors, Unset):
            anchors = []
            for anchors_item_data in self.anchors:
                anchors_item = anchors_item_data.to_dict()
                anchors.append(anchors_item)

        category = self.category

        publish_policy: str | Unset = UNSET
        if not isinstance(self.publish_policy, Unset):
            publish_policy = self.publish_policy.value

        recipe_id: None | str | Unset
        if isinstance(self.recipe_id, Unset):
            recipe_id = UNSET
        elif isinstance(self.recipe_id, UUID):
            recipe_id = str(self.recipe_id)
        else:
            recipe_id = self.recipe_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "brief": brief,
                "posts": posts,
            }
        )
        if topics is not UNSET:
            field_dict["topics"] = topics
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids
        if site_group_id is not UNSET:
            field_dict["site_group_id"] = site_group_id
        if drip_days is not UNSET:
            field_dict["drip_days"] = drip_days
        if drip_jitter_minutes is not UNSET:
            field_dict["drip_jitter_minutes"] = drip_jitter_minutes
        if anchors is not UNSET:
            field_dict["anchors"] = anchors
        if category is not UNSET:
            field_dict["category"] = category
        if publish_policy is not UNSET:
            field_dict["publish_policy"] = publish_policy
        if recipe_id is not UNSET:
            field_dict["recipe_id"] = recipe_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.content_run_anchor import ContentRunAnchor  # noqa: PLC0415

        d = dict(src_dict)
        brief = d.pop("brief")

        posts = d.pop("posts")

        topics = cast(list[str], d.pop("topics", UNSET))

        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

        def _parse_site_group_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_group_id_type_0 = UUID(data)

                return site_group_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_group_id = _parse_site_group_id(d.pop("site_group_id", UNSET))

        drip_days = d.pop("drip_days", UNSET)

        drip_jitter_minutes = d.pop("drip_jitter_minutes", UNSET)

        _anchors = d.pop("anchors", UNSET)
        anchors: list[ContentRunAnchor] | Unset = UNSET
        if _anchors is not UNSET:
            anchors = []
            for anchors_item_data in _anchors:
                anchors_item = ContentRunAnchor.from_dict(anchors_item_data)

                anchors.append(anchors_item)

        category = d.pop("category", UNSET)

        _publish_policy = d.pop("publish_policy", UNSET)
        publish_policy: ContentRunPublishPolicy | Unset
        if isinstance(_publish_policy, Unset):
            publish_policy = UNSET
        else:
            publish_policy = ContentRunPublishPolicy(_publish_policy)

        def _parse_recipe_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recipe_id_type_0 = UUID(data)

                return recipe_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        recipe_id = _parse_recipe_id(d.pop("recipe_id", UNSET))

        content_campaign_write = cls(
            brief=brief,
            posts=posts,
            topics=topics,
            site_ids=site_ids,
            site_group_id=site_group_id,
            drip_days=drip_days,
            drip_jitter_minutes=drip_jitter_minutes,
            anchors=anchors,
            category=category,
            publish_policy=publish_policy,
            recipe_id=recipe_id,
        )

        return content_campaign_write
