from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.own_dns_preflight_code import OwnDnsPreflightCode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.own_dns_preflight_params import OwnDnsPreflightParams


T = TypeVar("T", bound="OwnDnsPreflight")


@_attrs_define
class OwnDnsPreflight:
    """
    Attributes:
        ok (bool): True only when `code` is `ok`.
        code (OwnDnsPreflightCode):
        domain (str):
        key (None | str | Unset): The refusal catalogue key, null when ok.
        params (OwnDnsPreflightParams | Unset):
        message (str | Unset): The fix, in the caller's language. Empty when ok.
        zone (str | Unset):
        provider (str | Unset):
        permission (str | Unset):
        expected_nameservers (list[str] | Unset):
        live_nameservers (list[str] | Unset):
    """

    ok: bool
    code: OwnDnsPreflightCode
    domain: str
    key: None | str | Unset = UNSET
    params: OwnDnsPreflightParams | Unset = UNSET
    message: str | Unset = UNSET
    zone: str | Unset = UNSET
    provider: str | Unset = UNSET
    permission: str | Unset = UNSET
    expected_nameservers: list[str] | Unset = UNSET
    live_nameservers: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        code = self.code.value

        domain = self.domain

        key: None | str | Unset
        if isinstance(self.key, Unset):
            key = UNSET
        else:
            key = self.key

        params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.params, Unset):
            params = self.params.to_dict()

        message = self.message

        zone = self.zone

        provider = self.provider

        permission = self.permission

        expected_nameservers: list[str] | Unset = UNSET
        if not isinstance(self.expected_nameservers, Unset):
            expected_nameservers = self.expected_nameservers

        live_nameservers: list[str] | Unset = UNSET
        if not isinstance(self.live_nameservers, Unset):
            live_nameservers = self.live_nameservers

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "code": code,
                "domain": domain,
            }
        )
        if key is not UNSET:
            field_dict["key"] = key
        if params is not UNSET:
            field_dict["params"] = params
        if message is not UNSET:
            field_dict["message"] = message
        if zone is not UNSET:
            field_dict["zone"] = zone
        if provider is not UNSET:
            field_dict["provider"] = provider
        if permission is not UNSET:
            field_dict["permission"] = permission
        if expected_nameservers is not UNSET:
            field_dict["expected_nameservers"] = expected_nameservers
        if live_nameservers is not UNSET:
            field_dict["live_nameservers"] = live_nameservers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.own_dns_preflight_params import OwnDnsPreflightParams  # noqa: PLC0415

        d = dict(src_dict)
        ok = d.pop("ok")

        code = OwnDnsPreflightCode(d.pop("code"))

        domain = d.pop("domain")

        def _parse_key(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        key = _parse_key(d.pop("key", UNSET))

        _params = d.pop("params", UNSET)
        params: OwnDnsPreflightParams | Unset
        if isinstance(_params, Unset):
            params = UNSET
        else:
            params = OwnDnsPreflightParams.from_dict(_params)

        message = d.pop("message", UNSET)

        zone = d.pop("zone", UNSET)

        provider = d.pop("provider", UNSET)

        permission = d.pop("permission", UNSET)

        expected_nameservers = cast(list[str], d.pop("expected_nameservers", UNSET))

        live_nameservers = cast(list[str], d.pop("live_nameservers", UNSET))

        own_dns_preflight = cls(
            ok=ok,
            code=code,
            domain=domain,
            key=key,
            params=params,
            message=message,
            zone=zone,
            provider=provider,
            permission=permission,
            expected_nameservers=expected_nameservers,
            live_nameservers=live_nameservers,
        )

        own_dns_preflight.additional_properties = d
        return own_dns_preflight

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
