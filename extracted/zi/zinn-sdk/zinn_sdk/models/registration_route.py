from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.registration_route_key import RegistrationRouteKey

T = TypeVar("T", bound="RegistrationRoute")


@_attrs_define
class RegistrationRoute:
    """One way to buy a domain, and what that way costs the customer in freedom. The flags are derived from the registrar
    driver's advertised capabilities, never typed beside them, so a driver that gains or loses an endpoint moves this
    copy with it.

        Attributes:
            key (RegistrationRouteKey): Which registrar buys the name. `default` is the organisation's own registrar
                connection and behaves exactly as it always has. `cloudflare` is an additional, deliberately-chosen route: it is
                cheaper at wholesale, and it **locks the domain to Cloudflare nameservers** for as long as we hold it, which is
                why the customer picks it rather than a balancer picking for them.
            label_key (str): An i18n message key. Never English — the console resolves it.
            detail_key (str):
            locks_nameservers (bool): The domain's DNS must stay with this registrar. True for Cloudflare, and it is the
                single most important thing to tell the buyer before they choose.
            supports_premium (bool):
            supports_renew (bool): Whether a term can be bought on demand. `false` for Cloudflare, which has no renew
                endpoint at all — it renews on its own schedule against our card, and the platform bills the customer ahead of
                that.
            supports_auth_code (bool):
            available (bool): Whether this organisation can use the route right now.
            unavailable_reason (str): An i18n key explaining why not; empty when available. Unusable routes are returned
                greyed rather than filtered out — a one-option list is indistinguishable from a list whose second option failed
                to load.
    """

    key: RegistrationRouteKey
    label_key: str
    detail_key: str
    locks_nameservers: bool
    supports_premium: bool
    supports_renew: bool
    supports_auth_code: bool
    available: bool
    unavailable_reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        label_key = self.label_key

        detail_key = self.detail_key

        locks_nameservers = self.locks_nameservers

        supports_premium = self.supports_premium

        supports_renew = self.supports_renew

        supports_auth_code = self.supports_auth_code

        available = self.available

        unavailable_reason = self.unavailable_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label_key": label_key,
                "detail_key": detail_key,
                "locks_nameservers": locks_nameservers,
                "supports_premium": supports_premium,
                "supports_renew": supports_renew,
                "supports_auth_code": supports_auth_code,
                "available": available,
                "unavailable_reason": unavailable_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = RegistrationRouteKey(d.pop("key"))

        label_key = d.pop("label_key")

        detail_key = d.pop("detail_key")

        locks_nameservers = d.pop("locks_nameservers")

        supports_premium = d.pop("supports_premium")

        supports_renew = d.pop("supports_renew")

        supports_auth_code = d.pop("supports_auth_code")

        available = d.pop("available")

        unavailable_reason = d.pop("unavailable_reason")

        registration_route = cls(
            key=key,
            label_key=label_key,
            detail_key=detail_key,
            locks_nameservers=locks_nameservers,
            supports_premium=supports_premium,
            supports_renew=supports_renew,
            supports_auth_code=supports_auth_code,
            available=available,
            unavailable_reason=unavailable_reason,
        )

        registration_route.additional_properties = d
        return registration_route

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
