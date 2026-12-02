from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_lead_row_attributes import EmailMarketingColdLeadRowAttributes


T = TypeVar("T", bound="EmailMarketingColdLeadRow")


@_attrs_define
class EmailMarketingColdLeadRow:
    """
    Attributes:
        email (str):
        first_name (str | Unset):
        last_name (str | Unset):
        company (str | Unset):
        title (str | Unset):
        country (str | Unset): Two-letter country code; else the domain decides.
        attributes (EmailMarketingColdLeadRowAttributes | Unset):
    """

    email: str
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    company: str | Unset = UNSET
    title: str | Unset = UNSET
    country: str | Unset = UNSET
    attributes: EmailMarketingColdLeadRowAttributes | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        first_name = self.first_name

        last_name = self.last_name

        company = self.company

        title = self.title

        country = self.country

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
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if company is not UNSET:
            field_dict["company"] = company
        if title is not UNSET:
            field_dict["title"] = title
        if country is not UNSET:
            field_dict["country"] = country
        if attributes is not UNSET:
            field_dict["attributes"] = attributes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_lead_row_attributes import EmailMarketingColdLeadRowAttributes  # noqa: PLC0415

        d = dict(src_dict)
        email = d.pop("email")

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        company = d.pop("company", UNSET)

        title = d.pop("title", UNSET)

        country = d.pop("country", UNSET)

        _attributes = d.pop("attributes", UNSET)
        attributes: EmailMarketingColdLeadRowAttributes | Unset
        if isinstance(_attributes, Unset):
            attributes = UNSET
        else:
            attributes = EmailMarketingColdLeadRowAttributes.from_dict(_attributes)

        email_marketing_cold_lead_row = cls(
            email=email,
            first_name=first_name,
            last_name=last_name,
            company=company,
            title=title,
            country=country,
            attributes=attributes,
        )

        email_marketing_cold_lead_row.additional_properties = d
        return email_marketing_cold_lead_row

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
