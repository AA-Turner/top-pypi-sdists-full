from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateSeoGoogleBody")


@_attrs_define
class UpdateSeoGoogleBody:
    """
    Attributes:
        search_console_property (None | str | Unset):
        analytics_property (None | str | Unset):
        business_location (None | str | Unset):
    """

    search_console_property: None | str | Unset = UNSET
    analytics_property: None | str | Unset = UNSET
    business_location: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        search_console_property: None | str | Unset
        if isinstance(self.search_console_property, Unset):
            search_console_property = UNSET
        else:
            search_console_property = self.search_console_property

        analytics_property: None | str | Unset
        if isinstance(self.analytics_property, Unset):
            analytics_property = UNSET
        else:
            analytics_property = self.analytics_property

        business_location: None | str | Unset
        if isinstance(self.business_location, Unset):
            business_location = UNSET
        else:
            business_location = self.business_location

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if search_console_property is not UNSET:
            field_dict["search_console_property"] = search_console_property
        if analytics_property is not UNSET:
            field_dict["analytics_property"] = analytics_property
        if business_location is not UNSET:
            field_dict["business_location"] = business_location

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_search_console_property(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        search_console_property = _parse_search_console_property(d.pop("search_console_property", UNSET))

        def _parse_analytics_property(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        analytics_property = _parse_analytics_property(d.pop("analytics_property", UNSET))

        def _parse_business_location(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        business_location = _parse_business_location(d.pop("business_location", UNSET))

        update_seo_google_body = cls(
            search_console_property=search_console_property,
            analytics_property=analytics_property,
            business_location=business_location,
        )

        update_seo_google_body.additional_properties = d
        return update_seo_google_body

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
