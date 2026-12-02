from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_add_on_ledger_row_applies_at import ComputeAddOnLedgerRowAppliesAt
from ..models.compute_add_on_ledger_row_cost_interval import ComputeAddOnLedgerRowCostInterval
from ..models.compute_add_on_ledger_row_kind import ComputeAddOnLedgerRowKind

if TYPE_CHECKING:
    from ..models.compute_add_on_ledger_row_margin_minor_item import ComputeAddOnLedgerRowMarginMinorItem
    from ..models.compute_add_on_ledger_row_prices_item import ComputeAddOnLedgerRowPricesItem


T = TypeVar("T", bound="ComputeAddOnLedgerRow")


@_attrs_define
class ComputeAddOnLedgerRow:
    """One add-on as an operator sees it. ⛔ Staff-only — carries `cost_minor`.

    Attributes:
        code (str):
        kind (ComputeAddOnLedgerRowKind):
        applies_at (ComputeAddOnLedgerRowAppliesAt):
        enabled (bool):
        vendor (str): Who we buy it from. Empty for a service we provide ourselves.
        vendor_product (str): The vendor's own SKU, sent verbatim — `CLS`, `PLSKVPS-PRO-M`.
        cost_minor (int | None): What the VENDOR charges us, monthly, in integer minor units. ⛔ `null` unknown, `0` no
            vendor invoice — see `cost_note`. Never rendered to a customer.
        cost_currency (str): Our PURCHASE currency, not the customer's.
        cost_interval (ComputeAddOnLedgerRowCostInterval):
        cost_note (str): What the cost covers and where the figure came from, with the date it was measured. ⭐ This is
            what makes a stale figure falsifiable rather than merely old.
        prices (list[ComputeAddOnLedgerRowPricesItem]):
        margin_minor (list[ComputeAddOnLedgerRowMarginMinorItem]): Sell price less cost, per currency. ⛔ `null` where
            the price currency differs from the cost currency: a margin across two currencies without an FX rate is a number
            with no meaning, and converting at today's rate would be the guess §2.8 forbids.
        active (int): How many machines currently hold it, across all organisations.
        deploy_target (str): Where it lands. `own_cloud` today — add-ons are sold on that range only.
    """

    code: str
    kind: ComputeAddOnLedgerRowKind
    applies_at: ComputeAddOnLedgerRowAppliesAt
    enabled: bool
    vendor: str
    vendor_product: str
    cost_minor: int | None
    cost_currency: str
    cost_interval: ComputeAddOnLedgerRowCostInterval
    cost_note: str
    prices: list[ComputeAddOnLedgerRowPricesItem]
    margin_minor: list[ComputeAddOnLedgerRowMarginMinorItem]
    active: int
    deploy_target: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        kind = self.kind.value

        applies_at = self.applies_at.value

        enabled = self.enabled

        vendor = self.vendor

        vendor_product = self.vendor_product

        cost_minor: int | None
        cost_minor = self.cost_minor

        cost_currency = self.cost_currency

        cost_interval = self.cost_interval.value

        cost_note = self.cost_note

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        margin_minor = []
        for margin_minor_item_data in self.margin_minor:
            margin_minor_item = margin_minor_item_data.to_dict()
            margin_minor.append(margin_minor_item)

        active = self.active

        deploy_target = self.deploy_target

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "kind": kind,
                "applies_at": applies_at,
                "enabled": enabled,
                "vendor": vendor,
                "vendor_product": vendor_product,
                "cost_minor": cost_minor,
                "cost_currency": cost_currency,
                "cost_interval": cost_interval,
                "cost_note": cost_note,
                "prices": prices,
                "margin_minor": margin_minor,
                "active": active,
                "deploy_target": deploy_target,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_add_on_ledger_row_margin_minor_item import ComputeAddOnLedgerRowMarginMinorItem  # noqa: PLC0415
        from ..models.compute_add_on_ledger_row_prices_item import ComputeAddOnLedgerRowPricesItem  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        kind = ComputeAddOnLedgerRowKind(d.pop("kind"))

        applies_at = ComputeAddOnLedgerRowAppliesAt(d.pop("applies_at"))

        enabled = d.pop("enabled")

        vendor = d.pop("vendor")

        vendor_product = d.pop("vendor_product")

        def _parse_cost_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cost_minor = _parse_cost_minor(d.pop("cost_minor"))

        cost_currency = d.pop("cost_currency")

        cost_interval = ComputeAddOnLedgerRowCostInterval(d.pop("cost_interval"))

        cost_note = d.pop("cost_note")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = ComputeAddOnLedgerRowPricesItem.from_dict(prices_item_data)

            prices.append(prices_item)

        margin_minor = []
        _margin_minor = d.pop("margin_minor")
        for margin_minor_item_data in _margin_minor:
            margin_minor_item = ComputeAddOnLedgerRowMarginMinorItem.from_dict(margin_minor_item_data)

            margin_minor.append(margin_minor_item)

        active = d.pop("active")

        deploy_target = d.pop("deploy_target")

        compute_add_on_ledger_row = cls(
            code=code,
            kind=kind,
            applies_at=applies_at,
            enabled=enabled,
            vendor=vendor,
            vendor_product=vendor_product,
            cost_minor=cost_minor,
            cost_currency=cost_currency,
            cost_interval=cost_interval,
            cost_note=cost_note,
            prices=prices,
            margin_minor=margin_minor,
            active=active,
            deploy_target=deploy_target,
        )

        return compute_add_on_ledger_row
