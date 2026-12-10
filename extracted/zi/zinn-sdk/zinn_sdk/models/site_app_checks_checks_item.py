from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_app_checks_checks_item_category import SiteAppChecksChecksItemCategory
from ..models.site_app_checks_checks_item_id import SiteAppChecksChecksItemId
from ..models.site_app_checks_checks_item_state import SiteAppChecksChecksItemState

T = TypeVar("T", bound="SiteAppChecksChecksItem")


@_attrs_define
class SiteAppChecksChecksItem:
    """
    Attributes:
        id (SiteAppChecksChecksItemId):
        category (SiteAppChecksChecksItemCategory):
        state (SiteAppChecksChecksItemState):
        detail (str):
    """

    id: SiteAppChecksChecksItemId
    category: SiteAppChecksChecksItemCategory
    state: SiteAppChecksChecksItemState
    detail: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id.value

        category = self.category.value

        state = self.state.value

        detail = self.detail

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "category": category,
                "state": state,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = SiteAppChecksChecksItemId(d.pop("id"))

        category = SiteAppChecksChecksItemCategory(d.pop("category"))

        state = SiteAppChecksChecksItemState(d.pop("state"))

        detail = d.pop("detail")

        site_app_checks_checks_item = cls(
            id=id,
            category=category,
            state=state,
            detail=detail,
        )

        return site_app_checks_checks_item
