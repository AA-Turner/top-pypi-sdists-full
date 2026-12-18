from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_domain_order_kind import ResellerDomainOrderKind

T = TypeVar("T", bound="ResellerDomainOrder")


@_attrs_define
class ResellerDomainOrder:
    """
    Attributes:
        order_id (str):
        status (str):
        kind (ResellerDomainOrderKind):
        fqdn (str):
        amount_minor (int): Wholesale amount taken from credit, integer minor units.
        currency (str):
        replayed (bool):
    """

    order_id: str
    status: str
    kind: ResellerDomainOrderKind
    fqdn: str
    amount_minor: int
    currency: str
    replayed: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = self.order_id

        status = self.status

        kind = self.kind.value

        fqdn = self.fqdn

        amount_minor = self.amount_minor

        currency = self.currency

        replayed = self.replayed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "status": status,
                "kind": kind,
                "fqdn": fqdn,
                "amount_minor": amount_minor,
                "currency": currency,
                "replayed": replayed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order_id = d.pop("order_id")

        status = d.pop("status")

        kind = ResellerDomainOrderKind(d.pop("kind"))

        fqdn = d.pop("fqdn")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        replayed = d.pop("replayed")

        reseller_domain_order = cls(
            order_id=order_id,
            status=status,
            kind=kind,
            fqdn=fqdn,
            amount_minor=amount_minor,
            currency=currency,
            replayed=replayed,
        )

        reseller_domain_order.additional_properties = d
        return reseller_domain_order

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
