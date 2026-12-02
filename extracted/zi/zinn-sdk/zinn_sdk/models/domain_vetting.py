from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_vet_summary import DomainVetSummary
    from ..models.domain_vetting_ledger_item import DomainVettingLedgerItem
    from ..models.domain_vetting_packs_item import DomainVettingPacksItem


T = TypeVar("T", bound="DomainVetting")


@_attrs_define
class DomainVetting:
    """
    Attributes:
        credits_ (int):
        unlimited (bool):
        packs (list[DomainVettingPacksItem]):
        markets (list[int]):
        reuse_days (int):
        reports (list[DomainVetSummary]):
        ledger (list[DomainVettingLedgerItem]):
    """

    credits_: int
    unlimited: bool
    packs: list[DomainVettingPacksItem]
    markets: list[int]
    reuse_days: int
    reports: list[DomainVetSummary]
    ledger: list[DomainVettingLedgerItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        credits_ = self.credits_

        unlimited = self.unlimited

        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        markets = self.markets

        reuse_days = self.reuse_days

        reports = []
        for reports_item_data in self.reports:
            reports_item = reports_item_data.to_dict()
            reports.append(reports_item)

        ledger = []
        for ledger_item_data in self.ledger:
            ledger_item = ledger_item_data.to_dict()
            ledger.append(ledger_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "credits": credits_,
                "unlimited": unlimited,
                "packs": packs,
                "markets": markets,
                "reuse_days": reuse_days,
                "reports": reports,
                "ledger": ledger,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_vet_summary import DomainVetSummary  # noqa: PLC0415
        from ..models.domain_vetting_ledger_item import DomainVettingLedgerItem  # noqa: PLC0415
        from ..models.domain_vetting_packs_item import DomainVettingPacksItem  # noqa: PLC0415

        d = dict(src_dict)
        credits_ = d.pop("credits")

        unlimited = d.pop("unlimited")

        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = DomainVettingPacksItem.from_dict(packs_item_data)

            packs.append(packs_item)

        markets = cast(list[int], d.pop("markets"))

        reuse_days = d.pop("reuse_days")

        reports = []
        _reports = d.pop("reports")
        for reports_item_data in _reports:
            reports_item = DomainVetSummary.from_dict(reports_item_data)

            reports.append(reports_item)

        ledger = []
        _ledger = d.pop("ledger")
        for ledger_item_data in _ledger:
            ledger_item = DomainVettingLedgerItem.from_dict(ledger_item_data)

            ledger.append(ledger_item)

        domain_vetting = cls(
            credits_=credits_,
            unlimited=unlimited,
            packs=packs,
            markets=markets,
            reuse_days=reuse_days,
            reports=reports,
            ledger=ledger,
        )

        domain_vetting.additional_properties = d
        return domain_vetting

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
