from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_import_row_attributes import EmailMarketingImportRowAttributes


T = TypeVar("T", bound="EmailMarketingImportRow")


@_attrs_define
class EmailMarketingImportRow:
    """
    Attributes:
        email (str):
        phone (str | Unset): Mobile number in international format (+447700900123), for SMS and WhatsApp.
        locale (str | Unset):
        consented_at (str | Unset): When the person gave consent (ISO 8601), if the customer's records say.
        attributes (EmailMarketingImportRowAttributes | Unset):
    """

    email: str
    phone: str | Unset = UNSET
    locale: str | Unset = UNSET
    consented_at: str | Unset = UNSET
    attributes: EmailMarketingImportRowAttributes | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        phone = self.phone

        locale = self.locale

        consented_at = self.consented_at

        attributes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.attributes, Unset):
            attributes = self.attributes.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
            }
        )
        if phone is not UNSET:
            field_dict["phone"] = phone
        if locale is not UNSET:
            field_dict["locale"] = locale
        if consented_at is not UNSET:
            field_dict["consented_at"] = consented_at
        if attributes is not UNSET:
            field_dict["attributes"] = attributes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_import_row_attributes import EmailMarketingImportRowAttributes  # noqa: PLC0415

        d = dict(src_dict)
        email = d.pop("email")

        phone = d.pop("phone", UNSET)

        locale = d.pop("locale", UNSET)

        consented_at = d.pop("consented_at", UNSET)

        _attributes = d.pop("attributes", UNSET)
        attributes: EmailMarketingImportRowAttributes | Unset
        if isinstance(_attributes, Unset):
            attributes = UNSET
        else:
            attributes = EmailMarketingImportRowAttributes.from_dict(_attributes)

        email_marketing_import_row = cls(
            email=email,
            phone=phone,
            locale=locale,
            consented_at=consented_at,
            attributes=attributes,
        )

        email_marketing_import_row.additional_properties = d
        return email_marketing_import_row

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
