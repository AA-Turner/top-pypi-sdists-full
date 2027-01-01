from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.auth_method_forge_forge import AuthMethodForgeForge
from ..models.auth_method_forge_icon import AuthMethodForgeIcon






T = TypeVar("T", bound="AuthMethodForge")



@_attrs_define
class AuthMethodForge:
    """ 
        Attributes:
            forge (AuthMethodForgeForge): Names the forge in the sign-in routes.
            label (str): Display name of the forge, such as "GitHub" or "Forgejo".
            icon (AuthMethodForgeIcon): A stable token the page maps to the forge's brand icon.
     """

    forge: AuthMethodForgeForge
    label: str
    icon: AuthMethodForgeIcon
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        label = self.label

        icon = self.icon.value


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "label": label,
            "icon": icon,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = AuthMethodForgeForge(d.pop("forge"))




        label = d.pop("label")

        icon = AuthMethodForgeIcon(d.pop("icon"))




        auth_method_forge = cls(
            forge=forge,
            label=label,
            icon=icon,
        )


        auth_method_forge.additional_properties = d
        return auth_method_forge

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
