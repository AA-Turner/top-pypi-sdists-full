from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_rollout_selector import PluginRolloutSelector
from ..models.plugin_rollout_status import PluginRolloutStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plugin_rollout_counts import PluginRolloutCounts
    from ..models.plugin_rollout_item import PluginRolloutItem


T = TypeVar("T", bound="PluginRolloutDetail")


@_attrs_define
class PluginRolloutDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plugin_slug (str):
        selector (PluginRolloutSelector):
        status (PluginRolloutStatus): `partial` is a real outcome, not a rounding of the other two: a rollout where 4 of
            900 sites failed is neither a success nor a failure.
        items (list[PluginRolloutItem]):
        selector_value (str | Unset):
        activate (bool | Unset):
        requested_by (str | Unset):
        note (str | Unset):
        counts (PluginRolloutCounts | Unset):
        created_at (datetime.datetime | Unset):
        settled_at (datetime.datetime | None | Unset):
    """

    id: UUID
    plugin_slug: str
    selector: PluginRolloutSelector
    status: PluginRolloutStatus
    items: list[PluginRolloutItem]
    selector_value: str | Unset = UNSET
    activate: bool | Unset = UNSET
    requested_by: str | Unset = UNSET
    note: str | Unset = UNSET
    counts: PluginRolloutCounts | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    settled_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        plugin_slug = self.plugin_slug

        selector = self.selector.value

        status = self.status.value

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        selector_value = self.selector_value

        activate = self.activate

        requested_by = self.requested_by

        note = self.note

        counts: dict[str, Any] | Unset = UNSET
        if not isinstance(self.counts, Unset):
            counts = self.counts.to_dict()

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        settled_at: None | str | Unset
        if isinstance(self.settled_at, Unset):
            settled_at = UNSET
        elif isinstance(self.settled_at, datetime.datetime):
            settled_at = self.settled_at.isoformat()
        else:
            settled_at = self.settled_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "plugin_slug": plugin_slug,
                "selector": selector,
                "status": status,
                "items": items,
            }
        )
        if selector_value is not UNSET:
            field_dict["selector_value"] = selector_value
        if activate is not UNSET:
            field_dict["activate"] = activate
        if requested_by is not UNSET:
            field_dict["requested_by"] = requested_by
        if note is not UNSET:
            field_dict["note"] = note
        if counts is not UNSET:
            field_dict["counts"] = counts
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if settled_at is not UNSET:
            field_dict["settled_at"] = settled_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_rollout_counts import PluginRolloutCounts  # noqa: PLC0415
        from ..models.plugin_rollout_item import PluginRolloutItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        plugin_slug = d.pop("plugin_slug")

        selector = PluginRolloutSelector(d.pop("selector"))

        status = PluginRolloutStatus(d.pop("status"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = PluginRolloutItem.from_dict(items_item_data)

            items.append(items_item)

        selector_value = d.pop("selector_value", UNSET)

        activate = d.pop("activate", UNSET)

        requested_by = d.pop("requested_by", UNSET)

        note = d.pop("note", UNSET)

        _counts = d.pop("counts", UNSET)
        counts: PluginRolloutCounts | Unset
        if isinstance(_counts, Unset):
            counts = UNSET
        else:
            counts = PluginRolloutCounts.from_dict(_counts)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        def _parse_settled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                settled_at_type_0 = datetime.datetime.fromisoformat(data)

                return settled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        settled_at = _parse_settled_at(d.pop("settled_at", UNSET))

        plugin_rollout_detail = cls(
            id=id,
            plugin_slug=plugin_slug,
            selector=selector,
            status=status,
            items=items,
            selector_value=selector_value,
            activate=activate,
            requested_by=requested_by,
            note=note,
            counts=counts,
            created_at=created_at,
            settled_at=settled_at,
        )

        plugin_rollout_detail.additional_properties = d
        return plugin_rollout_detail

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
