from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainCheckRequest")


@_attrs_define
class DomainCheckRequest:
    """
    Attributes:
        fqdn (str): The domain to check. A pasted URL is accepted and normalised down to the hostname; `www.` is
            stripped, because it and the apex are one domain to every metrics provider and showing two figures for one asset
            would mislead a purchase.
        force (bool | Unset): Fetch even if a fresh cached reading exists. ⛔ Spends a billed unit — leave it false
            unless the customer explicitly asked for a new number. Default: False.
    """

    fqdn: str
    force: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        force = self.force

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
            }
        )
        if force is not UNSET:
            field_dict["force"] = force

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        force = d.pop("force", UNSET)

        domain_check_request = cls(
            fqdn=fqdn,
            force=force,
        )

        domain_check_request.additional_properties = d
        return domain_check_request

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
