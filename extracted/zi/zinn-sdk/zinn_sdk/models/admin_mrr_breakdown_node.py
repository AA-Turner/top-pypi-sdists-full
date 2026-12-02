from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_mrr_breakdown_node_source import AdminMrrBreakdownNodeSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_mrr_breakdown_node_by_currency_item import AdminMrrBreakdownNodeByCurrencyItem
    from ..models.admin_mrr_trials import AdminMrrTrials


T = TypeVar("T", bound="AdminMrrBreakdownNode")


@_attrs_define
class AdminMrrBreakdownNode:
    """One family, line or item of the breakdown.

    Attributes:
        key (str): Family (hosting, domains, tools, other), line (product line code, add-on category, charge subject,
            domain_renewal) or item (plan code, add-on code, TLD).
        usd_minor (int | None):
        gbp_minor (int | None):
        arr_usd_minor (int | None): Annual run rate in US cents = 12 x usd_minor.
        arr_gbp_minor (int | None): Annual run rate in pence = 12 x gbp_minor.
        subscriptions (int): Counted subscriptions
        customers (int): Distinct paying organisations.
        trials (AdminMrrTrials): Active trials — NEVER revenue. `would_be_*` is the monthly USD list price they would
            pay.
        by_currency (list[AdminMrrBreakdownNodeByCurrencyItem]):
        source (AdminMrrBreakdownNodeSource | Unset): Where a line's rows come from (lines and items only).
        label (str | Unset): An item's catalogue name (plan or add-on); empty when it has none (a TLD, a charge).
        lines (list[AdminMrrBreakdownNode] | Unset):
        items (list[AdminMrrBreakdownNode] | Unset):
    """

    key: str
    usd_minor: int | None
    gbp_minor: int | None
    arr_usd_minor: int | None
    arr_gbp_minor: int | None
    subscriptions: int
    customers: int
    trials: AdminMrrTrials
    by_currency: list[AdminMrrBreakdownNodeByCurrencyItem]
    source: AdminMrrBreakdownNodeSource | Unset = UNSET
    label: str | Unset = UNSET
    lines: list[AdminMrrBreakdownNode] | Unset = UNSET
    items: list[AdminMrrBreakdownNode] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        usd_minor: int | None
        usd_minor = self.usd_minor

        gbp_minor: int | None
        gbp_minor = self.gbp_minor

        arr_usd_minor: int | None
        arr_usd_minor = self.arr_usd_minor

        arr_gbp_minor: int | None
        arr_gbp_minor = self.arr_gbp_minor

        subscriptions = self.subscriptions

        customers = self.customers

        trials = self.trials.to_dict()

        by_currency = []
        for by_currency_item_data in self.by_currency:
            by_currency_item = by_currency_item_data.to_dict()
            by_currency.append(by_currency_item)

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        label = self.label

        lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = []
            for lines_item_data in self.lines:
                lines_item = lines_item_data.to_dict()
                lines.append(lines_item)

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "usd_minor": usd_minor,
                "gbp_minor": gbp_minor,
                "arr_usd_minor": arr_usd_minor,
                "arr_gbp_minor": arr_gbp_minor,
                "subscriptions": subscriptions,
                "customers": customers,
                "trials": trials,
                "by_currency": by_currency,
            }
        )
        if source is not UNSET:
            field_dict["source"] = source
        if label is not UNSET:
            field_dict["label"] = label
        if lines is not UNSET:
            field_dict["lines"] = lines
        if items is not UNSET:
            field_dict["items"] = items

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_mrr_breakdown_node_by_currency_item import AdminMrrBreakdownNodeByCurrencyItem  # noqa: PLC0415
        from ..models.admin_mrr_trials import AdminMrrTrials  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        def _parse_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        usd_minor = _parse_usd_minor(d.pop("usd_minor"))

        def _parse_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gbp_minor = _parse_gbp_minor(d.pop("gbp_minor"))

        def _parse_arr_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        arr_usd_minor = _parse_arr_usd_minor(d.pop("arr_usd_minor"))

        def _parse_arr_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        arr_gbp_minor = _parse_arr_gbp_minor(d.pop("arr_gbp_minor"))

        subscriptions = d.pop("subscriptions")

        customers = d.pop("customers")

        trials = AdminMrrTrials.from_dict(d.pop("trials"))

        by_currency = []
        _by_currency = d.pop("by_currency")
        for by_currency_item_data in _by_currency:
            by_currency_item = AdminMrrBreakdownNodeByCurrencyItem.from_dict(by_currency_item_data)

            by_currency.append(by_currency_item)

        _source = d.pop("source", UNSET)
        source: AdminMrrBreakdownNodeSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = AdminMrrBreakdownNodeSource(_source)

        label = d.pop("label", UNSET)

        _lines = d.pop("lines", UNSET)
        lines: list[AdminMrrBreakdownNode] | Unset = UNSET
        if _lines is not UNSET:
            lines = []
            for lines_item_data in _lines:
                lines_item = AdminMrrBreakdownNode.from_dict(lines_item_data)

                lines.append(lines_item)

        _items = d.pop("items", UNSET)
        items: list[AdminMrrBreakdownNode] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = AdminMrrBreakdownNode.from_dict(items_item_data)

                items.append(items_item)

        admin_mrr_breakdown_node = cls(
            key=key,
            usd_minor=usd_minor,
            gbp_minor=gbp_minor,
            arr_usd_minor=arr_usd_minor,
            arr_gbp_minor=arr_gbp_minor,
            subscriptions=subscriptions,
            customers=customers,
            trials=trials,
            by_currency=by_currency,
            source=source,
            label=label,
            lines=lines,
            items=items,
        )

        admin_mrr_breakdown_node.additional_properties = d
        return admin_mrr_breakdown_node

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
