from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.aged_domain_order_destination_kind import AgedDomainOrderDestinationKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgedDomainOrderDestination")


@_attrs_define
class AgedDomainOrderDestination:
    """
    Attributes:
        kind (AgedDomainOrderDestinationKind | Unset):
        registrar (str | Unset):
        account (str | Unset):
    """

    kind: AgedDomainOrderDestinationKind | Unset = UNSET
    registrar: str | Unset = UNSET
    account: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        registrar = self.registrar

        account = self.account

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if kind is not UNSET:
            field_dict["kind"] = kind
        if registrar is not UNSET:
            field_dict["registrar"] = registrar
        if account is not UNSET:
            field_dict["account"] = account

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _kind = d.pop("kind", UNSET)
        kind: AgedDomainOrderDestinationKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AgedDomainOrderDestinationKind(_kind)

        registrar = d.pop("registrar", UNSET)

        account = d.pop("account", UNSET)

        aged_domain_order_destination = cls(
            kind=kind,
            registrar=registrar,
            account=account,
        )

        aged_domain_order_destination.additional_properties = d
        return aged_domain_order_destination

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
