from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.content_run_publish_policy import ContentRunPublishPolicy
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.content_run_anchor import ContentRunAnchor


T = TypeVar("T", bound="ContentRunScheduleWrite")


@_attrs_define
class ContentRunScheduleWrite:
    """Create or update a cadence. On create, `brief` and `site_ids` are required; on update every field is optional.

    Attributes:
        brief (str | Unset):
        site_ids (list[UUID] | Unset):
        anchors (list[ContentRunAnchor] | Unset):
        category (str | Unset):
        publish_policy (ContentRunPublishPolicy | Unset): How far a run may go on its own. `draft_only` is the default
            and puts nothing live.
        interval_hours (int | Unset):
        enabled (bool | Unset):
        start_now (bool | Unset): Create only. Default true: the first run is now. False: one interval from now.
        recipe_id (None | Unset | UUID):
    """

    brief: str | Unset = UNSET
    site_ids: list[UUID] | Unset = UNSET
    anchors: list[ContentRunAnchor] | Unset = UNSET
    category: str | Unset = UNSET
    publish_policy: ContentRunPublishPolicy | Unset = UNSET
    interval_hours: int | Unset = UNSET
    enabled: bool | Unset = UNSET
    start_now: bool | Unset = UNSET
    recipe_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brief = self.brief

        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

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

        interval_hours = self.interval_hours

        enabled = self.enabled

        start_now = self.start_now

        recipe_id: None | str | Unset
        if isinstance(self.recipe_id, Unset):
            recipe_id = UNSET
        elif isinstance(self.recipe_id, UUID):
            recipe_id = str(self.recipe_id)
        else:
            recipe_id = self.recipe_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if brief is not UNSET:
            field_dict["brief"] = brief
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids
        if anchors is not UNSET:
            field_dict["anchors"] = anchors
        if category is not UNSET:
            field_dict["category"] = category
        if publish_policy is not UNSET:
            field_dict["publish_policy"] = publish_policy
        if interval_hours is not UNSET:
            field_dict["interval_hours"] = interval_hours
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if start_now is not UNSET:
            field_dict["start_now"] = start_now
        if recipe_id is not UNSET:
            field_dict["recipe_id"] = recipe_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.content_run_anchor import ContentRunAnchor  # noqa: PLC0415

        d = dict(src_dict)
        brief = d.pop("brief", UNSET)

        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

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

        interval_hours = d.pop("interval_hours", UNSET)

        enabled = d.pop("enabled", UNSET)

        start_now = d.pop("start_now", UNSET)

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

        content_run_schedule_write = cls(
            brief=brief,
            site_ids=site_ids,
            anchors=anchors,
            category=category,
            publish_policy=publish_policy,
            interval_hours=interval_hours,
            enabled=enabled,
            start_now=start_now,
            recipe_id=recipe_id,
        )

        content_run_schedule_write.additional_properties = d
        return content_run_schedule_write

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
