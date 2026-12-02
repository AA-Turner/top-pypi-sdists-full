from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.xero_sync_line import XeroSyncLine


T = TypeVar("T", bound="XeroSyncDocument")


@_attrs_define
class XeroSyncDocument:
    """
    Attributes:
        reference (str): `ZD-<YYYY-MM>-<RAIL>-<CCY>`. Deterministic, so a re-run finds it instead of creating a second
            one.
        rail (str): The settlement rail — `stripe`, `paypal`, `nowpayments`, or `UNSETTLED` for sales with no settled
            payment. One invoice per rail is what makes the clearing-account reconciliation possible at all.
        currency (str): ⛔ Part of the key, not a detail: a Xero invoice carries exactly ONE currency, so merging
            currencies would post EUR amounts onto a GBP invoice at face value.
        is_credit_note (bool):
        net_minor (int):
        lines (list[XeroSyncLine]):
    """

    reference: str
    rail: str
    currency: str
    is_credit_note: bool
    net_minor: int
    lines: list[XeroSyncLine]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reference = self.reference

        rail = self.rail

        currency = self.currency

        is_credit_note = self.is_credit_note

        net_minor = self.net_minor

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reference": reference,
                "rail": rail,
                "currency": currency,
                "is_credit_note": is_credit_note,
                "net_minor": net_minor,
                "lines": lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.xero_sync_line import XeroSyncLine  # noqa: PLC0415

        d = dict(src_dict)
        reference = d.pop("reference")

        rail = d.pop("rail")

        currency = d.pop("currency")

        is_credit_note = d.pop("is_credit_note")

        net_minor = d.pop("net_minor")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = XeroSyncLine.from_dict(lines_item_data)

            lines.append(lines_item)

        xero_sync_document = cls(
            reference=reference,
            rail=rail,
            currency=currency,
            is_credit_note=is_credit_note,
            net_minor=net_minor,
            lines=lines,
        )

        xero_sync_document.additional_properties = d
        return xero_sync_document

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
