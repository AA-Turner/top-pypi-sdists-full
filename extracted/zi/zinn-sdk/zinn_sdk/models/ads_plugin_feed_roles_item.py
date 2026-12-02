from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_plugin_feed_roles_item_kind import AdsPluginFeedRolesItemKind
from ..models.ads_plugin_feed_roles_item_role import AdsPluginFeedRolesItemRole
from ..models.ads_plugin_feed_roles_item_state import AdsPluginFeedRolesItemState

T = TypeVar("T", bound="AdsPluginFeedRolesItem")


@_attrs_define
class AdsPluginFeedRolesItem:
    """
    Attributes:
        role (AdsPluginFeedRolesItemRole):
        kind (AdsPluginFeedRolesItemKind):
        name (str): The action's name on the ad account.
        primary (bool):
        action (str): The action found (Google resource name; Microsoft goal name); empty when not found.
        state (AdsPluginFeedRolesItemState):
        received (int):
        uploaded (int):
    """

    role: AdsPluginFeedRolesItemRole
    kind: AdsPluginFeedRolesItemKind
    name: str
    primary: bool
    action: str
    state: AdsPluginFeedRolesItemState
    received: int
    uploaded: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        role = self.role.value

        kind = self.kind.value

        name = self.name

        primary = self.primary

        action = self.action

        state = self.state.value

        received = self.received

        uploaded = self.uploaded

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "role": role,
                "kind": kind,
                "name": name,
                "primary": primary,
                "action": action,
                "state": state,
                "received": received,
                "uploaded": uploaded,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        role = AdsPluginFeedRolesItemRole(d.pop("role"))

        kind = AdsPluginFeedRolesItemKind(d.pop("kind"))

        name = d.pop("name")

        primary = d.pop("primary")

        action = d.pop("action")

        state = AdsPluginFeedRolesItemState(d.pop("state"))

        received = d.pop("received")

        uploaded = d.pop("uploaded")

        ads_plugin_feed_roles_item = cls(
            role=role,
            kind=kind,
            name=name,
            primary=primary,
            action=action,
            state=state,
            received=received,
            uploaded=uploaded,
        )

        ads_plugin_feed_roles_item.additional_properties = d
        return ads_plugin_feed_roles_item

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
