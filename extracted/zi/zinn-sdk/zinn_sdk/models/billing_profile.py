from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.billing_profile_vat_status import BillingProfileVatStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.billing_address import BillingAddress
    from ..models.label_value import LabelValue


T = TypeVar("T", bound="BillingProfile")


@_attrs_define
class BillingProfile:
    """The organization's one "Bill to" block — what renders on its next invoice (docs/34 §2.5). Org-scoped. `vat_status`
    is read-only (the validate-not-trust flow, §2.3, owns it).

        Attributes:
            org_id (UUID):
            legal_name (str):  Example: Acme Ltd.
            company_name (str):  Example: Acme.
            billing_address (BillingAddress): A billing address. Everything is optional **except** `country`, which tax
                determination needs (docs/34 §2.2). `country` is an ISO 3166-1 alpha-2 code, uppercased by the server.
            vat_number (str):  Example: GB123456789.
            vat_status (BillingProfileVatStatus): State of the validate-not-trust check on `vat_number` (docs/34 §2.3).
                Read-only. A change to `vat_number` is checked at once: `valid` or `invalid` when the registry answered,
                `pending` when it did not (re-checked daily), `unvalidated` when the number cannot be checked. Only `valid`
                removes VAT. Example: unvalidated.
            custom_invoice_fields (list[LabelValue]): Up to five customer-defined `{label, value}` lines, rendered verbatim.
            billing_email (str): Where invoices are delivered; blank means the account email.
            invoice_locale (str): Preferred invoice language; blank means the account language.
            tax_id (LabelValue | None | Unset): A free-label secondary tax id (US EIN, AU ABN, …). Null when unset.
            updated_at (datetime.datetime | None | Unset): When the profile was last saved. Null if it has never been saved.
    """

    org_id: UUID
    legal_name: str
    company_name: str
    billing_address: BillingAddress
    vat_number: str
    vat_status: BillingProfileVatStatus
    custom_invoice_fields: list[LabelValue]
    billing_email: str
    invoice_locale: str
    tax_id: LabelValue | None | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.label_value import LabelValue  # noqa: PLC0415

        org_id = str(self.org_id)

        legal_name = self.legal_name

        company_name = self.company_name

        billing_address = self.billing_address.to_dict()

        vat_number = self.vat_number

        vat_status = self.vat_status.value

        custom_invoice_fields = []
        for custom_invoice_fields_item_data in self.custom_invoice_fields:
            custom_invoice_fields_item = custom_invoice_fields_item_data.to_dict()
            custom_invoice_fields.append(custom_invoice_fields_item)

        billing_email = self.billing_email

        invoice_locale = self.invoice_locale

        tax_id: dict[str, Any] | None | Unset
        if isinstance(self.tax_id, Unset):
            tax_id = UNSET
        elif isinstance(self.tax_id, LabelValue):
            tax_id = self.tax_id.to_dict()
        else:
            tax_id = self.tax_id

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "legal_name": legal_name,
                "company_name": company_name,
                "billing_address": billing_address,
                "vat_number": vat_number,
                "vat_status": vat_status,
                "custom_invoice_fields": custom_invoice_fields,
                "billing_email": billing_email,
                "invoice_locale": invoice_locale,
            }
        )
        if tax_id is not UNSET:
            field_dict["tax_id"] = tax_id
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.billing_address import BillingAddress  # noqa: PLC0415
        from ..models.label_value import LabelValue  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        legal_name = d.pop("legal_name")

        company_name = d.pop("company_name")

        billing_address = BillingAddress.from_dict(d.pop("billing_address"))

        vat_number = d.pop("vat_number")

        vat_status = BillingProfileVatStatus(d.pop("vat_status"))

        custom_invoice_fields = []
        _custom_invoice_fields = d.pop("custom_invoice_fields")
        for custom_invoice_fields_item_data in _custom_invoice_fields:
            custom_invoice_fields_item = LabelValue.from_dict(custom_invoice_fields_item_data)

            custom_invoice_fields.append(custom_invoice_fields_item)

        billing_email = d.pop("billing_email")

        invoice_locale = d.pop("invoice_locale")

        def _parse_tax_id(data: object) -> LabelValue | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                tax_id_type_1 = LabelValue.from_dict(data)

                return tax_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LabelValue | None | Unset, data)

        tax_id = _parse_tax_id(d.pop("tax_id", UNSET))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        billing_profile = cls(
            org_id=org_id,
            legal_name=legal_name,
            company_name=company_name,
            billing_address=billing_address,
            vat_number=vat_number,
            vat_status=vat_status,
            custom_invoice_fields=custom_invoice_fields,
            billing_email=billing_email,
            invoice_locale=invoice_locale,
            tax_id=tax_id,
            updated_at=updated_at,
        )

        billing_profile.additional_properties = d
        return billing_profile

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
