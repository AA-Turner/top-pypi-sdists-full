from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_mail_domains_item_provider_type_1 import ComputeServerMailDomainsItemProviderType1
from ..models.compute_server_mail_domains_item_provider_type_2_type_1 import (
    ComputeServerMailDomainsItemProviderType2Type1,
)
from ..models.compute_server_mail_domains_item_provider_type_3_type_1 import (
    ComputeServerMailDomainsItemProviderType3Type1,
)
from ..models.compute_server_mail_domains_item_status_type_1 import ComputeServerMailDomainsItemStatusType1
from ..models.compute_server_mail_domains_item_status_type_2_type_1 import ComputeServerMailDomainsItemStatusType2Type1
from ..models.compute_server_mail_domains_item_status_type_3_type_1 import ComputeServerMailDomainsItemStatusType3Type1

T = TypeVar("T", bound="ComputeServerMailDomainsItem")


@_attrs_define
class ComputeServerMailDomainsItem:
    """
    Attributes:
        site_id (UUID):
        domain (str):
        status (ComputeServerMailDomainsItemStatusType1 | ComputeServerMailDomainsItemStatusType2Type1 |
            ComputeServerMailDomainsItemStatusType3Type1 | None): The domain's mail service state; null when it has no mail
            yet.
        mailboxes (int): Pending and active mailboxes on the domain.
        used_mb (int): Space those mailboxes use, in MB, from the last usage reading.
        on_this_server (bool): True when the domain's mail runs on this server's own mail server. Only ever true for the
            `zinn` provider; a domain on another provider is served there.
        provider (ComputeServerMailDomainsItemProviderType1 | ComputeServerMailDomainsItemProviderType2Type1 |
            ComputeServerMailDomainsItemProviderType3Type1 | None): Who serves the domain's mail; null when it has no mail
            yet or the caller may not view mail.
    """

    site_id: UUID
    domain: str
    status: (
        ComputeServerMailDomainsItemStatusType1
        | ComputeServerMailDomainsItemStatusType2Type1
        | ComputeServerMailDomainsItemStatusType3Type1
        | None
    )
    mailboxes: int
    used_mb: int
    on_this_server: bool
    provider: (
        ComputeServerMailDomainsItemProviderType1
        | ComputeServerMailDomainsItemProviderType2Type1
        | ComputeServerMailDomainsItemProviderType3Type1
        | None
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        domain = self.domain

        status: None | str
        if isinstance(self.status, ComputeServerMailDomainsItemStatusType1):
            status = self.status.value
        elif isinstance(self.status, ComputeServerMailDomainsItemStatusType2Type1):
            status = self.status.value
        elif isinstance(self.status, ComputeServerMailDomainsItemStatusType3Type1):
            status = self.status.value
        else:
            status = self.status

        mailboxes = self.mailboxes

        used_mb = self.used_mb

        on_this_server = self.on_this_server

        provider: None | str
        if isinstance(self.provider, ComputeServerMailDomainsItemProviderType1):
            provider = self.provider.value
        elif isinstance(self.provider, ComputeServerMailDomainsItemProviderType2Type1):
            provider = self.provider.value
        elif isinstance(self.provider, ComputeServerMailDomainsItemProviderType3Type1):
            provider = self.provider.value
        else:
            provider = self.provider

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "domain": domain,
                "status": status,
                "mailboxes": mailboxes,
                "used_mb": used_mb,
                "on_this_server": on_this_server,
                "provider": provider,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        def _parse_status(
            data: object,
        ) -> (
            ComputeServerMailDomainsItemStatusType1
            | ComputeServerMailDomainsItemStatusType2Type1
            | ComputeServerMailDomainsItemStatusType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_type_1 = ComputeServerMailDomainsItemStatusType1(data)

                return status_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_type_2_type_1 = ComputeServerMailDomainsItemStatusType2Type1(data)

                return status_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_type_3_type_1 = ComputeServerMailDomainsItemStatusType3Type1(data)

                return status_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerMailDomainsItemStatusType1
                | ComputeServerMailDomainsItemStatusType2Type1
                | ComputeServerMailDomainsItemStatusType3Type1
                | None,
                data,
            )

        status = _parse_status(d.pop("status"))

        mailboxes = d.pop("mailboxes")

        used_mb = d.pop("used_mb")

        on_this_server = d.pop("on_this_server")

        def _parse_provider(
            data: object,
        ) -> (
            ComputeServerMailDomainsItemProviderType1
            | ComputeServerMailDomainsItemProviderType2Type1
            | ComputeServerMailDomainsItemProviderType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                provider_type_1 = ComputeServerMailDomainsItemProviderType1(data)

                return provider_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                provider_type_2_type_1 = ComputeServerMailDomainsItemProviderType2Type1(data)

                return provider_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                provider_type_3_type_1 = ComputeServerMailDomainsItemProviderType3Type1(data)

                return provider_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerMailDomainsItemProviderType1
                | ComputeServerMailDomainsItemProviderType2Type1
                | ComputeServerMailDomainsItemProviderType3Type1
                | None,
                data,
            )

        provider = _parse_provider(d.pop("provider"))

        compute_server_mail_domains_item = cls(
            site_id=site_id,
            domain=domain,
            status=status,
            mailboxes=mailboxes,
            used_mb=used_mb,
            on_this_server=on_this_server,
            provider=provider,
        )

        compute_server_mail_domains_item.additional_properties = d
        return compute_server_mail_domains_item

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
