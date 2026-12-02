from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_news_counts_row import AdminNewsCountsRow


T = TypeVar("T", bound="AdminNewsPoolCounts")


@_attrs_define
class AdminNewsPoolCounts:
    """
    Attributes:
        status (AdminNewsCountsRow):
        by_source (list[AdminNewsCountsRow]):
        by_locale (list[AdminNewsCountsRow]):
        suppressed (int): Addresses never to be mailed (keyed hashes only).
    """

    status: AdminNewsCountsRow
    by_source: list[AdminNewsCountsRow]
    by_locale: list[AdminNewsCountsRow]
    suppressed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.to_dict()

        by_source = []
        for by_source_item_data in self.by_source:
            by_source_item = by_source_item_data.to_dict()
            by_source.append(by_source_item)

        by_locale = []
        for by_locale_item_data in self.by_locale:
            by_locale_item = by_locale_item_data.to_dict()
            by_locale.append(by_locale_item)

        suppressed = self.suppressed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "by_source": by_source,
                "by_locale": by_locale,
                "suppressed": suppressed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_news_counts_row import AdminNewsCountsRow  # noqa: PLC0415

        d = dict(src_dict)
        status = AdminNewsCountsRow.from_dict(d.pop("status"))

        by_source = []
        _by_source = d.pop("by_source")
        for by_source_item_data in _by_source:
            by_source_item = AdminNewsCountsRow.from_dict(by_source_item_data)

            by_source.append(by_source_item)

        by_locale = []
        _by_locale = d.pop("by_locale")
        for by_locale_item_data in _by_locale:
            by_locale_item = AdminNewsCountsRow.from_dict(by_locale_item_data)

            by_locale.append(by_locale_item)

        suppressed = d.pop("suppressed")

        admin_news_pool_counts = cls(
            status=status,
            by_source=by_source,
            by_locale=by_locale,
            suppressed=suppressed,
        )

        admin_news_pool_counts.additional_properties = d
        return admin_news_pool_counts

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
