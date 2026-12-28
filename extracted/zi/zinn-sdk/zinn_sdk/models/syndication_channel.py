from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.syndication_channel_auth_kind import SyndicationChannelAuthKind
from ..models.syndication_channel_oauth_provider import SyndicationChannelOauthProvider
from ..models.syndication_channel_tier import SyndicationChannelTier

if TYPE_CHECKING:
    from ..models.syndication_connect_field import SyndicationConnectField


T = TypeVar("T", bound="SyndicationChannel")


@_attrs_define
class SyndicationChannel:
    """One channel the platform can post to.

    Attributes:
        key (str):  Example: bluesky.
        auth_kind (SyndicationChannelAuthKind): `webhook` (paste a URL), `token` (paste a key) or `oauth` (click Connect
            — we hold the approved app, so it is one click rather than a developer portal).
        tier (SyndicationChannelTier): `open` works the day it ships; `review` means our app is in review and the
            customer may bring their own meanwhile; `byo` means the customer's own app always, by ruling (Reddit).
        connect_fields (list[SyndicationConnectField]): ⛔ `connect_fields`, not `fields` — `Serializer.fields` is DRF's
            own bound-field mapping and a wire field with that name shadows machinery inside the framework.
        capabilities (list[str]): `syndication:*` ids this channel genuinely has. A field the channel cannot carry is
            reported on the post's `dropped`, never silently omitted.
        character_limit (int | None): ⛔ `null` means "no meaningful limit", NOT unlimited. The number is given to the
            writer; nothing is ever truncated to fit it.
        cost_per_link_post_micros (int): What one LINK-bearing post costs us, in USD micros. Ours always carries a link,
            so this — never a headline per-post price — is what a credit line is priced on. X is 200000 (\\$0.20) against
            15000 without a link.
        warning_code (str): A machine code for a warning the UI must show ABOVE the connect button, or "".
            `reddit_link_posts`, `instagram_no_link`.
        oauth_provider (SyndicationChannelOauthProvider): The one-click "Connect with" flow for this channel (`meta` for
            Facebook Pages and Instagram, `linkedin` for LinkedIn pages, `tiktok` for a TikTok account, `reddit` for a
            Reddit profile plus the subreddits it moderates, `pinterest` for each board, `google_business` for each Business
            Profile location, `youtube` for the signed-in channel, `x` for the signed-in X account, `threads` for the
            signed-in Threads profile), or "" when there is none. Start it with `startSyndicationOAuth`.
        oauth_ready (bool): Whether our app for `oauth_provider` is configured and this channel is on offer to the
            organisation. `false` hides the button; the token form still works.
    """

    key: str
    auth_kind: SyndicationChannelAuthKind
    tier: SyndicationChannelTier
    connect_fields: list[SyndicationConnectField]
    capabilities: list[str]
    character_limit: int | None
    cost_per_link_post_micros: int
    warning_code: str
    oauth_provider: SyndicationChannelOauthProvider
    oauth_ready: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        auth_kind = self.auth_kind.value

        tier = self.tier.value

        connect_fields = []
        for connect_fields_item_data in self.connect_fields:
            connect_fields_item = connect_fields_item_data.to_dict()
            connect_fields.append(connect_fields_item)

        capabilities = self.capabilities

        character_limit: int | None
        character_limit = self.character_limit

        cost_per_link_post_micros = self.cost_per_link_post_micros

        warning_code = self.warning_code

        oauth_provider = self.oauth_provider.value

        oauth_ready = self.oauth_ready

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "auth_kind": auth_kind,
                "tier": tier,
                "connect_fields": connect_fields,
                "capabilities": capabilities,
                "character_limit": character_limit,
                "cost_per_link_post_micros": cost_per_link_post_micros,
                "warning_code": warning_code,
                "oauth_provider": oauth_provider,
                "oauth_ready": oauth_ready,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.syndication_connect_field import SyndicationConnectField  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        auth_kind = SyndicationChannelAuthKind(d.pop("auth_kind"))

        tier = SyndicationChannelTier(d.pop("tier"))

        connect_fields = []
        _connect_fields = d.pop("connect_fields")
        for connect_fields_item_data in _connect_fields:
            connect_fields_item = SyndicationConnectField.from_dict(connect_fields_item_data)

            connect_fields.append(connect_fields_item)

        capabilities = cast(list[str], d.pop("capabilities"))

        def _parse_character_limit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        character_limit = _parse_character_limit(d.pop("character_limit"))

        cost_per_link_post_micros = d.pop("cost_per_link_post_micros")

        warning_code = d.pop("warning_code")

        oauth_provider = SyndicationChannelOauthProvider(d.pop("oauth_provider"))

        oauth_ready = d.pop("oauth_ready")

        syndication_channel = cls(
            key=key,
            auth_kind=auth_kind,
            tier=tier,
            connect_fields=connect_fields,
            capabilities=capabilities,
            character_limit=character_limit,
            cost_per_link_post_micros=cost_per_link_post_micros,
            warning_code=warning_code,
            oauth_provider=oauth_provider,
            oauth_ready=oauth_ready,
        )

        syndication_channel.additional_properties = d
        return syndication_channel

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
