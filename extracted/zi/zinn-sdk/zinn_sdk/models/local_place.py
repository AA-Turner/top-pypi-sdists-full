from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.local_place_device import LocalPlaceDevice
from ..types import UNSET, Unset

T = TypeVar("T", bound="LocalPlace")


@_attrs_define
class LocalPlace:
    """
    Attributes:
        geo_id (int):
        name (str):
        country (str | Unset):
        language (str | Unset): Results language; default `en`.
        device (LocalPlaceDevice | Unset): Local searches are mostly made on a phone, so `mobile` is the default.
    """

    geo_id: int
    name: str
    country: str | Unset = UNSET
    language: str | Unset = UNSET
    device: LocalPlaceDevice | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        geo_id = self.geo_id

        name = self.name

        country = self.country

        language = self.language

        device: str | Unset = UNSET
        if not isinstance(self.device, Unset):
            device = self.device.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "geo_id": geo_id,
                "name": name,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if language is not UNSET:
            field_dict["language"] = language
        if device is not UNSET:
            field_dict["device"] = device

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        geo_id = d.pop("geo_id")

        name = d.pop("name")

        country = d.pop("country", UNSET)

        language = d.pop("language", UNSET)

        _device = d.pop("device", UNSET)
        device: LocalPlaceDevice | Unset
        if isinstance(_device, Unset):
            device = UNSET
        else:
            device = LocalPlaceDevice(_device)

        local_place = cls(
            geo_id=geo_id,
            name=name,
            country=country,
            language=language,
            device=device,
        )

        local_place.additional_properties = d
        return local_place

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
