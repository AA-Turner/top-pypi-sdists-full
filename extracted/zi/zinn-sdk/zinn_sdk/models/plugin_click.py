from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plugin_click_touch import PluginClickTouch


T = TypeVar("T", bound="PluginClick")


@_attrs_define
class PluginClick:
    """docs/1002 §4 — what the plugin sites' click beacon sends.

    Attributes:
        href (str): The link clicked — a `checkout.freemius.com` checkout, a wordpress.org plugin page or a GitHub zip.
        site (str | Unset): Fallback when the request has no `Origin`.
        touch (PluginClickTouch | Unset): What the site kept from the visitor's landing: `utm_source`, `utm_medium`,
            `utm_campaign`, `utm_term`, `utm_content`, `gclid`, `gbraid`, `wbraid`, `referrer_host`, `landing_page` (host +
            path). Unknown keys are dropped.
        ga_client_id (str | Unset):
        ga_session_id (str | Unset):
        handoff (bool | Unset): VOAIHOUSEWP2 — `true` when the link opens one of our plugins' own download pages
            (`tranzly.io/download/`, `pagebuildersandwich.com/download/`) from another of our sites: the click is stored as
            a hand-off (kind `handoff`), not a download, because that page's own button is the download. Ignored on any
            other link.
    """

    href: str
    site: str | Unset = UNSET
    touch: PluginClickTouch | Unset = UNSET
    ga_client_id: str | Unset = UNSET
    ga_session_id: str | Unset = UNSET
    handoff: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        href = self.href

        site = self.site

        touch: dict[str, Any] | Unset = UNSET
        if not isinstance(self.touch, Unset):
            touch = self.touch.to_dict()

        ga_client_id = self.ga_client_id

        ga_session_id = self.ga_session_id

        handoff = self.handoff

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "href": href,
            }
        )
        if site is not UNSET:
            field_dict["site"] = site
        if touch is not UNSET:
            field_dict["touch"] = touch
        if ga_client_id is not UNSET:
            field_dict["ga_client_id"] = ga_client_id
        if ga_session_id is not UNSET:
            field_dict["ga_session_id"] = ga_session_id
        if handoff is not UNSET:
            field_dict["handoff"] = handoff

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_click_touch import PluginClickTouch  # noqa: PLC0415

        d = dict(src_dict)
        href = d.pop("href")

        site = d.pop("site", UNSET)

        _touch = d.pop("touch", UNSET)
        touch: PluginClickTouch | Unset
        if isinstance(_touch, Unset):
            touch = UNSET
        else:
            touch = PluginClickTouch.from_dict(_touch)

        ga_client_id = d.pop("ga_client_id", UNSET)

        ga_session_id = d.pop("ga_session_id", UNSET)

        handoff = d.pop("handoff", UNSET)

        plugin_click = cls(
            href=href,
            site=site,
            touch=touch,
            ga_client_id=ga_client_id,
            ga_session_id=ga_session_id,
            handoff=handoff,
        )

        plugin_click.additional_properties = d
        return plugin_click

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
