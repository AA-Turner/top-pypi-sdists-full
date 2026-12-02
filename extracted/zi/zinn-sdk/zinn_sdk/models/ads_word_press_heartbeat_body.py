from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_word_press_heartbeat_body_mode import AdsWordPressHeartbeatBodyMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_word_press_heartbeat_body_orders_reported import AdsWordPressHeartbeatBodyOrdersReported
    from ..models.ads_word_press_heartbeat_body_zaraz_declined import AdsWordPressHeartbeatBodyZarazDeclined
    from ..models.ads_word_press_heartbeat_body_zaraz_delivered import AdsWordPressHeartbeatBodyZarazDelivered
    from ..models.ads_word_press_heartbeat_body_zaraz_sent import AdsWordPressHeartbeatBodyZarazSent


T = TypeVar("T", bound="AdsWordPressHeartbeatBody")


@_attrs_define
class AdsWordPressHeartbeatBody:
    """
    Attributes:
        plugin_version (str | Unset):
        wp_version (str | Unset):
        cloudflare (bool | Unset):
        mode (AdsWordPressHeartbeatBodyMode | Unset):
        zaraz_sent (AdsWordPressHeartbeatBodyZarazSent | Unset): {"YYYY-MM-DD": purchases sent through Zaraz that day}
        zaraz_delivered (AdsWordPressHeartbeatBodyZarazDelivered | Unset): {"YYYY-MM-DD": of those, handed to Zaraz in
            the browser}
        zaraz_declined (AdsWordPressHeartbeatBodyZarazDeclined | Unset): {"YYYY-MM-DD": of those, withheld because the
            visitor declined ad cookies}
        orders_reported (AdsWordPressHeartbeatBodyOrdersReported | Unset): {"YYYY-MM-DD": paid orders queued for the
            server-side upload}
    """

    plugin_version: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    cloudflare: bool | Unset = UNSET
    mode: AdsWordPressHeartbeatBodyMode | Unset = UNSET
    zaraz_sent: AdsWordPressHeartbeatBodyZarazSent | Unset = UNSET
    zaraz_delivered: AdsWordPressHeartbeatBodyZarazDelivered | Unset = UNSET
    zaraz_declined: AdsWordPressHeartbeatBodyZarazDeclined | Unset = UNSET
    orders_reported: AdsWordPressHeartbeatBodyOrdersReported | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plugin_version = self.plugin_version

        wp_version = self.wp_version

        cloudflare = self.cloudflare

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        zaraz_sent: dict[str, Any] | Unset = UNSET
        if not isinstance(self.zaraz_sent, Unset):
            zaraz_sent = self.zaraz_sent.to_dict()

        zaraz_delivered: dict[str, Any] | Unset = UNSET
        if not isinstance(self.zaraz_delivered, Unset):
            zaraz_delivered = self.zaraz_delivered.to_dict()

        zaraz_declined: dict[str, Any] | Unset = UNSET
        if not isinstance(self.zaraz_declined, Unset):
            zaraz_declined = self.zaraz_declined.to_dict()

        orders_reported: dict[str, Any] | Unset = UNSET
        if not isinstance(self.orders_reported, Unset):
            orders_reported = self.orders_reported.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if cloudflare is not UNSET:
            field_dict["cloudflare"] = cloudflare
        if mode is not UNSET:
            field_dict["mode"] = mode
        if zaraz_sent is not UNSET:
            field_dict["zaraz_sent"] = zaraz_sent
        if zaraz_delivered is not UNSET:
            field_dict["zaraz_delivered"] = zaraz_delivered
        if zaraz_declined is not UNSET:
            field_dict["zaraz_declined"] = zaraz_declined
        if orders_reported is not UNSET:
            field_dict["orders_reported"] = orders_reported

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_word_press_heartbeat_body_orders_reported import AdsWordPressHeartbeatBodyOrdersReported  # noqa: PLC0415
        from ..models.ads_word_press_heartbeat_body_zaraz_declined import AdsWordPressHeartbeatBodyZarazDeclined  # noqa: PLC0415
        from ..models.ads_word_press_heartbeat_body_zaraz_delivered import AdsWordPressHeartbeatBodyZarazDelivered  # noqa: PLC0415
        from ..models.ads_word_press_heartbeat_body_zaraz_sent import AdsWordPressHeartbeatBodyZarazSent  # noqa: PLC0415

        d = dict(src_dict)
        plugin_version = d.pop("plugin_version", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        cloudflare = d.pop("cloudflare", UNSET)

        _mode = d.pop("mode", UNSET)
        mode: AdsWordPressHeartbeatBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = AdsWordPressHeartbeatBodyMode(_mode)

        _zaraz_sent = d.pop("zaraz_sent", UNSET)
        zaraz_sent: AdsWordPressHeartbeatBodyZarazSent | Unset
        if isinstance(_zaraz_sent, Unset):
            zaraz_sent = UNSET
        else:
            zaraz_sent = AdsWordPressHeartbeatBodyZarazSent.from_dict(_zaraz_sent)

        _zaraz_delivered = d.pop("zaraz_delivered", UNSET)
        zaraz_delivered: AdsWordPressHeartbeatBodyZarazDelivered | Unset
        if isinstance(_zaraz_delivered, Unset):
            zaraz_delivered = UNSET
        else:
            zaraz_delivered = AdsWordPressHeartbeatBodyZarazDelivered.from_dict(_zaraz_delivered)

        _zaraz_declined = d.pop("zaraz_declined", UNSET)
        zaraz_declined: AdsWordPressHeartbeatBodyZarazDeclined | Unset
        if isinstance(_zaraz_declined, Unset):
            zaraz_declined = UNSET
        else:
            zaraz_declined = AdsWordPressHeartbeatBodyZarazDeclined.from_dict(_zaraz_declined)

        _orders_reported = d.pop("orders_reported", UNSET)
        orders_reported: AdsWordPressHeartbeatBodyOrdersReported | Unset
        if isinstance(_orders_reported, Unset):
            orders_reported = UNSET
        else:
            orders_reported = AdsWordPressHeartbeatBodyOrdersReported.from_dict(_orders_reported)

        ads_word_press_heartbeat_body = cls(
            plugin_version=plugin_version,
            wp_version=wp_version,
            cloudflare=cloudflare,
            mode=mode,
            zaraz_sent=zaraz_sent,
            zaraz_delivered=zaraz_delivered,
            zaraz_declined=zaraz_declined,
            orders_reported=orders_reported,
        )

        ads_word_press_heartbeat_body.additional_properties = d
        return ads_word_press_heartbeat_body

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
