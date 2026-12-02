from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.link_coverage import LinkCoverage
    from ..models.link_rollup import LinkRollup
    from ..models.link_target import LinkTarget


T = TypeVar("T", bound="LinkTargetPage")


@_attrs_define
class LinkTargetPage:
    """
    Attributes:
        items (list[LinkTarget]):
        total (int):
        offset (int):
        limit (int):
        has_more (bool):
        rollup (LinkRollup): Combined totals across **every** target the filters matched — the *"including variants of
            it"* number. Not the sum of the page, so it does not change as you page.
        coverage (LinkCoverage): How much of the estate the report is based on. ⛔ Without it a customer cannot tell *"no
            outbound links"* from *"never scanned"*, and those lead to opposite actions.
    """

    items: list[LinkTarget]
    total: int
    offset: int
    limit: int
    has_more: bool
    rollup: LinkRollup
    coverage: LinkCoverage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        total = self.total

        offset = self.offset

        limit = self.limit

        has_more = self.has_more

        rollup = self.rollup.to_dict()

        coverage = self.coverage.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "total": total,
                "offset": offset,
                "limit": limit,
                "has_more": has_more,
                "rollup": rollup,
                "coverage": coverage,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link_coverage import LinkCoverage  # noqa: PLC0415
        from ..models.link_rollup import LinkRollup  # noqa: PLC0415
        from ..models.link_target import LinkTarget  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = LinkTarget.from_dict(items_item_data)

            items.append(items_item)

        total = d.pop("total")

        offset = d.pop("offset")

        limit = d.pop("limit")

        has_more = d.pop("has_more")

        rollup = LinkRollup.from_dict(d.pop("rollup"))

        coverage = LinkCoverage.from_dict(d.pop("coverage"))

        link_target_page = cls(
            items=items,
            total=total,
            offset=offset,
            limit=limit,
            has_more=has_more,
            rollup=rollup,
            coverage=coverage,
        )

        link_target_page.additional_properties = d
        return link_target_page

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
