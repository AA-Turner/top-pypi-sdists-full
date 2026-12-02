from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.syndication_plan_approval_mode import SyndicationPlanApprovalMode
from ..models.syndication_plan_scope import SyndicationPlanScope
from ..models.syndication_plan_write_mode import SyndicationPlanWriteMode

if TYPE_CHECKING:
    from ..models.syndication_plan_channel import SyndicationPlanChannel


T = TypeVar("T", bound="SyndicationPlan")


@_attrs_define
class SyndicationPlan:
    """
    Attributes:
        id (UUID):
        scope (SyndicationPlanScope): Most specific wins — an article's own plan beats its recipe's beats the org
            default.
        post_id (None | UUID):
        recipe_id (None | UUID):
        enabled (bool):
        write_mode (SyndicationPlanWriteMode): ⚖️ Owner ruling 2026-08-20 — the AI writes per channel by default,
            because an X post and a LinkedIn update are not the same piece of writing.
        approval_mode (SyndicationPlanApprovalMode): ⚖️ Owner ruling 2026-08-20 — hold for approval by default.
        channels (list[SyndicationPlanChannel]):
        created_at (datetime.datetime):
    """

    id: UUID
    scope: SyndicationPlanScope
    post_id: None | UUID
    recipe_id: None | UUID
    enabled: bool
    write_mode: SyndicationPlanWriteMode
    approval_mode: SyndicationPlanApprovalMode
    channels: list[SyndicationPlanChannel]
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        scope = self.scope.value

        post_id: None | str
        if isinstance(self.post_id, UUID):
            post_id = str(self.post_id)
        else:
            post_id = self.post_id

        recipe_id: None | str
        if isinstance(self.recipe_id, UUID):
            recipe_id = str(self.recipe_id)
        else:
            recipe_id = self.recipe_id

        enabled = self.enabled

        write_mode = self.write_mode.value

        approval_mode = self.approval_mode.value

        channels = []
        for channels_item_data in self.channels:
            channels_item = channels_item_data.to_dict()
            channels.append(channels_item)

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "scope": scope,
                "post_id": post_id,
                "recipe_id": recipe_id,
                "enabled": enabled,
                "write_mode": write_mode,
                "approval_mode": approval_mode,
                "channels": channels,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.syndication_plan_channel import SyndicationPlanChannel  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        scope = SyndicationPlanScope(d.pop("scope"))

        def _parse_post_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                post_id_type_0 = UUID(data)

                return post_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        post_id = _parse_post_id(d.pop("post_id"))

        def _parse_recipe_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                recipe_id_type_0 = UUID(data)

                return recipe_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        recipe_id = _parse_recipe_id(d.pop("recipe_id"))

        enabled = d.pop("enabled")

        write_mode = SyndicationPlanWriteMode(d.pop("write_mode"))

        approval_mode = SyndicationPlanApprovalMode(d.pop("approval_mode"))

        channels = []
        _channels = d.pop("channels")
        for channels_item_data in _channels:
            channels_item = SyndicationPlanChannel.from_dict(channels_item_data)

            channels.append(channels_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        syndication_plan = cls(
            id=id,
            scope=scope,
            post_id=post_id,
            recipe_id=recipe_id,
            enabled=enabled,
            write_mode=write_mode,
            approval_mode=approval_mode,
            channels=channels,
            created_at=created_at,
        )

        syndication_plan.additional_properties = d
        return syndication_plan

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
