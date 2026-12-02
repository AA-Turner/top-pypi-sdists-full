from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PreviewAdminGoogleAdsListResponse200Data")


@_attrs_define
class PreviewAdminGoogleAdsListResponse200Data:
    """
    Attributes:
        key (str | Unset):
        accounts (int | Unset):
        people (int | Unset):
        rows (int | Unset):
        opted_out (int | Unset):
        unusable_email (int | Unset):
        duplicates (int | Unset):
        with_name (int | Unset):
    """

    key: str | Unset = UNSET
    accounts: int | Unset = UNSET
    people: int | Unset = UNSET
    rows: int | Unset = UNSET
    opted_out: int | Unset = UNSET
    unusable_email: int | Unset = UNSET
    duplicates: int | Unset = UNSET
    with_name: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        accounts = self.accounts

        people = self.people

        rows = self.rows

        opted_out = self.opted_out

        unusable_email = self.unusable_email

        duplicates = self.duplicates

        with_name = self.with_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if key is not UNSET:
            field_dict["key"] = key
        if accounts is not UNSET:
            field_dict["accounts"] = accounts
        if people is not UNSET:
            field_dict["people"] = people
        if rows is not UNSET:
            field_dict["rows"] = rows
        if opted_out is not UNSET:
            field_dict["opted_out"] = opted_out
        if unusable_email is not UNSET:
            field_dict["unusable_email"] = unusable_email
        if duplicates is not UNSET:
            field_dict["duplicates"] = duplicates
        if with_name is not UNSET:
            field_dict["with_name"] = with_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key", UNSET)

        accounts = d.pop("accounts", UNSET)

        people = d.pop("people", UNSET)

        rows = d.pop("rows", UNSET)

        opted_out = d.pop("opted_out", UNSET)

        unusable_email = d.pop("unusable_email", UNSET)

        duplicates = d.pop("duplicates", UNSET)

        with_name = d.pop("with_name", UNSET)

        preview_admin_google_ads_list_response_200_data = cls(
            key=key,
            accounts=accounts,
            people=people,
            rows=rows,
            opted_out=opted_out,
            unusable_email=unusable_email,
            duplicates=duplicates,
            with_name=with_name,
        )

        preview_admin_google_ads_list_response_200_data.additional_properties = d
        return preview_admin_google_ads_list_response_200_data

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
