from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectContainerCampaignsBody")


@_attrs_define
class ConnectContainerCampaignsBody:
    """
    Attributes:
        consent_text (str | Unset): The consent sentence of the new sign-up form. English when left out.
        locale (str | Unset): The language of the new sign-up form. Default: 'en'.
    """

    consent_text: str | Unset = UNSET
    locale: str | Unset = "en"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        consent_text = self.consent_text

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if consent_text is not UNSET:
            field_dict["consent_text"] = consent_text
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        consent_text = d.pop("consent_text", UNSET)

        locale = d.pop("locale", UNSET)

        connect_container_campaigns_body = cls(
            consent_text=consent_text,
            locale=locale,
        )

        connect_container_campaigns_body.additional_properties = d
        return connect_container_campaigns_body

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
