from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.check_outbound_mail_body_provider import CheckOutboundMailBodyProvider
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.check_outbound_mail_body_config import CheckOutboundMailBodyConfig


T = TypeVar("T", bound="CheckOutboundMailBody")


@_attrs_define
class CheckOutboundMailBody:
    """
    Attributes:
        provider (CheckOutboundMailBodyProvider):
        from_domain (str):
        credential (str):
        to (str):
        config (CheckOutboundMailBodyConfig | Unset):
    """

    provider: CheckOutboundMailBodyProvider
    from_domain: str
    credential: str
    to: str
    config: CheckOutboundMailBodyConfig | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        from_domain = self.from_domain

        credential = self.credential

        to = self.to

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
                "to": to,
            }
        )
        if config is not UNSET:
            field_dict["config"] = config

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.check_outbound_mail_body_config import CheckOutboundMailBodyConfig  # noqa: PLC0415

        d = dict(src_dict)
        provider = CheckOutboundMailBodyProvider(d.pop("provider"))

        from_domain = d.pop("from_domain")

        credential = d.pop("credential")

        to = d.pop("to")

        _config = d.pop("config", UNSET)
        config: CheckOutboundMailBodyConfig | Unset
        if isinstance(_config, Unset):
            config = UNSET
        else:
            config = CheckOutboundMailBodyConfig.from_dict(_config)

        check_outbound_mail_body = cls(
            provider=provider,
            from_domain=from_domain,
            credential=credential,
            to=to,
            config=config,
        )

        check_outbound_mail_body.additional_properties = d
        return check_outbound_mail_body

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
