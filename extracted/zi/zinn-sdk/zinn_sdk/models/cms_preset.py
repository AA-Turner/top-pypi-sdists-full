from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cms_preset_auth_scheme import CmsPresetAuthScheme
from ..models.cms_preset_key import CmsPresetKey

T = TypeVar("T", bound="CmsPreset")


@_attrs_define
class CmsPreset:
    """One headless CMS product we can publish to. ⛔ The capability sets genuinely differ: Ghost is the only one with a
    first-class canonical-url field, and Webflow claims almost nothing because a Webflow collection's fields are
    whatever the designer made them.

        Attributes:
            key (CmsPresetKey):
            label (str):
            auth_scheme (CmsPresetAuthScheme):
            default_collection (str):
            setup_hint (str): Where in that product's admin the customer finds their key.
            capabilities (list[str]):
    """

    key: CmsPresetKey
    label: str
    auth_scheme: CmsPresetAuthScheme
    default_collection: str
    setup_hint: str
    capabilities: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        label = self.label

        auth_scheme = self.auth_scheme.value

        default_collection = self.default_collection

        setup_hint = self.setup_hint

        capabilities = self.capabilities

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "auth_scheme": auth_scheme,
                "default_collection": default_collection,
                "setup_hint": setup_hint,
                "capabilities": capabilities,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = CmsPresetKey(d.pop("key"))

        label = d.pop("label")

        auth_scheme = CmsPresetAuthScheme(d.pop("auth_scheme"))

        default_collection = d.pop("default_collection")

        setup_hint = d.pop("setup_hint")

        capabilities = cast(list[str], d.pop("capabilities"))

        cms_preset = cls(
            key=key,
            label=label,
            auth_scheme=auth_scheme,
            default_collection=default_collection,
            setup_hint=setup_hint,
            capabilities=capabilities,
        )

        cms_preset.additional_properties = d
        return cms_preset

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
