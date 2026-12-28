from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Nameservers")


@_attrs_define
class Nameservers:
    """
    Attributes:
        nameservers (list[str]):  Example: ['ns1.zinndigital.com', 'ns2.zinndigital.com'].
        force (bool | Unset): Set the nameservers even when they publish no address for the domain's apex (otherwise
            refused with a 409 `refusal.dns.nameserversPublishNoApex`). Optional; false when omitted. Never returned.
        confirm_mail_loss (bool | Unset): Change the nameservers although mail records (MX, SPF, DMARC) of the domain
            are missing or could not be read there (otherwise refused with a 409 `refusal.dns.nameserversLoseMail` or
            `refusal.dns.nameserversMailUnchecked`). Send it only after the owner of the domain agreed. `force` never
            implies it. Optional; false when omitted. Never returned.
    """

    nameservers: list[str]
    force: bool | Unset = UNSET
    confirm_mail_loss: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        nameservers = self.nameservers

        force = self.force

        confirm_mail_loss = self.confirm_mail_loss

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "nameservers": nameservers,
            }
        )
        if force is not UNSET:
            field_dict["force"] = force
        if confirm_mail_loss is not UNSET:
            field_dict["confirm_mail_loss"] = confirm_mail_loss

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        nameservers = cast(list[str], d.pop("nameservers"))

        force = d.pop("force", UNSET)

        confirm_mail_loss = d.pop("confirm_mail_loss", UNSET)

        nameservers = cls(
            nameservers=nameservers,
            force=force,
            confirm_mail_loss=confirm_mail_loss,
        )

        nameservers.additional_properties = d
        return nameservers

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
