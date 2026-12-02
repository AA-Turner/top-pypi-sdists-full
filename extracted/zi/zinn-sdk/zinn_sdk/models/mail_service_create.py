from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_provider import MailProvider
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mail_provider_config import MailProviderConfig


T = TypeVar("T", bound="MailServiceCreate")


@_attrs_define
class MailServiceCreate:
    """
    Attributes:
        fqdn (str): The domain to set email up on.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain_id (None | Unset | UUID):
        provider (MailProvider | Unset): Which provider serves a domain's mail. `custom` is **the reseller's own
            provider** (W40-MAIL, owner ruling 2026-09-06): a white-label reseller sells mail they buy elsewhere, declares
            its MX / SPF / DKIM / autodiscover / client hostnames in `MailProviderConfig`, and we publish exactly that.
            Nothing is defaulted for it.
        provider_config (MailProviderConfig | None | Unset): The `custom` provider's values. Required in effect for
            `custom`; ignored otherwise.
    """

    fqdn: str
    org_id: UUID | Unset = UNSET
    domain_id: None | Unset | UUID = UNSET
    provider: MailProvider | Unset = UNSET
    provider_config: MailProviderConfig | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.mail_provider_config import MailProviderConfig  # noqa: PLC0415

        fqdn = self.fqdn

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        domain_id: None | str | Unset
        if isinstance(self.domain_id, Unset):
            domain_id = UNSET
        elif isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        provider: str | Unset = UNSET
        if not isinstance(self.provider, Unset):
            provider = self.provider.value

        provider_config: dict[str, Any] | None | Unset
        if isinstance(self.provider_config, Unset):
            provider_config = UNSET
        elif isinstance(self.provider_config, MailProviderConfig):
            provider_config = self.provider_config.to_dict()
        else:
            provider_config = self.provider_config

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if provider is not UNSET:
            field_dict["provider"] = provider
        if provider_config is not UNSET:
            field_dict["provider_config"] = provider_config

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_provider_config import MailProviderConfig  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        def _parse_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_id_type_0 = UUID(data)

                return domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        domain_id = _parse_domain_id(d.pop("domain_id", UNSET))

        _provider = d.pop("provider", UNSET)
        provider: MailProvider | Unset
        if isinstance(_provider, Unset):
            provider = UNSET
        else:
            provider = MailProvider(_provider)

        def _parse_provider_config(data: object) -> MailProviderConfig | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                provider_config_type_0 = MailProviderConfig.from_dict(data)

                return provider_config_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MailProviderConfig | None | Unset, data)

        provider_config = _parse_provider_config(d.pop("provider_config", UNSET))

        mail_service_create = cls(
            fqdn=fqdn,
            org_id=org_id,
            domain_id=domain_id,
            provider=provider,
            provider_config=provider_config,
        )

        mail_service_create.additional_properties = d
        return mail_service_create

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
