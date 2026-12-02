from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_visibility_domain_options_response_200_options_item import (
        ListVisibilityDomainOptionsResponse200OptionsItem,
    )


T = TypeVar("T", bound="ListVisibilityDomainOptionsResponse200")


@_attrs_define
class ListVisibilityDomainOptionsResponse200:
    """
    Attributes:
        options (list[ListVisibilityDomainOptionsResponse200OptionsItem]):
    """

    options: list[ListVisibilityDomainOptionsResponse200OptionsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        options = []
        for options_item_data in self.options:
            options_item = options_item_data.to_dict()
            options.append(options_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "options": options,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_visibility_domain_options_response_200_options_item import (
            ListVisibilityDomainOptionsResponse200OptionsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        options = []
        _options = d.pop("options")
        for options_item_data in _options:
            options_item = ListVisibilityDomainOptionsResponse200OptionsItem.from_dict(options_item_data)

            options.append(options_item)

        list_visibility_domain_options_response_200 = cls(
            options=options,
        )

        list_visibility_domain_options_response_200.additional_properties = d
        return list_visibility_domain_options_response_200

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
