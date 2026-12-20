from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_mail_sender_switch_mode import SiteMailSenderSwitchMode

T = TypeVar("T", bound="SiteMailSenderSwitch")


@_attrs_define
class SiteMailSenderSwitch:
    """The domain a site's website mail is sent as, and the customer's own-domain switch.

    Attributes:
        own_domain_sending (bool):
        sender_domain (str):  Example: sitemail.example.com.
        mode (SiteMailSenderSwitchMode):
    """

    own_domain_sending: bool
    sender_domain: str
    mode: SiteMailSenderSwitchMode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        own_domain_sending = self.own_domain_sending

        sender_domain = self.sender_domain

        mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "own_domain_sending": own_domain_sending,
                "sender_domain": sender_domain,
                "mode": mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        own_domain_sending = d.pop("own_domain_sending")

        sender_domain = d.pop("sender_domain")

        mode = SiteMailSenderSwitchMode(d.pop("mode"))

        site_mail_sender_switch = cls(
            own_domain_sending=own_domain_sending,
            sender_domain=sender_domain,
            mode=mode,
        )

        site_mail_sender_switch.additional_properties = d
        return site_mail_sender_switch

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
