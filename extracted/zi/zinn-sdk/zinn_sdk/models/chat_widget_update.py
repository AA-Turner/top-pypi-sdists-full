from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_widget_update_position import ChatWidgetUpdatePosition
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chat_widget_update_business_hours import ChatWidgetUpdateBusinessHours


T = TypeVar("T", bound="ChatWidgetUpdate")


@_attrs_define
class ChatWidgetUpdate:
    """
    Attributes:
        name (str | Unset):
        enabled (bool | Unset):
        allowed_origins (list[str] | Unset):
        greeting (str | Unset):
        team_name (str | Unset):
        accent_colour (str | Unset):
        position (ChatWidgetUpdatePosition | Unset):
        hide_branding (bool | Unset):
        ai_enabled (bool | Unset):
        offline_email (str | Unset):
        business_hours (ChatWidgetUpdateBusinessHours | Unset):
        prechat_enabled (bool | Unset):
        prechat_email_required (bool | Unset):
        proactive_message (str | Unset):
        proactive_after_seconds (int | Unset):
        proactive_path (str | Unset):
        translate_enabled (bool | Unset):
        team_language (str | Unset):
    """

    name: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    allowed_origins: list[str] | Unset = UNSET
    greeting: str | Unset = UNSET
    team_name: str | Unset = UNSET
    accent_colour: str | Unset = UNSET
    position: ChatWidgetUpdatePosition | Unset = UNSET
    hide_branding: bool | Unset = UNSET
    ai_enabled: bool | Unset = UNSET
    offline_email: str | Unset = UNSET
    business_hours: ChatWidgetUpdateBusinessHours | Unset = UNSET
    prechat_enabled: bool | Unset = UNSET
    prechat_email_required: bool | Unset = UNSET
    proactive_message: str | Unset = UNSET
    proactive_after_seconds: int | Unset = UNSET
    proactive_path: str | Unset = UNSET
    translate_enabled: bool | Unset = UNSET
    team_language: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        enabled = self.enabled

        allowed_origins: list[str] | Unset = UNSET
        if not isinstance(self.allowed_origins, Unset):
            allowed_origins = self.allowed_origins

        greeting = self.greeting

        team_name = self.team_name

        accent_colour = self.accent_colour

        position: str | Unset = UNSET
        if not isinstance(self.position, Unset):
            position = self.position.value

        hide_branding = self.hide_branding

        ai_enabled = self.ai_enabled

        offline_email = self.offline_email

        business_hours: dict[str, Any] | Unset = UNSET
        if not isinstance(self.business_hours, Unset):
            business_hours = self.business_hours.to_dict()

        prechat_enabled = self.prechat_enabled

        prechat_email_required = self.prechat_email_required

        proactive_message = self.proactive_message

        proactive_after_seconds = self.proactive_after_seconds

        proactive_path = self.proactive_path

        translate_enabled = self.translate_enabled

        team_language = self.team_language

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if allowed_origins is not UNSET:
            field_dict["allowed_origins"] = allowed_origins
        if greeting is not UNSET:
            field_dict["greeting"] = greeting
        if team_name is not UNSET:
            field_dict["team_name"] = team_name
        if accent_colour is not UNSET:
            field_dict["accent_colour"] = accent_colour
        if position is not UNSET:
            field_dict["position"] = position
        if hide_branding is not UNSET:
            field_dict["hide_branding"] = hide_branding
        if ai_enabled is not UNSET:
            field_dict["ai_enabled"] = ai_enabled
        if offline_email is not UNSET:
            field_dict["offline_email"] = offline_email
        if business_hours is not UNSET:
            field_dict["business_hours"] = business_hours
        if prechat_enabled is not UNSET:
            field_dict["prechat_enabled"] = prechat_enabled
        if prechat_email_required is not UNSET:
            field_dict["prechat_email_required"] = prechat_email_required
        if proactive_message is not UNSET:
            field_dict["proactive_message"] = proactive_message
        if proactive_after_seconds is not UNSET:
            field_dict["proactive_after_seconds"] = proactive_after_seconds
        if proactive_path is not UNSET:
            field_dict["proactive_path"] = proactive_path
        if translate_enabled is not UNSET:
            field_dict["translate_enabled"] = translate_enabled
        if team_language is not UNSET:
            field_dict["team_language"] = team_language

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_widget_update_business_hours import ChatWidgetUpdateBusinessHours  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        enabled = d.pop("enabled", UNSET)

        allowed_origins = cast(list[str], d.pop("allowed_origins", UNSET))

        greeting = d.pop("greeting", UNSET)

        team_name = d.pop("team_name", UNSET)

        accent_colour = d.pop("accent_colour", UNSET)

        _position = d.pop("position", UNSET)
        position: ChatWidgetUpdatePosition | Unset
        if isinstance(_position, Unset):
            position = UNSET
        else:
            position = ChatWidgetUpdatePosition(_position)

        hide_branding = d.pop("hide_branding", UNSET)

        ai_enabled = d.pop("ai_enabled", UNSET)

        offline_email = d.pop("offline_email", UNSET)

        _business_hours = d.pop("business_hours", UNSET)
        business_hours: ChatWidgetUpdateBusinessHours | Unset
        if isinstance(_business_hours, Unset):
            business_hours = UNSET
        else:
            business_hours = ChatWidgetUpdateBusinessHours.from_dict(_business_hours)

        prechat_enabled = d.pop("prechat_enabled", UNSET)

        prechat_email_required = d.pop("prechat_email_required", UNSET)

        proactive_message = d.pop("proactive_message", UNSET)

        proactive_after_seconds = d.pop("proactive_after_seconds", UNSET)

        proactive_path = d.pop("proactive_path", UNSET)

        translate_enabled = d.pop("translate_enabled", UNSET)

        team_language = d.pop("team_language", UNSET)

        chat_widget_update = cls(
            name=name,
            enabled=enabled,
            allowed_origins=allowed_origins,
            greeting=greeting,
            team_name=team_name,
            accent_colour=accent_colour,
            position=position,
            hide_branding=hide_branding,
            ai_enabled=ai_enabled,
            offline_email=offline_email,
            business_hours=business_hours,
            prechat_enabled=prechat_enabled,
            prechat_email_required=prechat_email_required,
            proactive_message=proactive_message,
            proactive_after_seconds=proactive_after_seconds,
            proactive_path=proactive_path,
            translate_enabled=translate_enabled,
            team_language=team_language,
        )

        chat_widget_update.additional_properties = d
        return chat_widget_update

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
