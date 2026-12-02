from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_outbound_mail_body_provider import SetOutboundMailBodyProvider
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.set_outbound_mail_body_config import SetOutboundMailBodyConfig


T = TypeVar("T", bound="SetOutboundMailBody")


@_attrs_define
class SetOutboundMailBody:
    """
    Attributes:
        provider (SetOutboundMailBodyProvider): `ses` is Amazon SES over its documented SMTP interface, so the
            credential is an SES SMTP username and password rather than an AWS access key.
        from_domain (str): The domain your From address will use - a domain, not an address. The local part still comes
            from the message type, so a receipt leaves as `billing@` and a password reset as `no-reply@`, both on your
            domain.
        credential (str): The API key, server token or SMTP password. Never returned.
        config (SetOutboundMailBodyConfig | Unset): The non-secret settings this provider needs - SMTP
            host/port/username, Mailgun domain and region, the SES region, the Postmark message stream. The exact fields are
            returned per provider by GET, so the form and its validation cannot drift apart. Unknown keys are dropped.
    """

    provider: SetOutboundMailBodyProvider
    from_domain: str
    credential: str
    config: SetOutboundMailBodyConfig | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        from_domain = self.from_domain

        credential = self.credential

        config: dict[str, Any] | Unset = UNSET
        if not isinstance(self.config, Unset):
            config = self.config.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "from_domain": from_domain,
                "credential": credential,
            }
        )
        if config is not UNSET:
            field_dict["config"] = config

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.set_outbound_mail_body_config import SetOutboundMailBodyConfig  # noqa: PLC0415

        d = dict(src_dict)
        provider = SetOutboundMailBodyProvider(d.pop("provider"))

        from_domain = d.pop("from_domain")

        credential = d.pop("credential")

        _config = d.pop("config", UNSET)
        config: SetOutboundMailBodyConfig | Unset
        if isinstance(_config, Unset):
            config = UNSET
        else:
            config = SetOutboundMailBodyConfig.from_dict(_config)

        set_outbound_mail_body = cls(
            provider=provider,
            from_domain=from_domain,
            credential=credential,
            config=config,
        )

        set_outbound_mail_body.additional_properties = d
        return set_outbound_mail_body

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
