from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_word_press_settings_data import SiteWordPressSettingsData


T = TypeVar("T", bound="SiteWordPressSettings")


@_attrs_define
class SiteWordPressSettings:
    """A site's WordPress options, keyed by the vendor's option name. An object and not a list because the vendor publishes
    a map and the client renders one field per key — a new option therefore costs no change to this shape, the SDK, or
    any client that parses it.

        Attributes:
            data (SiteWordPressSettingsData): The options, keyed by name. Example: {'blogname': 'Example Shop',
                'blogdescription': 'Just another WordPress site'}.
    """

    data: SiteWordPressSettingsData

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_settings_data import SiteWordPressSettingsData  # noqa: PLC0415

        d = dict(src_dict)
        data = SiteWordPressSettingsData.from_dict(d.pop("data"))

        site_word_press_settings = cls(
            data=data,
        )

        return site_word_press_settings
