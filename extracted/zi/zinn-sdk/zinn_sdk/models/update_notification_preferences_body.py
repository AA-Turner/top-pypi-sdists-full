from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.update_notification_preferences_body_preferences_item import (
        UpdateNotificationPreferencesBodyPreferencesItem,
    )


T = TypeVar("T", bound="UpdateNotificationPreferencesBody")


@_attrs_define
class UpdateNotificationPreferencesBody:
    """
    Attributes:
        preferences (list[UpdateNotificationPreferencesBodyPreferencesItem]):
        for_organization (bool | Unset): Write the ORGANIZATION's default instead of your own answer. A separate flag
            rather than an omitted `user_id`, because "set this for everyone" is a different intention and must be stated,
            not inferred.

            Requires `org.update` on the target organization, and is audit-logged. Setting your OWN preference requires
            nothing but membership - that is not a permission question - but deciding what every colleague receives is.
            Answers **403** without it. Default: False.
    """

    preferences: list[UpdateNotificationPreferencesBodyPreferencesItem]
    for_organization: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        preferences = []
        for preferences_item_data in self.preferences:
            preferences_item = preferences_item_data.to_dict()
            preferences.append(preferences_item)

        for_organization = self.for_organization

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "preferences": preferences,
            }
        )
        if for_organization is not UNSET:
            field_dict["for_organization"] = for_organization

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.update_notification_preferences_body_preferences_item import (
            UpdateNotificationPreferencesBodyPreferencesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        preferences = []
        _preferences = d.pop("preferences")
        for preferences_item_data in _preferences:
            preferences_item = UpdateNotificationPreferencesBodyPreferencesItem.from_dict(preferences_item_data)

            preferences.append(preferences_item)

        for_organization = d.pop("for_organization", UNSET)

        update_notification_preferences_body = cls(
            preferences=preferences,
            for_organization=for_organization,
        )

        update_notification_preferences_body.additional_properties = d
        return update_notification_preferences_body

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
