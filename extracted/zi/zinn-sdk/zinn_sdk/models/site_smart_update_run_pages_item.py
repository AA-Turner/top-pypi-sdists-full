from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_smart_update_run_pages_item_broke import SiteSmartUpdateRunPagesItemBroke

T = TypeVar("T", bound="SiteSmartUpdateRunPagesItem")


@_attrs_define
class SiteSmartUpdateRunPagesItem:
    """
    Attributes:
        path (str): Path on the site, e.g. `/contact/`.
        title (str): The page's title as served before the update.
        before (int): HTTP status before the update; 0 = no answer.
        after (int): HTTP status after the update; 0 = no answer.
        broke (SiteSmartUpdateRunPagesItemBroke): How the update broke this page; empty when it did not.
    """

    path: str
    title: str
    before: int
    after: int
    broke: SiteSmartUpdateRunPagesItemBroke

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        title = self.title

        before = self.before

        after = self.after

        broke = self.broke.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
                "title": title,
                "before": before,
                "after": after,
                "broke": broke,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        title = d.pop("title")

        before = d.pop("before")

        after = d.pop("after")

        broke = SiteSmartUpdateRunPagesItemBroke(d.pop("broke"))

        site_smart_update_run_pages_item = cls(
            path=path,
            title=title,
            before=before,
            after=after,
            broke=broke,
        )

        return site_smart_update_run_pages_item
