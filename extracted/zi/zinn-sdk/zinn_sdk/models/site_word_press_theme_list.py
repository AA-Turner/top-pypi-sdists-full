from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_word_press_theme import SiteWordPressTheme


T = TypeVar("T", bound="SiteWordPressThemeList")


@_attrs_define
class SiteWordPressThemeList:
    """A site's installed themes.

    Attributes:
        data (list[SiteWordPressTheme]): The installed themes.
        restore_point (None | Unset | UUID): P3-066: on the response to a manual update only, the id of the backup taken
            just before it (one point covers a burst of updates made within 15 minutes, so "update all" restores to the site
            before the first). `POST /v1/sites/{siteId}/backups/restore` with this id is "Undo this update". `null` where
            the platform cannot take one. Never set on a plain read.
    """

    data: list[SiteWordPressTheme]
    restore_point: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        restore_point: None | str | Unset
        if isinstance(self.restore_point, Unset):
            restore_point = UNSET
        elif isinstance(self.restore_point, UUID):
            restore_point = str(self.restore_point)
        else:
            restore_point = self.restore_point

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )
        if restore_point is not UNSET:
            field_dict["restore_point"] = restore_point

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_theme import SiteWordPressTheme  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteWordPressTheme.from_dict(data_item_data)

            data.append(data_item)

        def _parse_restore_point(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restore_point_type_0 = UUID(data)

                return restore_point_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        restore_point = _parse_restore_point(d.pop("restore_point", UNSET))

        site_word_press_theme_list = cls(
            data=data,
            restore_point=restore_point,
        )

        return site_word_press_theme_list
