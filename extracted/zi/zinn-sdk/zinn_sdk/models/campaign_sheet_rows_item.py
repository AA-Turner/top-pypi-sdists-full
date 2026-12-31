from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_sheet_rows_item_consent import CampaignSheetRowsItemConsent

T = TypeVar("T", bound="CampaignSheetRowsItem")


@_attrs_define
class CampaignSheetRowsItem:
    """
    Attributes:
        email (str):
        first_name (str):
        last_name (str):
        consent (CampaignSheetRowsItemConsent):
        consent_value (str):
        skipped (bool):
    """

    email: str
    first_name: str
    last_name: str
    consent: CampaignSheetRowsItemConsent
    consent_value: str
    skipped: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        first_name = self.first_name

        last_name = self.last_name

        consent = self.consent.value

        consent_value = self.consent_value

        skipped = self.skipped

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "consent": consent,
                "consent_value": consent_value,
                "skipped": skipped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        first_name = d.pop("first_name")

        last_name = d.pop("last_name")

        consent = CampaignSheetRowsItemConsent(d.pop("consent"))

        consent_value = d.pop("consent_value")

        skipped = d.pop("skipped")

        campaign_sheet_rows_item = cls(
            email=email,
            first_name=first_name,
            last_name=last_name,
            consent=consent,
            consent_value=consent_value,
            skipped=skipped,
        )

        campaign_sheet_rows_item.additional_properties = d
        return campaign_sheet_rows_item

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
