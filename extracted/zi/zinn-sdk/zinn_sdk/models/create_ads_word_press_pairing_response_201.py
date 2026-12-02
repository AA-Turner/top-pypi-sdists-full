from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_word_press_site_click_shield_refusal_type_1 import AdsWordPressSiteClickShieldRefusalType1
from ..models.ads_word_press_site_click_shield_refusal_type_2_type_1 import AdsWordPressSiteClickShieldRefusalType2Type1
from ..models.ads_word_press_site_click_shield_refusal_type_3_type_1 import AdsWordPressSiteClickShieldRefusalType3Type1
from ..models.ads_word_press_site_mode import AdsWordPressSiteMode
from ..models.ads_word_press_site_status import AdsWordPressSiteStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_word_press_site_zaraz_health import AdsWordPressSiteZarazHealth


T = TypeVar("T", bound="CreateAdsWordPressPairingResponse201")


@_attrs_define
class CreateAdsWordPressPairingResponse201:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        status (AdsWordPressSiteStatus):
        site_host (str):
        cloudflare_detected (bool):
        click_shield_refusal (AdsWordPressSiteClickShieldRefusalType1 | AdsWordPressSiteClickShieldRefusalType2Type1 |
            AdsWordPressSiteClickShieldRefusalType3Type1 | None): Why this site's paid clicks are not checked now: a site
            Zinn Digital® does not host needs the click-shield add-on (or a plan that carries it), and the account must be
            in good standing. The card shows the add-on offer or the billing link instead.
        mode (AdsWordPressSiteMode):
        offer_zaraz (bool):
        zaraz_health (AdsWordPressSiteZarazHealth): Zaraz-sent purchases vs network-credited, per SITE: compared only
            when the organisation's credit can be attributed to this site (it is the only connected WordPress site, enabled
            site tag and recorded sale host in the window); otherwise `cannotAttribute` with `credited` null — never a gap
            alarm, never a hidden loss. WPPAID: first, each path on its own over the last 7 complete UTC days (`paths`; null
            for a plugin build that reports no per-path counts) — the browser path (purchases handed to Zaraz vs Zaraz
            purchases on order pages, less those withheld for want of consent) and the server upload (orders it delivered vs
            paid orders queued). The ad network de-duplicates the two, so its credit alone hides a Zaraz loss; a short path
            makes the status `pathShort` and `short_path` names it.
        code (str):  Example: 7KQ2-M9XD-4RTB.
        site_url (str | Unset):
        token_hint (str | Unset): The token's last 4 characters.
        plugin_version (str | Unset):
        wp_version (str | Unset):
        tag_id (None | Unset | UUID): The site's tag in "Install on any site" (`null` = none for this host).
        tag_enabled (bool | Unset): Whether that tag loads (browser mode sends nothing without it).
        pairing_expires_at (datetime.datetime | None | Unset):
        last_seen_at (datetime.datetime | None | Unset):
        claimed_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    status: AdsWordPressSiteStatus
    site_host: str
    cloudflare_detected: bool
    click_shield_refusal: (
        AdsWordPressSiteClickShieldRefusalType1
        | AdsWordPressSiteClickShieldRefusalType2Type1
        | AdsWordPressSiteClickShieldRefusalType3Type1
        | None
    )
    mode: AdsWordPressSiteMode
    offer_zaraz: bool
    zaraz_health: AdsWordPressSiteZarazHealth
    code: str
    site_url: str | Unset = UNSET
    token_hint: str | Unset = UNSET
    plugin_version: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    tag_id: None | Unset | UUID = UNSET
    tag_enabled: bool | Unset = UNSET
    pairing_expires_at: datetime.datetime | None | Unset = UNSET
    last_seen_at: datetime.datetime | None | Unset = UNSET
    claimed_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        status = self.status.value

        site_host = self.site_host

        cloudflare_detected = self.cloudflare_detected

        click_shield_refusal: None | str
        if isinstance(self.click_shield_refusal, AdsWordPressSiteClickShieldRefusalType1):
            click_shield_refusal = self.click_shield_refusal.value
        elif isinstance(self.click_shield_refusal, AdsWordPressSiteClickShieldRefusalType2Type1):
            click_shield_refusal = self.click_shield_refusal.value
        elif isinstance(self.click_shield_refusal, AdsWordPressSiteClickShieldRefusalType3Type1):
            click_shield_refusal = self.click_shield_refusal.value
        else:
            click_shield_refusal = self.click_shield_refusal

        mode = self.mode.value

        offer_zaraz = self.offer_zaraz

        zaraz_health = self.zaraz_health.to_dict()

        code = self.code

        site_url = self.site_url

        token_hint = self.token_hint

        plugin_version = self.plugin_version

        wp_version = self.wp_version

        tag_id: None | str | Unset
        if isinstance(self.tag_id, Unset):
            tag_id = UNSET
        elif isinstance(self.tag_id, UUID):
            tag_id = str(self.tag_id)
        else:
            tag_id = self.tag_id

        tag_enabled = self.tag_enabled

        pairing_expires_at: None | str | Unset
        if isinstance(self.pairing_expires_at, Unset):
            pairing_expires_at = UNSET
        elif isinstance(self.pairing_expires_at, datetime.datetime):
            pairing_expires_at = self.pairing_expires_at.isoformat()
        else:
            pairing_expires_at = self.pairing_expires_at

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        claimed_at: None | str | Unset
        if isinstance(self.claimed_at, Unset):
            claimed_at = UNSET
        elif isinstance(self.claimed_at, datetime.datetime):
            claimed_at = self.claimed_at.isoformat()
        else:
            claimed_at = self.claimed_at

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "status": status,
                "site_host": site_host,
                "cloudflare_detected": cloudflare_detected,
                "click_shield_refusal": click_shield_refusal,
                "mode": mode,
                "offer_zaraz": offer_zaraz,
                "zaraz_health": zaraz_health,
                "code": code,
            }
        )
        if site_url is not UNSET:
            field_dict["site_url"] = site_url
        if token_hint is not UNSET:
            field_dict["token_hint"] = token_hint
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if tag_id is not UNSET:
            field_dict["tag_id"] = tag_id
        if tag_enabled is not UNSET:
            field_dict["tag_enabled"] = tag_enabled
        if pairing_expires_at is not UNSET:
            field_dict["pairing_expires_at"] = pairing_expires_at
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at
        if claimed_at is not UNSET:
            field_dict["claimed_at"] = claimed_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_word_press_site_zaraz_health import AdsWordPressSiteZarazHealth  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        status = AdsWordPressSiteStatus(d.pop("status"))

        site_host = d.pop("site_host")

        cloudflare_detected = d.pop("cloudflare_detected")

        def _parse_click_shield_refusal(
            data: object,
        ) -> (
            AdsWordPressSiteClickShieldRefusalType1
            | AdsWordPressSiteClickShieldRefusalType2Type1
            | AdsWordPressSiteClickShieldRefusalType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                click_shield_refusal_type_1 = AdsWordPressSiteClickShieldRefusalType1(data)

                return click_shield_refusal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                click_shield_refusal_type_2_type_1 = AdsWordPressSiteClickShieldRefusalType2Type1(data)

                return click_shield_refusal_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                click_shield_refusal_type_3_type_1 = AdsWordPressSiteClickShieldRefusalType3Type1(data)

                return click_shield_refusal_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsWordPressSiteClickShieldRefusalType1
                | AdsWordPressSiteClickShieldRefusalType2Type1
                | AdsWordPressSiteClickShieldRefusalType3Type1
                | None,
                data,
            )

        click_shield_refusal = _parse_click_shield_refusal(d.pop("click_shield_refusal"))

        mode = AdsWordPressSiteMode(d.pop("mode"))

        offer_zaraz = d.pop("offer_zaraz")

        zaraz_health = AdsWordPressSiteZarazHealth.from_dict(d.pop("zaraz_health"))

        code = d.pop("code")

        site_url = d.pop("site_url", UNSET)

        token_hint = d.pop("token_hint", UNSET)

        plugin_version = d.pop("plugin_version", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        def _parse_tag_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                tag_id_type_0 = UUID(data)

                return tag_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        tag_id = _parse_tag_id(d.pop("tag_id", UNSET))

        tag_enabled = d.pop("tag_enabled", UNSET)

        def _parse_pairing_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pairing_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return pairing_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        pairing_expires_at = _parse_pairing_expires_at(d.pop("pairing_expires_at", UNSET))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        def _parse_claimed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                claimed_at_type_0 = datetime.datetime.fromisoformat(data)

                return claimed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        claimed_at = _parse_claimed_at(d.pop("claimed_at", UNSET))

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        create_ads_word_press_pairing_response_201 = cls(
            id=id,
            org_id=org_id,
            status=status,
            site_host=site_host,
            cloudflare_detected=cloudflare_detected,
            click_shield_refusal=click_shield_refusal,
            mode=mode,
            offer_zaraz=offer_zaraz,
            zaraz_health=zaraz_health,
            code=code,
            site_url=site_url,
            token_hint=token_hint,
            plugin_version=plugin_version,
            wp_version=wp_version,
            tag_id=tag_id,
            tag_enabled=tag_enabled,
            pairing_expires_at=pairing_expires_at,
            last_seen_at=last_seen_at,
            claimed_at=claimed_at,
            created_at=created_at,
        )

        create_ads_word_press_pairing_response_201.additional_properties = d
        return create_ads_word_press_pairing_response_201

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
