from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_ledger_balance import MarketplaceLedgerBalance
    from ..models.marketplace_ledger_entry import MarketplaceLedgerEntry
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="MarketplaceLedger")


@_attrs_define
class MarketplaceLedger:
    """
    Attributes:
        data (list[MarketplaceLedgerEntry]):
        page (PageMeta):
        balance (MarketplaceLedgerBalance): Computed by the database over EVERY entry, never summed from the page above
            it — a paginated list summed in a client is wrong from the second page onward, and wrong about the vendor's own
            money.
    """

    data: list[MarketplaceLedgerEntry]
    page: PageMeta
    balance: MarketplaceLedgerBalance
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        balance = self.balance.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "balance": balance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_ledger_balance import MarketplaceLedgerBalance  # noqa: PLC0415
        from ..models.marketplace_ledger_entry import MarketplaceLedgerEntry  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplaceLedgerEntry.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        balance = MarketplaceLedgerBalance.from_dict(d.pop("balance"))

        marketplace_ledger = cls(
            data=data,
            page=page,
            balance=balance,
        )

        marketplace_ledger.additional_properties = d
        return marketplace_ledger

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
