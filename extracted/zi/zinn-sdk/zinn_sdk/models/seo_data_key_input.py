from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoDataKeyInput")


@_attrs_define
class SeoDataKeyInput:
    """
    Attributes:
        api_key (str | Unset):
        access_id (str | Unset): Moz Links API v2 only.
        access_secret (str | Unset): Moz Links API v2 only (the Secret Key that pairs with the Access ID).
        database (str | Unset): Semrush regional database (default us).
    """

    api_key: str | Unset = UNSET
    access_id: str | Unset = UNSET
    access_secret: str | Unset = UNSET
    database: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        api_key = self.api_key

        access_id = self.access_id

        access_secret = self.access_secret

        database = self.database

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if api_key is not UNSET:
            field_dict["api_key"] = api_key
        if access_id is not UNSET:
            field_dict["access_id"] = access_id
        if access_secret is not UNSET:
            field_dict["access_secret"] = access_secret
        if database is not UNSET:
            field_dict["database"] = database

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        api_key = d.pop("api_key", UNSET)

        access_id = d.pop("access_id", UNSET)

        access_secret = d.pop("access_secret", UNSET)

        database = d.pop("database", UNSET)

        seo_data_key_input = cls(
            api_key=api_key,
            access_id=access_id,
            access_secret=access_secret,
            database=database,
        )

        seo_data_key_input.additional_properties = d
        return seo_data_key_input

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
