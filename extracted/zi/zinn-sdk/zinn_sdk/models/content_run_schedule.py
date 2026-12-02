from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.content_run_publish_policy import ContentRunPublishPolicy
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContentRunSchedule")


@_attrs_define
class ContentRunSchedule:
    """
    Attributes:
        id (UUID):
        enabled (bool):
        interval_hours (int):
        next_run_at (datetime.datetime):
        brief (str):
        publish_policy (ContentRunPublishPolicy): How far a run may go on its own. `draft_only` is the default and puts
            nothing live.
        site_ids (list[UUID]):
        last_run_at (datetime.datetime | None | Unset):
        last_run_id (None | Unset | UUID):
        category (str | Unset):
        recipe_id (None | Unset | UUID):
    """

    id: UUID
    enabled: bool
    interval_hours: int
    next_run_at: datetime.datetime
    brief: str
    publish_policy: ContentRunPublishPolicy
    site_ids: list[UUID]
    last_run_at: datetime.datetime | None | Unset = UNSET
    last_run_id: None | Unset | UUID = UNSET
    category: str | Unset = UNSET
    recipe_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        enabled = self.enabled

        interval_hours = self.interval_hours

        next_run_at = self.next_run_at.isoformat()

        brief = self.brief

        publish_policy = self.publish_policy.value

        site_ids = []
        for site_ids_item_data in self.site_ids:
            site_ids_item = str(site_ids_item_data)
            site_ids.append(site_ids_item)

        last_run_at: None | str | Unset
        if isinstance(self.last_run_at, Unset):
            last_run_at = UNSET
        elif isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        last_run_id: None | str | Unset
        if isinstance(self.last_run_id, Unset):
            last_run_id = UNSET
        elif isinstance(self.last_run_id, UUID):
            last_run_id = str(self.last_run_id)
        else:
            last_run_id = self.last_run_id

        category = self.category

        recipe_id: None | str | Unset
        if isinstance(self.recipe_id, Unset):
            recipe_id = UNSET
        elif isinstance(self.recipe_id, UUID):
            recipe_id = str(self.recipe_id)
        else:
            recipe_id = self.recipe_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "enabled": enabled,
                "interval_hours": interval_hours,
                "next_run_at": next_run_at,
                "brief": brief,
                "publish_policy": publish_policy,
                "site_ids": site_ids,
            }
        )
        if last_run_at is not UNSET:
            field_dict["last_run_at"] = last_run_at
        if last_run_id is not UNSET:
            field_dict["last_run_id"] = last_run_id
        if category is not UNSET:
            field_dict["category"] = category
        if recipe_id is not UNSET:
            field_dict["recipe_id"] = recipe_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        enabled = d.pop("enabled")

        interval_hours = d.pop("interval_hours")

        next_run_at = datetime.datetime.fromisoformat(d.pop("next_run_at"))

        brief = d.pop("brief")

        publish_policy = ContentRunPublishPolicy(d.pop("publish_policy"))

        site_ids = []
        _site_ids = d.pop("site_ids")
        for site_ids_item_data in _site_ids:
            site_ids_item = UUID(site_ids_item_data)

            site_ids.append(site_ids_item)

        def _parse_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at", UNSET))

        def _parse_last_run_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_id_type_0 = UUID(data)

                return last_run_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        last_run_id = _parse_last_run_id(d.pop("last_run_id", UNSET))

        category = d.pop("category", UNSET)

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

        content_run_schedule = cls(
            id=id,
            enabled=enabled,
            interval_hours=interval_hours,
            next_run_at=next_run_at,
            brief=brief,
            publish_policy=publish_policy,
            site_ids=site_ids,
            last_run_at=last_run_at,
            last_run_id=last_run_id,
            category=category,
            recipe_id=recipe_id,
        )

        content_run_schedule.additional_properties = d
        return content_run_schedule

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
