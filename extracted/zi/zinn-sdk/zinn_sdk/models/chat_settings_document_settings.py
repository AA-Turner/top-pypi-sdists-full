from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_settings_document_settings_position import ChatSettingsDocumentSettingsPosition

if TYPE_CHECKING:
    from ..models.chat_settings_document_settings_business_hours import ChatSettingsDocumentSettingsBusinessHours
    from ..models.chat_settings_document_settings_canned_replies_item import (
        ChatSettingsDocumentSettingsCannedRepliesItem,
    )
    from ..models.chat_settings_document_settings_logo_type_0 import ChatSettingsDocumentSettingsLogoType0


T = TypeVar("T", bound="ChatSettingsDocumentSettings")


@_attrs_define
class ChatSettingsDocumentSettings:
    """
    Attributes:
        accent_colour (str):
        business_hours (ChatSettingsDocumentSettingsBusinessHours):
        canned_replies (list[ChatSettingsDocumentSettingsCannedRepliesItem]):
        greeting (str):
        hide_branding (bool):
        logo (ChatSettingsDocumentSettingsLogoType0 | None):
        position (ChatSettingsDocumentSettingsPosition):
        team_name (str):
    """

    accent_colour: str
    business_hours: ChatSettingsDocumentSettingsBusinessHours
    canned_replies: list[ChatSettingsDocumentSettingsCannedRepliesItem]
    greeting: str
    hide_branding: bool
    logo: ChatSettingsDocumentSettingsLogoType0 | None
    position: ChatSettingsDocumentSettingsPosition
    team_name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.chat_settings_document_settings_logo_type_0 import ChatSettingsDocumentSettingsLogoType0  # noqa: PLC0415

        accent_colour = self.accent_colour

        business_hours = self.business_hours.to_dict()

        canned_replies = []
        for canned_replies_item_data in self.canned_replies:
            canned_replies_item = canned_replies_item_data.to_dict()
            canned_replies.append(canned_replies_item)

        greeting = self.greeting

        hide_branding = self.hide_branding

        logo: dict[str, Any] | None
        if isinstance(self.logo, ChatSettingsDocumentSettingsLogoType0):
            logo = self.logo.to_dict()
        else:
            logo = self.logo

        position = self.position.value

        team_name = self.team_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accent_colour": accent_colour,
                "business_hours": business_hours,
                "canned_replies": canned_replies,
                "greeting": greeting,
                "hide_branding": hide_branding,
                "logo": logo,
                "position": position,
                "team_name": team_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_settings_document_settings_business_hours import ChatSettingsDocumentSettingsBusinessHours  # noqa: PLC0415
        from ..models.chat_settings_document_settings_canned_replies_item import (
            ChatSettingsDocumentSettingsCannedRepliesItem,  # noqa: PLC0415
        )
        from ..models.chat_settings_document_settings_logo_type_0 import ChatSettingsDocumentSettingsLogoType0  # noqa: PLC0415

        d = dict(src_dict)
        accent_colour = d.pop("accent_colour")

        business_hours = ChatSettingsDocumentSettingsBusinessHours.from_dict(d.pop("business_hours"))

        canned_replies = []
        _canned_replies = d.pop("canned_replies")
        for canned_replies_item_data in _canned_replies:
            canned_replies_item = ChatSettingsDocumentSettingsCannedRepliesItem.from_dict(canned_replies_item_data)

            canned_replies.append(canned_replies_item)

        greeting = d.pop("greeting")

        hide_branding = d.pop("hide_branding")

        def _parse_logo(data: object) -> ChatSettingsDocumentSettingsLogoType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                logo_type_0 = ChatSettingsDocumentSettingsLogoType0.from_dict(data)

                return logo_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ChatSettingsDocumentSettingsLogoType0 | None, data)

        logo = _parse_logo(d.pop("logo"))

        position = ChatSettingsDocumentSettingsPosition(d.pop("position"))

        team_name = d.pop("team_name")

        chat_settings_document_settings = cls(
            accent_colour=accent_colour,
            business_hours=business_hours,
            canned_replies=canned_replies,
            greeting=greeting,
            hide_branding=hide_branding,
            logo=logo,
            position=position,
            team_name=team_name,
        )

        chat_settings_document_settings.additional_properties = d
        return chat_settings_document_settings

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
