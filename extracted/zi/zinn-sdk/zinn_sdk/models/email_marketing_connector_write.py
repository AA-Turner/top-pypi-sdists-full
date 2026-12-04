from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingConnectorWrite")


@_attrs_define
class EmailMarketingConnectorWrite:
    """
    Attributes:
        name (str | Unset):
        allowed_hosts (list[str] | Unset):
        signup_form_id (None | Unset | UUID):
        enabled (bool | Unset):
    """

    name: str | Unset = UNSET
    allowed_hosts: list[str] | Unset = UNSET
    signup_form_id: None | Unset | UUID = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        allowed_hosts: list[str] | Unset = UNSET
        if not isinstance(self.allowed_hosts, Unset):
            allowed_hosts = self.allowed_hosts

        signup_form_id: None | str | Unset
        if isinstance(self.signup_form_id, Unset):
            signup_form_id = UNSET
        elif isinstance(self.signup_form_id, UUID):
            signup_form_id = str(self.signup_form_id)
        else:
            signup_form_id = self.signup_form_id

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if allowed_hosts is not UNSET:
            field_dict["allowed_hosts"] = allowed_hosts
        if signup_form_id is not UNSET:
            field_dict["signup_form_id"] = signup_form_id
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        allowed_hosts = cast(list[str], d.pop("allowed_hosts", UNSET))

        def _parse_signup_form_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                signup_form_id_type_0 = UUID(data)

                return signup_form_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        signup_form_id = _parse_signup_form_id(d.pop("signup_form_id", UNSET))

        enabled = d.pop("enabled", UNSET)

        email_marketing_connector_write = cls(
            name=name,
            allowed_hosts=allowed_hosts,
            signup_form_id=signup_form_id,
            enabled=enabled,
        )

        email_marketing_connector_write.additional_properties = d
        return email_marketing_connector_write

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
