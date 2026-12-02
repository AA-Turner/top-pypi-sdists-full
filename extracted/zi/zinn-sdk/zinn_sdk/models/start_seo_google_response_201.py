from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.start_seo_google_response_201_status import StartSeoGoogleResponse201Status

T = TypeVar("T", bound="StartSeoGoogleResponse201")


@_attrs_define
class StartSeoGoogleResponse201:
    """
    Attributes:
        consent_url (str):
        status (StartSeoGoogleResponse201Status):
    """

    consent_url: str
    status: StartSeoGoogleResponse201Status
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        consent_url = self.consent_url

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "consent_url": consent_url,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        consent_url = d.pop("consent_url")

        status = StartSeoGoogleResponse201Status(d.pop("status"))

        start_seo_google_response_201 = cls(
            consent_url=consent_url,
            status=status,
        )

        start_seo_google_response_201.additional_properties = d
        return start_seo_google_response_201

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
