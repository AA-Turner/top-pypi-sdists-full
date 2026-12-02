from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_check_status import AdsTrackingCheckStatus

if TYPE_CHECKING:
    from ..models.ads_tracking_check_by_action import AdsTrackingCheckByAction
    from ..models.ads_tracking_check_by_kind import AdsTrackingCheckByKind
    from ..models.ads_tracking_check_by_provider_item import AdsTrackingCheckByProviderItem
    from ..models.ads_tracking_check_diagnoses_item import AdsTrackingCheckDiagnosesItem
    from ..models.ads_tracking_check_recovery import AdsTrackingCheckRecovery
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsTrackingCheck")


@_attrs_define
class AdsTrackingCheck:
    """
    Attributes:
        day (datetime.date):
        window_start (datetime.date):
        window_end (datetime.date):
        status (AdsTrackingCheckStatus):
        holds_autopilot (bool):
        real (int):
        credited (int | None):
        recovered (int):
        credited_after (int | None):
        gap_pct (int | None): Negative = the network over-counts.
        by_kind (AdsTrackingCheckByKind):
        by_action (AdsTrackingCheckByAction): What the network credited per compared action. On ChatGPT Ads (za-320)
            with no action chosen the one key is `all_goals` (every goal conversion of the account); otherwise the keys are
            the chosen conversion event setting ids.
        by_provider (list[AdsTrackingCheckByProviderItem]): za-124: the real outcomes per checkout provider (stripe,
            paddle, freemius) or other source (store, plugin, crm, events, ledger), largest first, and how many of them the
            network can match (its click id or a hashed e-mail). The network credits per conversion action, never per
            provider, so `lost` is the provider's own gap: real outcomes no tag and no upload can be credited for. Rows sum
            to `real`.
        diagnoses (list[AdsTrackingCheckDiagnosesItem]): The fix assistant's findings, filtered by the network's
            registry row on read (ZA320-FU3): no upload finding (noUploadAction, uploadActionNotPrimary,
            uploadRequestRejected, uploadResponseUnreadable) on a network that takes no conversion upload (ChatGPT Ads), no
            click-id finding (lostClickIds, checkoutRoundTrip, providerGap) and an empty `by_provider` on a network none of
            whose click ids an outcome stores. `lostClickIds` figures carry `clickIds`, that network's own click ids.
        recovery (AdsTrackingCheckRecovery): The recovery run's counts. `confirm` is Google's verdict (Data Manager
            request status, TENANT-DM-STATUS) on requests it accepted earlier: `refused` rows Google refused after accepting
            the request (never an undecided or refunded row), `again` the ones of those sent again later (a refused request
            goes again whole, then split once in two, each try waiting longer), `partial` requests Google recorded only in
            part, `undecided` rows Google gave no verdict on within 3 days (sent again), `refunded` rows refunded while
            awaiting and never recorded, `unreadable` requests whose status could not be read this run (asked again after a
            back-off).
        failure (None | VendorFailure):
        checked_at (datetime.datetime):
    """

    day: datetime.date
    window_start: datetime.date
    window_end: datetime.date
    status: AdsTrackingCheckStatus
    holds_autopilot: bool
    real: int
    credited: int | None
    recovered: int
    credited_after: int | None
    gap_pct: int | None
    by_kind: AdsTrackingCheckByKind
    by_action: AdsTrackingCheckByAction
    by_provider: list[AdsTrackingCheckByProviderItem]
    diagnoses: list[AdsTrackingCheckDiagnosesItem]
    recovery: AdsTrackingCheckRecovery
    failure: None | VendorFailure
    checked_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        day = self.day.isoformat()

        window_start = self.window_start.isoformat()

        window_end = self.window_end.isoformat()

        status = self.status.value

        holds_autopilot = self.holds_autopilot

        real = self.real

        credited: int | None
        credited = self.credited

        recovered = self.recovered

        credited_after: int | None
        credited_after = self.credited_after

        gap_pct: int | None
        gap_pct = self.gap_pct

        by_kind = self.by_kind.to_dict()

        by_action = self.by_action.to_dict()

        by_provider = []
        for by_provider_item_data in self.by_provider:
            by_provider_item = by_provider_item_data.to_dict()
            by_provider.append(by_provider_item)

        diagnoses = []
        for diagnoses_item_data in self.diagnoses:
            diagnoses_item = diagnoses_item_data.to_dict()
            diagnoses.append(diagnoses_item)

        recovery = self.recovery.to_dict()

        failure: dict[str, Any] | None
        if isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "window_start": window_start,
                "window_end": window_end,
                "status": status,
                "holds_autopilot": holds_autopilot,
                "real": real,
                "credited": credited,
                "recovered": recovered,
                "credited_after": credited_after,
                "gap_pct": gap_pct,
                "by_kind": by_kind,
                "by_action": by_action,
                "by_provider": by_provider,
                "diagnoses": diagnoses,
                "recovery": recovery,
                "failure": failure,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_check_by_action import AdsTrackingCheckByAction  # noqa: PLC0415
        from ..models.ads_tracking_check_by_kind import AdsTrackingCheckByKind  # noqa: PLC0415
        from ..models.ads_tracking_check_by_provider_item import AdsTrackingCheckByProviderItem  # noqa: PLC0415
        from ..models.ads_tracking_check_diagnoses_item import AdsTrackingCheckDiagnosesItem  # noqa: PLC0415
        from ..models.ads_tracking_check_recovery import AdsTrackingCheckRecovery  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        window_start = datetime.date.fromisoformat(d.pop("window_start"))

        window_end = datetime.date.fromisoformat(d.pop("window_end"))

        status = AdsTrackingCheckStatus(d.pop("status"))

        holds_autopilot = d.pop("holds_autopilot")

        real = d.pop("real")

        def _parse_credited(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        credited = _parse_credited(d.pop("credited"))

        recovered = d.pop("recovered")

        def _parse_credited_after(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        credited_after = _parse_credited_after(d.pop("credited_after"))

        def _parse_gap_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gap_pct = _parse_gap_pct(d.pop("gap_pct"))

        by_kind = AdsTrackingCheckByKind.from_dict(d.pop("by_kind"))

        by_action = AdsTrackingCheckByAction.from_dict(d.pop("by_action"))

        by_provider = []
        _by_provider = d.pop("by_provider")
        for by_provider_item_data in _by_provider:
            by_provider_item = AdsTrackingCheckByProviderItem.from_dict(by_provider_item_data)

            by_provider.append(by_provider_item)

        diagnoses = []
        _diagnoses = d.pop("diagnoses")
        for diagnoses_item_data in _diagnoses:
            diagnoses_item = AdsTrackingCheckDiagnosesItem.from_dict(diagnoses_item_data)

            diagnoses.append(diagnoses_item)

        recovery = AdsTrackingCheckRecovery.from_dict(d.pop("recovery"))

        def _parse_failure(data: object) -> None | VendorFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_1 = VendorFailure.from_dict(data)

                return failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | VendorFailure, data)

        failure = _parse_failure(d.pop("failure"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        ads_tracking_check = cls(
            day=day,
            window_start=window_start,
            window_end=window_end,
            status=status,
            holds_autopilot=holds_autopilot,
            real=real,
            credited=credited,
            recovered=recovered,
            credited_after=credited_after,
            gap_pct=gap_pct,
            by_kind=by_kind,
            by_action=by_action,
            by_provider=by_provider,
            diagnoses=diagnoses,
            recovery=recovery,
            failure=failure,
            checked_at=checked_at,
        )

        ads_tracking_check.additional_properties = d
        return ads_tracking_check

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
