from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteMailSenderSwitchUpdate")


@_attrs_define
class SiteMailSenderSwitchUpdate:
    """
    Attributes:
        own_domain_sending (bool):
    """

    own_domain_sending: bool

    def to_dict(self) -> dict[str, Any]:
        own_domain_sending = self.own_domain_sending

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "own_domain_sending": own_domain_sending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        own_domain_sending = d.pop("own_domain_sending")

        site_mail_sender_switch_update = cls(
            own_domain_sending=own_domain_sending,
        )

        return site_mail_sender_switch_update
