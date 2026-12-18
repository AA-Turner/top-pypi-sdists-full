from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_truth_gap_verdict import AdsAnalyticsTruthGapVerdict

if TYPE_CHECKING:
    from ..models.ads_analytics_truth_account import AdsAnalyticsTruthAccount
    from ..models.ads_analytics_truth_by_kind_item import AdsAnalyticsTruthByKindItem


T = TypeVar("T", bound="AdsAnalyticsTruth")


@_attrs_define
class AdsAnalyticsTruth:
    """
    Attributes:
        tracked_accounts (int):
        untracked_accounts (int): Accounts that have never sent a first-party outcome; left out of the comparison (they
            have no truth, which is not zero).
        untracked_active_accounts (int): Of those, the ones with figures in the period.
        network_conversions_milli (int): BIDDABLE: the tracked accounts' conversions on the goals that count for bidding
            (every primary action). A sale on any other goal is still RECORDED by the network and is not in this figure; the
            dashboard labels it 'what the networks' bidding can see'.
        measured_conversions (int): Outcomes the customer's own source recorded on the tracked accounts, of the kinds
            each account's tracking settings compare, each ONCE per organisation (the same order recorded on two ad accounts
            is one).
        measured_conversions_per_account (int): The per-account recorded counts summed: what the networks were each
            sent. `gap_bp` and `gap_verdict` compare THIS with the networks' summed claims.
        recorded_on_several_accounts (int): How many more the per-account sum is than the once-per-organisation count.
        gap_bp (int | None):
        gap_verdict (AdsAnalyticsTruthGapVerdict): The gap in words by the daily tracking-truth check's thresholds:
            `missed` = the networks counted fewer than happened, `overcounted` = more.
        gap_limit_bp (int): The gap within which the counts match (the daily check's threshold).
        min_conversions (int): The fewest recorded conversions a gap is judged on.
        network_value_micros (int):
        measured_value_micros (int): The recorded outcomes' value net of partial refunds, each outcome once per
            organisation; refunded-in-full outcomes add no value.
        by_kind (list[AdsAnalyticsTruthByKindItem]):
        accounts (list[AdsAnalyticsTruthAccount]): The 20 accounts with the largest gap; `tracked_accounts` is the full
            count.
        settling_from (datetime.date | None): The first day still settling at the network (an upload lands hours later)
            when the period reaches it.
    """

    tracked_accounts: int
    untracked_accounts: int
    untracked_active_accounts: int
    network_conversions_milli: int
    measured_conversions: int
    measured_conversions_per_account: int
    recorded_on_several_accounts: int
    gap_bp: int | None
    gap_verdict: AdsAnalyticsTruthGapVerdict
    gap_limit_bp: int
    min_conversions: int
    network_value_micros: int
    measured_value_micros: int
    by_kind: list[AdsAnalyticsTruthByKindItem]
    accounts: list[AdsAnalyticsTruthAccount]
    settling_from: datetime.date | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tracked_accounts = self.tracked_accounts

        untracked_accounts = self.untracked_accounts

        untracked_active_accounts = self.untracked_active_accounts

        network_conversions_milli = self.network_conversions_milli

        measured_conversions = self.measured_conversions

        measured_conversions_per_account = self.measured_conversions_per_account

        recorded_on_several_accounts = self.recorded_on_several_accounts

        gap_bp: int | None
        gap_bp = self.gap_bp

        gap_verdict = self.gap_verdict.value

        gap_limit_bp = self.gap_limit_bp

        min_conversions = self.min_conversions

        network_value_micros = self.network_value_micros

        measured_value_micros = self.measured_value_micros

        by_kind = []
        for by_kind_item_data in self.by_kind:
            by_kind_item = by_kind_item_data.to_dict()
            by_kind.append(by_kind_item)

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)

        settling_from: None | str
        if isinstance(self.settling_from, datetime.date):
            settling_from = self.settling_from.isoformat()
        else:
            settling_from = self.settling_from

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tracked_accounts": tracked_accounts,
                "untracked_accounts": untracked_accounts,
                "untracked_active_accounts": untracked_active_accounts,
                "network_conversions_milli": network_conversions_milli,
                "measured_conversions": measured_conversions,
                "measured_conversions_per_account": measured_conversions_per_account,
                "recorded_on_several_accounts": recorded_on_several_accounts,
                "gap_bp": gap_bp,
                "gap_verdict": gap_verdict,
                "gap_limit_bp": gap_limit_bp,
                "min_conversions": min_conversions,
                "network_value_micros": network_value_micros,
                "measured_value_micros": measured_value_micros,
                "by_kind": by_kind,
                "accounts": accounts,
                "settling_from": settling_from,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_truth_account import AdsAnalyticsTruthAccount  # noqa: PLC0415
        from ..models.ads_analytics_truth_by_kind_item import AdsAnalyticsTruthByKindItem  # noqa: PLC0415

        d = dict(src_dict)
        tracked_accounts = d.pop("tracked_accounts")

        untracked_accounts = d.pop("untracked_accounts")

        untracked_active_accounts = d.pop("untracked_active_accounts")

        network_conversions_milli = d.pop("network_conversions_milli")

        measured_conversions = d.pop("measured_conversions")

        measured_conversions_per_account = d.pop("measured_conversions_per_account")

        recorded_on_several_accounts = d.pop("recorded_on_several_accounts")

        def _parse_gap_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gap_bp = _parse_gap_bp(d.pop("gap_bp"))

        gap_verdict = AdsAnalyticsTruthGapVerdict(d.pop("gap_verdict"))

        gap_limit_bp = d.pop("gap_limit_bp")

        min_conversions = d.pop("min_conversions")

        network_value_micros = d.pop("network_value_micros")

        measured_value_micros = d.pop("measured_value_micros")

        by_kind = []
        _by_kind = d.pop("by_kind")
        for by_kind_item_data in _by_kind:
            by_kind_item = AdsAnalyticsTruthByKindItem.from_dict(by_kind_item_data)

            by_kind.append(by_kind_item)

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in _accounts:
            accounts_item = AdsAnalyticsTruthAccount.from_dict(accounts_item_data)

            accounts.append(accounts_item)

        def _parse_settling_from(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                settling_from_type_0 = datetime.date.fromisoformat(data)

                return settling_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        settling_from = _parse_settling_from(d.pop("settling_from"))

        ads_analytics_truth = cls(
            tracked_accounts=tracked_accounts,
            untracked_accounts=untracked_accounts,
            untracked_active_accounts=untracked_active_accounts,
            network_conversions_milli=network_conversions_milli,
            measured_conversions=measured_conversions,
            measured_conversions_per_account=measured_conversions_per_account,
            recorded_on_several_accounts=recorded_on_several_accounts,
            gap_bp=gap_bp,
            gap_verdict=gap_verdict,
            gap_limit_bp=gap_limit_bp,
            min_conversions=min_conversions,
            network_value_micros=network_value_micros,
            measured_value_micros=measured_value_micros,
            by_kind=by_kind,
            accounts=accounts,
            settling_from=settling_from,
        )

        ads_analytics_truth.additional_properties = d
        return ads_analytics_truth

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
