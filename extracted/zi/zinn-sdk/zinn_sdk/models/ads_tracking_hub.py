from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_tracking_hub_conversions import AdsTrackingHubConversions
    from ..models.ads_tracking_hub_server_keys_item import AdsTrackingHubServerKeysItem
    from ..models.ads_tracking_hub_server_routes import AdsTrackingHubServerRoutes
    from ..models.ads_tracking_hub_server_sends import AdsTrackingHubServerSends
    from ..models.ads_tracking_hub_tags import AdsTrackingHubTags


T = TypeVar("T", bound="AdsTrackingHub")


@_attrs_define
class AdsTrackingHub:
    """One organisation's tracking hub.

    Attributes:
        org_id (UUID):
        tags (AdsTrackingHubTags): Network -> its browser tag id (google_ads, ga4, microsoft_uet, meta_pixel,
            tiktok_pixel, linkedin_insight, x_pixel, pinterest_tag, amazon_tag, chatgpt_pixel; reddit_pixel on the platform
            organisation's hub only — REDDIT-PIXEL, refused as badNetwork for every other organisation).
        conversions (AdsTrackingHubConversions): Network -> outcome kind -> conversion id (a Google Ads label, a Meta
            custom conversion, a TikTok event …).
        server_keys (list[AdsTrackingHubServerKeysItem]):
        server_routes (AdsTrackingHubServerRoutes): Network -> how its server-side conversions travel.
        server_sends (AdsTrackingHubServerSends): Key kind -> what that key really sent, computed from the per-outcome
            delivery receipts. Only outcomes whose source reported ad_user_data consent GRANTED are sent, with the hashed
            e-mail only.
        networks (list[str]):
        kinds (list[str]):
        version (int): 0 when no hub has been saved yet.
        updated_at (datetime.datetime | None):
    """

    org_id: UUID
    tags: AdsTrackingHubTags
    conversions: AdsTrackingHubConversions
    server_keys: list[AdsTrackingHubServerKeysItem]
    server_routes: AdsTrackingHubServerRoutes
    server_sends: AdsTrackingHubServerSends
    networks: list[str]
    kinds: list[str]
    version: int
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        tags = self.tags.to_dict()

        conversions = self.conversions.to_dict()

        server_keys = []
        for server_keys_item_data in self.server_keys:
            server_keys_item = server_keys_item_data.to_dict()
            server_keys.append(server_keys_item)

        server_routes = self.server_routes.to_dict()

        server_sends = self.server_sends.to_dict()

        networks = self.networks

        kinds = self.kinds

        version = self.version

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "tags": tags,
                "conversions": conversions,
                "server_keys": server_keys,
                "server_routes": server_routes,
                "server_sends": server_sends,
                "networks": networks,
                "kinds": kinds,
                "version": version,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_hub_conversions import AdsTrackingHubConversions  # noqa: PLC0415
        from ..models.ads_tracking_hub_server_keys_item import AdsTrackingHubServerKeysItem  # noqa: PLC0415
        from ..models.ads_tracking_hub_server_routes import AdsTrackingHubServerRoutes  # noqa: PLC0415
        from ..models.ads_tracking_hub_server_sends import AdsTrackingHubServerSends  # noqa: PLC0415
        from ..models.ads_tracking_hub_tags import AdsTrackingHubTags  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        tags = AdsTrackingHubTags.from_dict(d.pop("tags"))

        conversions = AdsTrackingHubConversions.from_dict(d.pop("conversions"))

        server_keys = []
        _server_keys = d.pop("server_keys")
        for server_keys_item_data in _server_keys:
            server_keys_item = AdsTrackingHubServerKeysItem.from_dict(server_keys_item_data)

            server_keys.append(server_keys_item)

        server_routes = AdsTrackingHubServerRoutes.from_dict(d.pop("server_routes"))

        server_sends = AdsTrackingHubServerSends.from_dict(d.pop("server_sends"))

        networks = cast(list[str], d.pop("networks"))

        kinds = cast(list[str], d.pop("kinds"))

        version = d.pop("version")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        ads_tracking_hub = cls(
            org_id=org_id,
            tags=tags,
            conversions=conversions,
            server_keys=server_keys,
            server_routes=server_routes,
            server_sends=server_sends,
            networks=networks,
            kinds=kinds,
            version=version,
            updated_at=updated_at,
        )

        ads_tracking_hub.additional_properties = d
        return ads_tracking_hub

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
