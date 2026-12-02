from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_word_press_config_mode import AdsWordPressConfigMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_word_press_config_shield import AdsWordPressConfigShield
    from ..models.ads_word_press_config_tag_type_0 import AdsWordPressConfigTagType0


T = TypeVar("T", bound="AdsWordPressConfig")


@_attrs_define
class AdsWordPressConfig:
    """What the Zinn® Ads plugin needs to run. Public ids only, never a credential.

    Attributes:
        site_id (UUID):
        site_host (str):
        mode (AdsWordPressConfigMode):
        cloudflare_detected (bool):
        offer_zaraz (bool):
        heartbeat_seconds (int):
        shield (AdsWordPressConfigShield):
        tag (AdsWordPressConfigTagType0 | None | Unset): The site's Zinn® Ads tag (the same `AdsSiteTag` "Install on any
            site" edits; claiming a host creates or links it). Browser mode loads `script_url` and hands each conversion to
            it. `null` when the tag was deleted or switched off there.
        ref_prefix (str | Unset): The site's order-reference prefix: an order's transaction id is `<ref_prefix>-<order
            number>` in the browser tag and the server-side upload alike.
    """

    site_id: UUID
    site_host: str
    mode: AdsWordPressConfigMode
    cloudflare_detected: bool
    offer_zaraz: bool
    heartbeat_seconds: int
    shield: AdsWordPressConfigShield
    tag: AdsWordPressConfigTagType0 | None | Unset = UNSET
    ref_prefix: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_word_press_config_tag_type_0 import AdsWordPressConfigTagType0  # noqa: PLC0415

        site_id = str(self.site_id)

        site_host = self.site_host

        mode = self.mode.value

        cloudflare_detected = self.cloudflare_detected

        offer_zaraz = self.offer_zaraz

        heartbeat_seconds = self.heartbeat_seconds

        shield = self.shield.to_dict()

        tag: dict[str, Any] | None | Unset
        if isinstance(self.tag, Unset):
            tag = UNSET
        elif isinstance(self.tag, AdsWordPressConfigTagType0):
            tag = self.tag.to_dict()
        else:
            tag = self.tag

        ref_prefix = self.ref_prefix

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "site_host": site_host,
                "mode": mode,
                "cloudflare_detected": cloudflare_detected,
                "offer_zaraz": offer_zaraz,
                "heartbeat_seconds": heartbeat_seconds,
                "shield": shield,
            }
        )
        if tag is not UNSET:
            field_dict["tag"] = tag
        if ref_prefix is not UNSET:
            field_dict["ref_prefix"] = ref_prefix

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_word_press_config_shield import AdsWordPressConfigShield  # noqa: PLC0415
        from ..models.ads_word_press_config_tag_type_0 import AdsWordPressConfigTagType0  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        site_host = d.pop("site_host")

        mode = AdsWordPressConfigMode(d.pop("mode"))

        cloudflare_detected = d.pop("cloudflare_detected")

        offer_zaraz = d.pop("offer_zaraz")

        heartbeat_seconds = d.pop("heartbeat_seconds")

        shield = AdsWordPressConfigShield.from_dict(d.pop("shield"))

        def _parse_tag(data: object) -> AdsWordPressConfigTagType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                tag_type_0 = AdsWordPressConfigTagType0.from_dict(data)

                return tag_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsWordPressConfigTagType0 | None | Unset, data)

        tag = _parse_tag(d.pop("tag", UNSET))

        ref_prefix = d.pop("ref_prefix", UNSET)

        ads_word_press_config = cls(
            site_id=site_id,
            site_host=site_host,
            mode=mode,
            cloudflare_detected=cloudflare_detected,
            offer_zaraz=offer_zaraz,
            heartbeat_seconds=heartbeat_seconds,
            shield=shield,
            tag=tag,
            ref_prefix=ref_prefix,
        )

        ads_word_press_config.additional_properties = d
        return ads_word_press_config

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
