from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.exchange_store_connect_code_body_client import ExchangeStoreConnectCodeBodyClient
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.exchange_store_connect_code_body_platform import ExchangeStoreConnectCodeBodyPlatform


T = TypeVar("T", bound="ExchangeStoreConnectCodeBody")


@_attrs_define
class ExchangeStoreConnectCodeBody:
    """
    Attributes:
        code (str):
        code_verifier (str):
        site_url (str):
        site_uuid (str | Unset):
        plugin_version (str | Unset):
        wp_version (str | Unset):
        integrations (list[str] | Unset):
        platform (ExchangeStoreConnectCodeBodyPlatform | Unset): Reported facts such as the WooCommerce version; scalars
            only.
        client (ExchangeStoreConnectCodeBodyClient | Unset): Must match the client the code was approved for. A store
            holds one active token per plugin; re-connecting one plugin revokes only its own earlier token. Default:
            ExchangeStoreConnectCodeBodyClient.ZINN_ORDER_UPDATES.
    """

    code: str
    code_verifier: str
    site_url: str
    site_uuid: str | Unset = UNSET
    plugin_version: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    integrations: list[str] | Unset = UNSET
    platform: ExchangeStoreConnectCodeBodyPlatform | Unset = UNSET
    client: ExchangeStoreConnectCodeBodyClient | Unset = ExchangeStoreConnectCodeBodyClient.ZINN_ORDER_UPDATES
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        code_verifier = self.code_verifier

        site_url = self.site_url

        site_uuid = self.site_uuid

        plugin_version = self.plugin_version

        wp_version = self.wp_version

        integrations: list[str] | Unset = UNSET
        if not isinstance(self.integrations, Unset):
            integrations = self.integrations

        platform: dict[str, Any] | Unset = UNSET
        if not isinstance(self.platform, Unset):
            platform = self.platform.to_dict()

        client: str | Unset = UNSET
        if not isinstance(self.client, Unset):
            client = self.client.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "code_verifier": code_verifier,
                "site_url": site_url,
            }
        )
        if site_uuid is not UNSET:
            field_dict["site_uuid"] = site_uuid
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if integrations is not UNSET:
            field_dict["integrations"] = integrations
        if platform is not UNSET:
            field_dict["platform"] = platform
        if client is not UNSET:
            field_dict["client"] = client

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.exchange_store_connect_code_body_platform import ExchangeStoreConnectCodeBodyPlatform  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        code_verifier = d.pop("code_verifier")

        site_url = d.pop("site_url")

        site_uuid = d.pop("site_uuid", UNSET)

        plugin_version = d.pop("plugin_version", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        integrations = cast(list[str], d.pop("integrations", UNSET))

        _platform = d.pop("platform", UNSET)
        platform: ExchangeStoreConnectCodeBodyPlatform | Unset
        if isinstance(_platform, Unset):
            platform = UNSET
        else:
            platform = ExchangeStoreConnectCodeBodyPlatform.from_dict(_platform)

        _client = d.pop("client", UNSET)
        client: ExchangeStoreConnectCodeBodyClient | Unset
        if isinstance(_client, Unset):
            client = UNSET
        else:
            client = ExchangeStoreConnectCodeBodyClient(_client)

        exchange_store_connect_code_body = cls(
            code=code,
            code_verifier=code_verifier,
            site_url=site_url,
            site_uuid=site_uuid,
            plugin_version=plugin_version,
            wp_version=wp_version,
            integrations=integrations,
            platform=platform,
            client=client,
        )

        exchange_store_connect_code_body.additional_properties = d
        return exchange_store_connect_code_body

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
