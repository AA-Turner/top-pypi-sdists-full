from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_chat_config_position import PublicChatConfigPosition
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_chat_config_prechat import PublicChatConfigPrechat
    from ..models.public_chat_config_proactive import PublicChatConfigProactive
    from ..models.public_chat_config_strings import PublicChatConfigStrings
    from ..models.public_chat_desk import PublicChatDesk


T = TypeVar("T", bound="PublicChatConfig")


@_attrs_define
class PublicChatConfig:
    """
    Attributes:
        widget_id (UUID):
        branding (bool): Whether "Powered by Zinn® Chat" is shown. Decided by the TIER, not by the widget's own flag — a
            customer who downgrades stops hiding our mark without anybody editing their settings.
        online (bool): Whether a person is likely to answer, from the customer's declared business hours. Not operator
            presence: that would need the dashboard to hold a socket open, which this design deliberately refuses. Opening
            hours are a Premium setting, so a free chat reads as always online. ⭐ On OUR OWN chat it is staff presence
            instead: true while a member of staff has the admin live-chat inbox open.
        team_name (str | Unset):
        greeting (str | Unset):
        accent_colour (str | Unset):
        position (PublicChatConfigPosition | Unset):
        logo_url (str | Unset): The customer's logo for the chat header, or empty. Served only when the chat is on
            Premium, the same tier gate as `branding`.
        ai_enabled (bool | Unset):
        prechat (PublicChatConfigPrechat | Unset): Present only when the form is switched on AND the tier includes it
            (Premium): the widget asks name, email and question before the first message.
        proactive (PublicChatConfigProactive | Unset): Present only when a proactive bubble is set AND the tier includes
            it (Premium). Shown on the page only, `after` seconds in, when the path contains `path`.
        strings (PublicChatConfigStrings | Unset): The widget's own words in the visitor's language (`?locale=`).
        desk (PublicChatDesk | Unset): Present only on OUR OWN chat (zinndigital.com and the product sites): the extra
            routes the launcher offers — a ticket form and links — and the Turnstile site key the ticket form must solve
            (`null` when Turnstile is not configured).
    """

    widget_id: UUID
    branding: bool
    online: bool
    team_name: str | Unset = UNSET
    greeting: str | Unset = UNSET
    accent_colour: str | Unset = UNSET
    position: PublicChatConfigPosition | Unset = UNSET
    logo_url: str | Unset = UNSET
    ai_enabled: bool | Unset = UNSET
    prechat: PublicChatConfigPrechat | Unset = UNSET
    proactive: PublicChatConfigProactive | Unset = UNSET
    strings: PublicChatConfigStrings | Unset = UNSET
    desk: PublicChatDesk | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        widget_id = str(self.widget_id)

        branding = self.branding

        online = self.online

        team_name = self.team_name

        greeting = self.greeting

        accent_colour = self.accent_colour

        position: str | Unset = UNSET
        if not isinstance(self.position, Unset):
            position = self.position.value

        logo_url = self.logo_url

        ai_enabled = self.ai_enabled

        prechat: dict[str, Any] | Unset = UNSET
        if not isinstance(self.prechat, Unset):
            prechat = self.prechat.to_dict()

        proactive: dict[str, Any] | Unset = UNSET
        if not isinstance(self.proactive, Unset):
            proactive = self.proactive.to_dict()

        strings: dict[str, Any] | Unset = UNSET
        if not isinstance(self.strings, Unset):
            strings = self.strings.to_dict()

        desk: dict[str, Any] | Unset = UNSET
        if not isinstance(self.desk, Unset):
            desk = self.desk.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "widget_id": widget_id,
                "branding": branding,
                "online": online,
            }
        )
        if team_name is not UNSET:
            field_dict["team_name"] = team_name
        if greeting is not UNSET:
            field_dict["greeting"] = greeting
        if accent_colour is not UNSET:
            field_dict["accent_colour"] = accent_colour
        if position is not UNSET:
            field_dict["position"] = position
        if logo_url is not UNSET:
            field_dict["logo_url"] = logo_url
        if ai_enabled is not UNSET:
            field_dict["ai_enabled"] = ai_enabled
        if prechat is not UNSET:
            field_dict["prechat"] = prechat
        if proactive is not UNSET:
            field_dict["proactive"] = proactive
        if strings is not UNSET:
            field_dict["strings"] = strings
        if desk is not UNSET:
            field_dict["desk"] = desk

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_chat_config_prechat import PublicChatConfigPrechat  # noqa: PLC0415
        from ..models.public_chat_config_proactive import PublicChatConfigProactive  # noqa: PLC0415
        from ..models.public_chat_config_strings import PublicChatConfigStrings  # noqa: PLC0415
        from ..models.public_chat_desk import PublicChatDesk  # noqa: PLC0415

        d = dict(src_dict)
        widget_id = UUID(d.pop("widget_id"))

        branding = d.pop("branding")

        online = d.pop("online")

        team_name = d.pop("team_name", UNSET)

        greeting = d.pop("greeting", UNSET)

        accent_colour = d.pop("accent_colour", UNSET)

        _position = d.pop("position", UNSET)
        position: PublicChatConfigPosition | Unset
        if isinstance(_position, Unset):
            position = UNSET
        else:
            position = PublicChatConfigPosition(_position)

        logo_url = d.pop("logo_url", UNSET)

        ai_enabled = d.pop("ai_enabled", UNSET)

        _prechat = d.pop("prechat", UNSET)
        prechat: PublicChatConfigPrechat | Unset
        if isinstance(_prechat, Unset):
            prechat = UNSET
        else:
            prechat = PublicChatConfigPrechat.from_dict(_prechat)

        _proactive = d.pop("proactive", UNSET)
        proactive: PublicChatConfigProactive | Unset
        if isinstance(_proactive, Unset):
            proactive = UNSET
        else:
            proactive = PublicChatConfigProactive.from_dict(_proactive)

        _strings = d.pop("strings", UNSET)
        strings: PublicChatConfigStrings | Unset
        if isinstance(_strings, Unset):
            strings = UNSET
        else:
            strings = PublicChatConfigStrings.from_dict(_strings)

        _desk = d.pop("desk", UNSET)
        desk: PublicChatDesk | Unset
        if isinstance(_desk, Unset):
            desk = UNSET
        else:
            desk = PublicChatDesk.from_dict(_desk)

        public_chat_config = cls(
            widget_id=widget_id,
            branding=branding,
            online=online,
            team_name=team_name,
            greeting=greeting,
            accent_colour=accent_colour,
            position=position,
            logo_url=logo_url,
            ai_enabled=ai_enabled,
            prechat=prechat,
            proactive=proactive,
            strings=strings,
            desk=desk,
        )

        public_chat_config.additional_properties = d
        return public_chat_config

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
