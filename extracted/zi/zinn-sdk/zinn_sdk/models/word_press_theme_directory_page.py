from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.word_press_directory_theme import WordPressDirectoryTheme


T = TypeVar("T", bound="WordPressThemeDirectoryPage")


@_attrs_define
class WordPressThemeDirectoryPage:
    """One page of directory results, with enough to render a pager.

    Attributes:
        data (list[WordPressDirectoryTheme]):
        page (int):
        pages (int): Total pages available. `0` when nothing matched.
        total (int): Total matching themes across all pages.
    """

    data: list[WordPressDirectoryTheme]
    page: int
    pages: int
    total: int

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page

        pages = self.pages

        total = self.total

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "page": page,
                "pages": pages,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_directory_theme import WordPressDirectoryTheme  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = WordPressDirectoryTheme.from_dict(data_item_data)

            data.append(data_item)

        page = d.pop("page")

        pages = d.pop("pages")

        total = d.pop("total")

        word_press_theme_directory_page = cls(
            data=data,
            page=page,
            pages=pages,
            total=total,
        )

        return word_press_theme_directory_page
