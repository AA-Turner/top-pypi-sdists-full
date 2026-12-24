from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_mail_domain_create_source import EmailMarketingColdMailDomainCreateSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdMailDomainCreate")


@_attrs_define
class EmailMarketingColdMailDomainCreate:
    """
    Attributes:
        fqdn (str):
        source (EmailMarketingColdMailDomainCreateSource | Unset):  Default:
            EmailMarketingColdMailDomainCreateSource.EXTERNAL.
        forward_to (str | Unset): Where web visits go.
    """

    fqdn: str
    source: EmailMarketingColdMailDomainCreateSource | Unset = EmailMarketingColdMailDomainCreateSource.EXTERNAL
    forward_to: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        forward_to = self.forward_to

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
            }
        )
        if source is not UNSET:
            field_dict["source"] = source
        if forward_to is not UNSET:
            field_dict["forward_to"] = forward_to

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        _source = d.pop("source", UNSET)
        source: EmailMarketingColdMailDomainCreateSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = EmailMarketingColdMailDomainCreateSource(_source)

        forward_to = d.pop("forward_to", UNSET)

        email_marketing_cold_mail_domain_create = cls(
            fqdn=fqdn,
            source=source,
            forward_to=forward_to,
        )

        email_marketing_cold_mail_domain_create.additional_properties = d
        return email_marketing_cold_mail_domain_create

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
