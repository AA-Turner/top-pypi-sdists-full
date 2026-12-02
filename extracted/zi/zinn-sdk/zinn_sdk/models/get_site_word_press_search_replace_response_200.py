from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_site_word_press_search_replace_response_200_last_type_0 import (
        GetSiteWordPressSearchReplaceResponse200LastType0,
    )


T = TypeVar("T", bound="GetSiteWordPressSearchReplaceResponse200")


@_attrs_define
class GetSiteWordPressSearchReplaceResponse200:
    """
    Attributes:
        running (bool):
        last (GetSiteWordPressSearchReplaceResponse200LastType0 | None):
    """

    running: bool
    last: GetSiteWordPressSearchReplaceResponse200LastType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.get_site_word_press_search_replace_response_200_last_type_0 import (
            GetSiteWordPressSearchReplaceResponse200LastType0,  # noqa: PLC0415
        )

        running = self.running

        last: dict[str, Any] | None
        if isinstance(self.last, GetSiteWordPressSearchReplaceResponse200LastType0):
            last = self.last.to_dict()
        else:
            last = self.last

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "running": running,
                "last": last,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_site_word_press_search_replace_response_200_last_type_0 import (
            GetSiteWordPressSearchReplaceResponse200LastType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        running = d.pop("running")

        def _parse_last(data: object) -> GetSiteWordPressSearchReplaceResponse200LastType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_type_0 = GetSiteWordPressSearchReplaceResponse200LastType0.from_dict(data)

                return last_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(GetSiteWordPressSearchReplaceResponse200LastType0 | None, data)

        last = _parse_last(d.pop("last"))

        get_site_word_press_search_replace_response_200 = cls(
            running=running,
            last=last,
        )

        get_site_word_press_search_replace_response_200.additional_properties = d
        return get_site_word_press_search_replace_response_200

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
