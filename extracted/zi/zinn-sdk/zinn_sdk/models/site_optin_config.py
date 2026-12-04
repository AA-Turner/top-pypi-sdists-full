from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_optin_wording import SiteOptinWording


T = TypeVar("T", bound="SiteOptinConfig")


@_attrs_define
class SiteOptinConfig:
    """
    Attributes:
        enabled (bool): false = render NO box.
        category (str):
        wording (None | SiteOptinWording):
    """

    enabled: bool
    category: str
    wording: None | SiteOptinWording
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_optin_wording import SiteOptinWording  # noqa: PLC0415

        enabled = self.enabled

        category = self.category

        wording: dict[str, Any] | None
        if isinstance(self.wording, SiteOptinWording):
            wording = self.wording.to_dict()
        else:
            wording = self.wording

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "category": category,
                "wording": wording,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_optin_wording import SiteOptinWording  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        category = d.pop("category")

        def _parse_wording(data: object) -> None | SiteOptinWording:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                wording_type_1 = SiteOptinWording.from_dict(data)

                return wording_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteOptinWording, data)

        wording = _parse_wording(d.pop("wording"))

        site_optin_config = cls(
            enabled=enabled,
            category=category,
            wording=wording,
        )

        site_optin_config.additional_properties = d
        return site_optin_config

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
