from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_quote_vat_check_status import TaxQuoteVatCheckStatus

T = TypeVar("T", bound="TaxQuoteVatCheck")


@_attrs_define
class TaxQuoteVatCheck:
    """Present only when the public request carried a `vat_number`. What the server's own registry check said, and the
    figures above are priced on it.

        Attributes:
            status (TaxQuoteVatCheckStatus): `confirmed`: the registry confirmed the number and the quote is priced as a
                business sale (reverse charge where the rules give one). `not_confirmed`: the registry says the number is not
                valid; VAT is shown. `unavailable`: the registry did not answer in time, or the lookup allowance is used up; VAT
                is shown and charged on this order, and the number is checked again within minutes so later invoices follow the
                confirmed answer. `not_checkable`: no registry can be asked about this country yet (a UK number); VAT is shown.
            pin (str): An opaque, signed, short-lived record of this answer. Send it back as `billing.vat_pin` on `POST
                /v1/public/checkout` with the same country and number, and the order is priced on exactly this answer, so the
                total shown and the total placed cannot differ. Without it the order is priced with VAT.
    """

    status: TaxQuoteVatCheckStatus
    pin: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        pin = self.pin

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "pin": pin,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = TaxQuoteVatCheckStatus(d.pop("status"))

        pin = d.pop("pin")

        tax_quote_vat_check = cls(
            status=status,
            pin=pin,
        )

        tax_quote_vat_check.additional_properties = d
        return tax_quote_vat_check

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
