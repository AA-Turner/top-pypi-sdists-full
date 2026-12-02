from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_free_credit_report_granted_item_kind import AdminFreeCreditReportGrantedItemKind

if TYPE_CHECKING:
    from ..models.admin_free_credit_periods import AdminFreeCreditPeriods


T = TypeVar("T", bound="AdminFreeCreditReportGrantedItem")


@_attrs_define
class AdminFreeCreditReportGrantedItem:
    """
    Attributes:
        currency (str):
        kind (AdminFreeCreditReportGrantedItemKind):
        card_on_file (AdminFreeCreditPeriods):
        card_less (AdminFreeCreditPeriods):
        total (AdminFreeCreditPeriods):
    """

    currency: str
    kind: AdminFreeCreditReportGrantedItemKind
    card_on_file: AdminFreeCreditPeriods
    card_less: AdminFreeCreditPeriods
    total: AdminFreeCreditPeriods
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        kind = self.kind.value

        card_on_file = self.card_on_file.to_dict()

        card_less = self.card_less.to_dict()

        total = self.total.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "kind": kind,
                "card_on_file": card_on_file,
                "card_less": card_less,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_free_credit_periods import AdminFreeCreditPeriods  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        kind = AdminFreeCreditReportGrantedItemKind(d.pop("kind"))

        card_on_file = AdminFreeCreditPeriods.from_dict(d.pop("card_on_file"))

        card_less = AdminFreeCreditPeriods.from_dict(d.pop("card_less"))

        total = AdminFreeCreditPeriods.from_dict(d.pop("total"))

        admin_free_credit_report_granted_item = cls(
            currency=currency,
            kind=kind,
            card_on_file=card_on_file,
            card_less=card_less,
            total=total,
        )

        admin_free_credit_report_granted_item.additional_properties = d
        return admin_free_credit_report_granted_item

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
