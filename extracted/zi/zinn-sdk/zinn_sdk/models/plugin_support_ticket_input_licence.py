from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginSupportTicketInputLicence")


@_attrs_define
class PluginSupportTicketInputLicence:
    """A CLAIM, verified with Freemius before it changes priority.

    Attributes:
        plan (str | Unset):
        freemius_install_id (str | Unset):
        freemius_license_id (str | Unset):
    """

    plan: str | Unset = UNSET
    freemius_install_id: str | Unset = UNSET
    freemius_license_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan = self.plan

        freemius_install_id = self.freemius_install_id

        freemius_license_id = self.freemius_license_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if plan is not UNSET:
            field_dict["plan"] = plan
        if freemius_install_id is not UNSET:
            field_dict["freemius_install_id"] = freemius_install_id
        if freemius_license_id is not UNSET:
            field_dict["freemius_license_id"] = freemius_license_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan = d.pop("plan", UNSET)

        freemius_install_id = d.pop("freemius_install_id", UNSET)

        freemius_license_id = d.pop("freemius_license_id", UNSET)

        plugin_support_ticket_input_licence = cls(
            plan=plan,
            freemius_install_id=freemius_install_id,
            freemius_license_id=freemius_license_id,
        )

        plugin_support_ticket_input_licence.additional_properties = d
        return plugin_support_ticket_input_licence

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
