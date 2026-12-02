from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_guard_input_licence import SeoGuardInputLicence


T = TypeVar("T", bound="SeoGuardInput")


@_attrs_define
class SeoGuardInput:
    """
    Attributes:
        enabled (bool | Unset):
        key_urls (list[str] | Unset):
        licence (SeoGuardInputLicence | Unset):
        rebaseline (bool | Unset):  Default: False.
        check_now (bool | Unset):  Default: False.
    """

    enabled: bool | Unset = UNSET
    key_urls: list[str] | Unset = UNSET
    licence: SeoGuardInputLicence | Unset = UNSET
    rebaseline: bool | Unset = False
    check_now: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        key_urls: list[str] | Unset = UNSET
        if not isinstance(self.key_urls, Unset):
            key_urls = self.key_urls

        licence: dict[str, Any] | Unset = UNSET
        if not isinstance(self.licence, Unset):
            licence = self.licence.to_dict()

        rebaseline = self.rebaseline

        check_now = self.check_now

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if key_urls is not UNSET:
            field_dict["key_urls"] = key_urls
        if licence is not UNSET:
            field_dict["licence"] = licence
        if rebaseline is not UNSET:
            field_dict["rebaseline"] = rebaseline
        if check_now is not UNSET:
            field_dict["check_now"] = check_now

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_guard_input_licence import SeoGuardInputLicence  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        key_urls = cast(list[str], d.pop("key_urls", UNSET))

        _licence = d.pop("licence", UNSET)
        licence: SeoGuardInputLicence | Unset
        if isinstance(_licence, Unset):
            licence = UNSET
        else:
            licence = SeoGuardInputLicence.from_dict(_licence)

        rebaseline = d.pop("rebaseline", UNSET)

        check_now = d.pop("check_now", UNSET)

        seo_guard_input = cls(
            enabled=enabled,
            key_urls=key_urls,
            licence=licence,
            rebaseline=rebaseline,
            check_now=check_now,
        )

        seo_guard_input.additional_properties = d
        return seo_guard_input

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
