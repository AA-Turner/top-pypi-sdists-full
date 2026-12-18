from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.footprint_pair import FootprintPair
    from ..models.footprint_run_detail_pairs_account_wide_item import FootprintRunDetailPairsAccountWideItem


T = TypeVar("T", bound="FootprintRunDetailPairs")


@_attrs_define
class FootprintRunDetailPairs:
    """
    Attributes:
        total (int): Every linked pair, not only those listed.
        pairs (list[FootprintPair]):
        account_wide (list[FootprintRunDetailPairsAccountWideItem]): Findings so wide every pair of sites shares them.
    """

    total: int
    pairs: list[FootprintPair]
    account_wide: list[FootprintRunDetailPairsAccountWideItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        pairs = []
        for pairs_item_data in self.pairs:
            pairs_item = pairs_item_data.to_dict()
            pairs.append(pairs_item)

        account_wide = []
        for account_wide_item_data in self.account_wide:
            account_wide_item = account_wide_item_data.to_dict()
            account_wide.append(account_wide_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "pairs": pairs,
                "account_wide": account_wide,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.footprint_pair import FootprintPair  # noqa: PLC0415
        from ..models.footprint_run_detail_pairs_account_wide_item import FootprintRunDetailPairsAccountWideItem  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        pairs = []
        _pairs = d.pop("pairs")
        for pairs_item_data in _pairs:
            pairs_item = FootprintPair.from_dict(pairs_item_data)

            pairs.append(pairs_item)

        account_wide = []
        _account_wide = d.pop("account_wide")
        for account_wide_item_data in _account_wide:
            account_wide_item = FootprintRunDetailPairsAccountWideItem.from_dict(account_wide_item_data)

            account_wide.append(account_wide_item)

        footprint_run_detail_pairs = cls(
            total=total,
            pairs=pairs,
            account_wide=account_wide,
        )

        footprint_run_detail_pairs.additional_properties = d
        return footprint_run_detail_pairs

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
