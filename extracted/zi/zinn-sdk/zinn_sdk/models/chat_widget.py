from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_widget_install import ChatWidgetInstall
from ..models.chat_widget_position import ChatWidgetPosition
from ..models.chat_widget_tier_source import ChatWidgetTierSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chat_ai_allowance import ChatAiAllowance
    from ..models.chat_widget_business_hours import ChatWidgetBusinessHours
    from ..models.chat_widget_limits import ChatWidgetLimits


T = TypeVar("T", bound="ChatWidget")


@_attrs_define
class ChatWidget:
    """
    Attributes:
        id (UUID):
        site_id (None | UUID):
        name (str):
        public_key (str):
        enabled (bool): Whether the chat renders. Created FALSE always: the plugin ships in the deploy footprint of
            every WordPress site we host, so a widget may exist for a customer who never asked for one.
        install (ChatWidgetInstall): How the chat reaches the site's pages (CHAT-UNIFY). `wordpress_managed`: a
            WordPress site we host, where the Zinn® Chat plugin is already installed and switching the chat on IS the
            install (the engine re-applies the site's managed constants on the `platform` queue). `snippet`: anything else;
            on a WordPress site hosted elsewhere the customer installs the plugin and pastes the key, on any other site the
            snippet.
        allowed_origins (list[str]): Origins the widget may be embedded on. An EMPTY list refuses every page rather than
            allowing any — this is the only control stopping somebody else's site opening conversations against this
            organisation.
        tier (str): The tier this widget is on. Since 2026-09-29 hosting includes no Premium, so this is the tier that
            was bought (the same value as `purchased_tier`).
        tier_source (ChatWidgetTierSource): Why the widget is on that tier: `purchase` means the Premium extra was
            bought for this site, `free` means it was not. (`hosting` was retired on 2026-09-29 with the hosting inclusion.)
        purchased_tier (str): The tier actually PAID for.
        greeting (str):
        team_name (str):
        accent_colour (str):
        position (ChatWidgetPosition):
        hide_branding (bool):
        logo_url (str): The uploaded logo, or empty. Shown here whatever the tier so the customer sees what is stored;
            visitors are served it only on Premium.
        ai_enabled (bool):
        offline_email (str):
        open_now (bool): Whether the chat currently reads as open. Opening hours are a Premium setting, so a free chat
            is always open whatever hours it has stored.
        ai_allowance (ChatAiAllowance):
        limits (ChatWidgetLimits):
        premium_extra_code (str): The catalogue code to buy for the premium tier.
        business_hours (ChatWidgetBusinessHours | Unset):
        prechat_enabled (bool | Unset):
        prechat_email_required (bool | Unset):
        proactive_message (str | Unset):
        proactive_after_seconds (int | Unset):
        proactive_path (str | Unset):
        translate_enabled (bool | Unset):
        team_language (str | Unset):
    """

    id: UUID
    site_id: None | UUID
    name: str
    public_key: str
    enabled: bool
    install: ChatWidgetInstall
    allowed_origins: list[str]
    tier: str
    tier_source: ChatWidgetTierSource
    purchased_tier: str
    greeting: str
    team_name: str
    accent_colour: str
    position: ChatWidgetPosition
    hide_branding: bool
    logo_url: str
    ai_enabled: bool
    offline_email: str
    open_now: bool
    ai_allowance: ChatAiAllowance
    limits: ChatWidgetLimits
    premium_extra_code: str
    business_hours: ChatWidgetBusinessHours | Unset = UNSET
    prechat_enabled: bool | Unset = UNSET
    prechat_email_required: bool | Unset = UNSET
    proactive_message: str | Unset = UNSET
    proactive_after_seconds: int | Unset = UNSET
    proactive_path: str | Unset = UNSET
    translate_enabled: bool | Unset = UNSET
    team_language: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        name = self.name

        public_key = self.public_key

        enabled = self.enabled

        install = self.install.value

        allowed_origins = self.allowed_origins

        tier = self.tier

        tier_source = self.tier_source.value

        purchased_tier = self.purchased_tier

        greeting = self.greeting

        team_name = self.team_name

        accent_colour = self.accent_colour

        position = self.position.value

        hide_branding = self.hide_branding

        logo_url = self.logo_url

        ai_enabled = self.ai_enabled

        offline_email = self.offline_email

        open_now = self.open_now

        ai_allowance = self.ai_allowance.to_dict()

        limits = self.limits.to_dict()

        premium_extra_code = self.premium_extra_code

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
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "name": name,
                "public_key": public_key,
                "enabled": enabled,
                "install": install,
                "allowed_origins": allowed_origins,
                "tier": tier,
                "tier_source": tier_source,
                "purchased_tier": purchased_tier,
                "greeting": greeting,
                "team_name": team_name,
                "accent_colour": accent_colour,
                "position": position,
                "hide_branding": hide_branding,
                "logo_url": logo_url,
                "ai_enabled": ai_enabled,
                "offline_email": offline_email,
                "open_now": open_now,
                "ai_allowance": ai_allowance,
                "limits": limits,
                "premium_extra_code": premium_extra_code,
            }
        )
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
        from ..models.chat_ai_allowance import ChatAiAllowance  # noqa: PLC0415
        from ..models.chat_widget_business_hours import ChatWidgetBusinessHours  # noqa: PLC0415
        from ..models.chat_widget_limits import ChatWidgetLimits  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        name = d.pop("name")

        public_key = d.pop("public_key")

        enabled = d.pop("enabled")

        install = ChatWidgetInstall(d.pop("install"))

        allowed_origins = cast(list[str], d.pop("allowed_origins"))

        tier = d.pop("tier")

        tier_source = ChatWidgetTierSource(d.pop("tier_source"))

        purchased_tier = d.pop("purchased_tier")

        greeting = d.pop("greeting")

        team_name = d.pop("team_name")

        accent_colour = d.pop("accent_colour")

        position = ChatWidgetPosition(d.pop("position"))

        hide_branding = d.pop("hide_branding")

        logo_url = d.pop("logo_url")

        ai_enabled = d.pop("ai_enabled")

        offline_email = d.pop("offline_email")

        open_now = d.pop("open_now")

        ai_allowance = ChatAiAllowance.from_dict(d.pop("ai_allowance"))

        limits = ChatWidgetLimits.from_dict(d.pop("limits"))

        premium_extra_code = d.pop("premium_extra_code")

        _business_hours = d.pop("business_hours", UNSET)
        business_hours: ChatWidgetBusinessHours | Unset
        if isinstance(_business_hours, Unset):
            business_hours = UNSET
        else:
            business_hours = ChatWidgetBusinessHours.from_dict(_business_hours)

        prechat_enabled = d.pop("prechat_enabled", UNSET)

        prechat_email_required = d.pop("prechat_email_required", UNSET)

        proactive_message = d.pop("proactive_message", UNSET)

        proactive_after_seconds = d.pop("proactive_after_seconds", UNSET)

        proactive_path = d.pop("proactive_path", UNSET)

        translate_enabled = d.pop("translate_enabled", UNSET)

        team_language = d.pop("team_language", UNSET)

        chat_widget = cls(
            id=id,
            site_id=site_id,
            name=name,
            public_key=public_key,
            enabled=enabled,
            install=install,
            allowed_origins=allowed_origins,
            tier=tier,
            tier_source=tier_source,
            purchased_tier=purchased_tier,
            greeting=greeting,
            team_name=team_name,
            accent_colour=accent_colour,
            position=position,
            hide_branding=hide_branding,
            logo_url=logo_url,
            ai_enabled=ai_enabled,
            offline_email=offline_email,
            open_now=open_now,
            ai_allowance=ai_allowance,
            limits=limits,
            premium_extra_code=premium_extra_code,
            business_hours=business_hours,
            prechat_enabled=prechat_enabled,
            prechat_email_required=prechat_email_required,
            proactive_message=proactive_message,
            proactive_after_seconds=proactive_after_seconds,
            proactive_path=proactive_path,
            translate_enabled=translate_enabled,
            team_language=team_language,
        )

        chat_widget.additional_properties = d
        return chat_widget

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
