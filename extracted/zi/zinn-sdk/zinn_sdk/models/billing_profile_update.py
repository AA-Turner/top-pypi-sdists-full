from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.billing_address import BillingAddress
    from ..models.label_value import LabelValue


T = TypeVar("T", bound="BillingProfileUpdate")


@_attrs_define
class BillingProfileUpdate:
    """Full replace of the editable billing-profile fields (PUT). Omitted fields reset to blank. `billing_address` is
    required (with its required `country`); `vat_status` and `updated_at` are not accepted (engine-owned / server-set).

        Attributes:
            billing_address (BillingAddress): A billing address. Everything is optional **except** `country`, which tax
                determination needs (docs/34 §2.2). `country` is an ISO 3166-1 alpha-2 code, uppercased by the server.
            legal_name (str | Unset):
            company_name (str | Unset):
            vat_number (str | Unset):
            tax_id (LabelValue | None | Unset):
            custom_invoice_fields (list[LabelValue] | Unset):
            billing_email (str | Unset):
            invoice_locale (str | Unset):
    """

    billing_address: BillingAddress
    legal_name: str | Unset = UNSET
    company_name: str | Unset = UNSET
    vat_number: str | Unset = UNSET
    tax_id: LabelValue | None | Unset = UNSET
    custom_invoice_fields: list[LabelValue] | Unset = UNSET
    billing_email: str | Unset = UNSET
    invoice_locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.label_value import LabelValue  # noqa: PLC0415

        billing_address = self.billing_address.to_dict()

        legal_name = self.legal_name

        company_name = self.company_name

        vat_number = self.vat_number

        tax_id: dict[str, Any] | None | Unset
        if isinstance(self.tax_id, Unset):
            tax_id = UNSET
        elif isinstance(self.tax_id, LabelValue):
            tax_id = self.tax_id.to_dict()
        else:
            tax_id = self.tax_id

        custom_invoice_fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.custom_invoice_fields, Unset):
            custom_invoice_fields = []
            for custom_invoice_fields_item_data in self.custom_invoice_fields:
                custom_invoice_fields_item = custom_invoice_fields_item_data.to_dict()
                custom_invoice_fields.append(custom_invoice_fields_item)

        billing_email = self.billing_email

        invoice_locale = self.invoice_locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "billing_address": billing_address,
            }
        )
        if legal_name is not UNSET:
            field_dict["legal_name"] = legal_name
        if company_name is not UNSET:
            field_dict["company_name"] = company_name
        if vat_number is not UNSET:
            field_dict["vat_number"] = vat_number
        if tax_id is not UNSET:
            field_dict["tax_id"] = tax_id
        if custom_invoice_fields is not UNSET:
            field_dict["custom_invoice_fields"] = custom_invoice_fields
        if billing_email is not UNSET:
            field_dict["billing_email"] = billing_email
        if invoice_locale is not UNSET:
            field_dict["invoice_locale"] = invoice_locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.billing_address import BillingAddress  # noqa: PLC0415
        from ..models.label_value import LabelValue  # noqa: PLC0415

        d = dict(src_dict)
        billing_address = BillingAddress.from_dict(d.pop("billing_address"))

        legal_name = d.pop("legal_name", UNSET)

        company_name = d.pop("company_name", UNSET)

        vat_number = d.pop("vat_number", UNSET)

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

        _custom_invoice_fields = d.pop("custom_invoice_fields", UNSET)
        custom_invoice_fields: list[LabelValue] | Unset = UNSET
        if _custom_invoice_fields is not UNSET:
            custom_invoice_fields = []
            for custom_invoice_fields_item_data in _custom_invoice_fields:
                custom_invoice_fields_item = LabelValue.from_dict(custom_invoice_fields_item_data)

                custom_invoice_fields.append(custom_invoice_fields_item)

        billing_email = d.pop("billing_email", UNSET)

        invoice_locale = d.pop("invoice_locale", UNSET)

        billing_profile_update = cls(
            billing_address=billing_address,
            legal_name=legal_name,
            company_name=company_name,
            vat_number=vat_number,
            tax_id=tax_id,
            custom_invoice_fields=custom_invoice_fields,
            billing_email=billing_email,
            invoice_locale=invoice_locale,
        )

        billing_profile_update.additional_properties = d
        return billing_profile_update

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
