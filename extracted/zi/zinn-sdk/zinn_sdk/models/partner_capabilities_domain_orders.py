from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_capabilities_domain_orders_statement import PartnerCapabilitiesDomainOrdersStatement
from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerCapabilitiesDomainOrders")


@_attrs_define
class PartnerCapabilitiesDomainOrders:
    """What domain orders accept for YOUR programme.

    Attributes:
        statement (PartnerCapabilitiesDomainOrdersStatement): What your monthly statement is. `internal`: your programme
            is the same company as Zinn Digital®, so the statement is an internal cost report only (the orders, their net
            cost and dispute credits, for reconciliation) - no invoice, no invoice number, no accounting post, no money
            moved. `invoice`: a draft invoice per currency, sent to you by staff.
        version (int):
        partner_settlement (bool): True when `settlement: partner` (on account) is switched on for you.
        dry_run_quote (bool):
        own_search_budget (bool): True when your programme has its own per-minute name budget on `POST
            /v1/domains/search` (its own pool), shown in `search_names_per_minute`.
        test_mode (bool): Test customers place orders that are cancelled at once and never billed.
        search_names_per_minute (int | None | Unset):
    """

    statement: PartnerCapabilitiesDomainOrdersStatement
    version: int
    partner_settlement: bool
    dry_run_quote: bool
    own_search_budget: bool
    test_mode: bool
    search_names_per_minute: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        statement = self.statement.value

        version = self.version

        partner_settlement = self.partner_settlement

        dry_run_quote = self.dry_run_quote

        own_search_budget = self.own_search_budget

        test_mode = self.test_mode

        search_names_per_minute: int | None | Unset
        if isinstance(self.search_names_per_minute, Unset):
            search_names_per_minute = UNSET
        else:
            search_names_per_minute = self.search_names_per_minute

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "statement": statement,
                "version": version,
                "partner_settlement": partner_settlement,
                "dry_run_quote": dry_run_quote,
                "own_search_budget": own_search_budget,
                "test_mode": test_mode,
            }
        )
        if search_names_per_minute is not UNSET:
            field_dict["search_names_per_minute"] = search_names_per_minute

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        statement = PartnerCapabilitiesDomainOrdersStatement(d.pop("statement"))

        version = d.pop("version")

        partner_settlement = d.pop("partner_settlement")

        dry_run_quote = d.pop("dry_run_quote")

        own_search_budget = d.pop("own_search_budget")

        test_mode = d.pop("test_mode")

        def _parse_search_names_per_minute(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        search_names_per_minute = _parse_search_names_per_minute(d.pop("search_names_per_minute", UNSET))

        partner_capabilities_domain_orders = cls(
            statement=statement,
            version=version,
            partner_settlement=partner_settlement,
            dry_run_quote=dry_run_quote,
            own_search_budget=own_search_budget,
            test_mode=test_mode,
            search_names_per_minute=search_names_per_minute,
        )

        partner_capabilities_domain_orders.additional_properties = d
        return partner_capabilities_domain_orders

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
