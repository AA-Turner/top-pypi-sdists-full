from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_site_agent_preference import AiSiteAgentPreference
    from ..models.ai_site_agent_preferences_modes_item import AiSiteAgentPreferencesModesItem


T = TypeVar("T", bound="AiSiteAgentPreferences")


@_attrs_define
class AiSiteAgentPreferences:
    """
    Attributes:
        preferences (list[AiSiteAgentPreference]):
        modes (list[AiSiteAgentPreferencesModesItem]): The available modes in increasing order of autonomy.
    """

    preferences: list[AiSiteAgentPreference]
    modes: list[AiSiteAgentPreferencesModesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        preferences = []
        for preferences_item_data in self.preferences:
            preferences_item = preferences_item_data.to_dict()
            preferences.append(preferences_item)

        modes = []
        for modes_item_data in self.modes:
            modes_item = modes_item_data.to_dict()
            modes.append(modes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "preferences": preferences,
                "modes": modes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_site_agent_preference import AiSiteAgentPreference  # noqa: PLC0415
        from ..models.ai_site_agent_preferences_modes_item import AiSiteAgentPreferencesModesItem  # noqa: PLC0415

        d = dict(src_dict)
        preferences = []
        _preferences = d.pop("preferences")
        for preferences_item_data in _preferences:
            preferences_item = AiSiteAgentPreference.from_dict(preferences_item_data)

            preferences.append(preferences_item)

        modes = []
        _modes = d.pop("modes")
        for modes_item_data in _modes:
            modes_item = AiSiteAgentPreferencesModesItem.from_dict(modes_item_data)

            modes.append(modes_item)

        ai_site_agent_preferences = cls(
            preferences=preferences,
            modes=modes,
        )

        ai_site_agent_preferences.additional_properties = d
        return ai_site_agent_preferences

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
