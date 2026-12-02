from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.cdn_page_rule_actions import CdnPageRuleActions


T = TypeVar("T", bound="CdnPageRule")


@_attrs_define
class CdnPageRule:
    """One legacy URL-pattern page rule.

    Attributes:
        vendor_id (str):  Example: 9a1b2c3d4e5f.
        target (str):  Example: example.com/wp-admin/*.
        actions (CdnPageRuleActions): The provider's action list flattened to `id → value`, values rendered as strings.
            Not typed per action: there are around thirty of them, most deprecated, and a partial mapping would silently
            drop the one a customer relies on. Example: {'cache_level': 'bypass'}.
        priority (int):  Example: 1.
        enabled (bool):  Example: True.
    """

    vendor_id: str
    target: str
    actions: CdnPageRuleActions
    priority: int
    enabled: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor_id = self.vendor_id

        target = self.target

        actions = self.actions.to_dict()

        priority = self.priority

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor_id": vendor_id,
                "target": target,
                "actions": actions,
                "priority": priority,
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_page_rule_actions import CdnPageRuleActions  # noqa: PLC0415

        d = dict(src_dict)
        vendor_id = d.pop("vendor_id")

        target = d.pop("target")

        actions = CdnPageRuleActions.from_dict(d.pop("actions"))

        priority = d.pop("priority")

        enabled = d.pop("enabled")

        cdn_page_rule = cls(
            vendor_id=vendor_id,
            target=target,
            actions=actions,
            priority=priority,
            enabled=enabled,
        )

        cdn_page_rule.additional_properties = d
        return cdn_page_rule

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
