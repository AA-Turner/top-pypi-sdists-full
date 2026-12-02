from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_plugin_guard_boxes_item import AdminPluginGuardBoxesItem
    from ..models.admin_plugin_guard_policy import AdminPluginGuardPolicy
    from ..models.admin_plugin_guard_summary import AdminPluginGuardSummary


T = TypeVar("T", bound="AdminPluginGuard")


@_attrs_define
class AdminPluginGuard:
    """
    Attributes:
        policy (AdminPluginGuardPolicy):
        summary (AdminPluginGuardSummary):
        boxes (list[AdminPluginGuardBoxesItem]):
    """

    policy: AdminPluginGuardPolicy
    summary: AdminPluginGuardSummary
    boxes: list[AdminPluginGuardBoxesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        policy = self.policy.to_dict()

        summary = self.summary.to_dict()

        boxes = []
        for boxes_item_data in self.boxes:
            boxes_item = boxes_item_data.to_dict()
            boxes.append(boxes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "policy": policy,
                "summary": summary,
                "boxes": boxes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_plugin_guard_boxes_item import AdminPluginGuardBoxesItem  # noqa: PLC0415
        from ..models.admin_plugin_guard_policy import AdminPluginGuardPolicy  # noqa: PLC0415
        from ..models.admin_plugin_guard_summary import AdminPluginGuardSummary  # noqa: PLC0415

        d = dict(src_dict)
        policy = AdminPluginGuardPolicy.from_dict(d.pop("policy"))

        summary = AdminPluginGuardSummary.from_dict(d.pop("summary"))

        boxes = []
        _boxes = d.pop("boxes")
        for boxes_item_data in _boxes:
            boxes_item = AdminPluginGuardBoxesItem.from_dict(boxes_item_data)

            boxes.append(boxes_item)

        admin_plugin_guard = cls(
            policy=policy,
            summary=summary,
            boxes=boxes,
        )

        admin_plugin_guard.additional_properties = d
        return admin_plugin_guard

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
