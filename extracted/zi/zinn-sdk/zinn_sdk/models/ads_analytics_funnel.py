from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_frame_compare import AdsAnalyticsFrameCompare
from ..models.ads_analytics_frame_grain import AdsAnalyticsFrameGrain
from ..models.ads_analytics_funnel_not_split_by_item import AdsAnalyticsFunnelNotSplitByItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_analytics_funnel_step import AdsAnalyticsFunnelStep
    from ..models.ads_analytics_fx import AdsAnalyticsFx
    from ..models.ads_analytics_truth import AdsAnalyticsTruth


T = TypeVar("T", bound="AdsAnalyticsFunnel")


@_attrs_define
class AdsAnalyticsFunnel:
    """
    Attributes:
        first_day (datetime.date):
        last_day (datetime.date):
        range_ (str):
        compare (AdsAnalyticsFrameCompare):
        compare_first_day (datetime.date | None):
        compare_last_day (datetime.date | None):
        grain (AdsAnalyticsFrameGrain):
        currency (str):
        fx (list[AdsAnalyticsFx]):
        unconverted (list[str]): Currencies left out of the blended figures for want of a stored rate; `???` stands for
            accounts whose currency is not known.
        accounts (int):
        attributable (bool): `false` when a filter the customer's own outcomes cannot follow is set (they carry no
            campaign, country, device or product/site).
        not_split_by (list[AdsAnalyticsFunnelNotSplitByItem]):
        steps (list[AdsAnalyticsFunnelStep]):
        paid_value_micros (int | None):
        network_value_micros (int):
        truth (AdsAnalyticsTruth | None):
        unreported_networks (list[str] | Unset): za-283: networks in scope whose figures are NOT in this read because
            the network does not report the level it reads (a country board or filter reads country figures; X reports no
            country). Shown as a note, never as zero. Absent on a read cached before za-283's device car.
    """

    first_day: datetime.date
    last_day: datetime.date
    range_: str
    compare: AdsAnalyticsFrameCompare
    compare_first_day: datetime.date | None
    compare_last_day: datetime.date | None
    grain: AdsAnalyticsFrameGrain
    currency: str
    fx: list[AdsAnalyticsFx]
    unconverted: list[str]
    accounts: int
    attributable: bool
    not_split_by: list[AdsAnalyticsFunnelNotSplitByItem]
    steps: list[AdsAnalyticsFunnelStep]
    paid_value_micros: int | None
    network_value_micros: int
    truth: AdsAnalyticsTruth | None
    unreported_networks: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_analytics_truth import AdsAnalyticsTruth  # noqa: PLC0415

        first_day = self.first_day.isoformat()

        last_day = self.last_day.isoformat()

        range_ = self.range_

        compare = self.compare.value

        compare_first_day: None | str
        if isinstance(self.compare_first_day, datetime.date):
            compare_first_day = self.compare_first_day.isoformat()
        else:
            compare_first_day = self.compare_first_day

        compare_last_day: None | str
        if isinstance(self.compare_last_day, datetime.date):
            compare_last_day = self.compare_last_day.isoformat()
        else:
            compare_last_day = self.compare_last_day

        grain = self.grain.value

        currency = self.currency

        fx = []
        for fx_item_data in self.fx:
            fx_item = fx_item_data.to_dict()
            fx.append(fx_item)

        unconverted = self.unconverted

        accounts = self.accounts

        attributable = self.attributable

        not_split_by = []
        for not_split_by_item_data in self.not_split_by:
            not_split_by_item = not_split_by_item_data.value
            not_split_by.append(not_split_by_item)

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        paid_value_micros: int | None
        paid_value_micros = self.paid_value_micros

        network_value_micros = self.network_value_micros

        truth: dict[str, Any] | None
        if isinstance(self.truth, AdsAnalyticsTruth):
            truth = self.truth.to_dict()
        else:
            truth = self.truth

        unreported_networks: list[str] | Unset = UNSET
        if not isinstance(self.unreported_networks, Unset):
            unreported_networks = self.unreported_networks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "first_day": first_day,
                "last_day": last_day,
                "range": range_,
                "compare": compare,
                "compare_first_day": compare_first_day,
                "compare_last_day": compare_last_day,
                "grain": grain,
                "currency": currency,
                "fx": fx,
                "unconverted": unconverted,
                "accounts": accounts,
                "attributable": attributable,
                "not_split_by": not_split_by,
                "steps": steps,
                "paid_value_micros": paid_value_micros,
                "network_value_micros": network_value_micros,
                "truth": truth,
            }
        )
        if unreported_networks is not UNSET:
            field_dict["unreported_networks"] = unreported_networks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_funnel_step import AdsAnalyticsFunnelStep  # noqa: PLC0415
        from ..models.ads_analytics_fx import AdsAnalyticsFx  # noqa: PLC0415
        from ..models.ads_analytics_truth import AdsAnalyticsTruth  # noqa: PLC0415

        d = dict(src_dict)
        first_day = datetime.date.fromisoformat(d.pop("first_day"))

        last_day = datetime.date.fromisoformat(d.pop("last_day"))

        range_ = d.pop("range")

        compare = AdsAnalyticsFrameCompare(d.pop("compare"))

        def _parse_compare_first_day(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                compare_first_day_type_0 = datetime.date.fromisoformat(data)

                return compare_first_day_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        compare_first_day = _parse_compare_first_day(d.pop("compare_first_day"))

        def _parse_compare_last_day(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                compare_last_day_type_0 = datetime.date.fromisoformat(data)

                return compare_last_day_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        compare_last_day = _parse_compare_last_day(d.pop("compare_last_day"))

        grain = AdsAnalyticsFrameGrain(d.pop("grain"))

        currency = d.pop("currency")

        fx = []
        _fx = d.pop("fx")
        for fx_item_data in _fx:
            fx_item = AdsAnalyticsFx.from_dict(fx_item_data)

            fx.append(fx_item)

        unconverted = cast(list[str], d.pop("unconverted"))

        accounts = d.pop("accounts")

        attributable = d.pop("attributable")

        not_split_by = []
        _not_split_by = d.pop("not_split_by")
        for not_split_by_item_data in _not_split_by:
            not_split_by_item = AdsAnalyticsFunnelNotSplitByItem(not_split_by_item_data)

            not_split_by.append(not_split_by_item)

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = AdsAnalyticsFunnelStep.from_dict(steps_item_data)

            steps.append(steps_item)

        def _parse_paid_value_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        paid_value_micros = _parse_paid_value_micros(d.pop("paid_value_micros"))

        network_value_micros = d.pop("network_value_micros")

        def _parse_truth(data: object) -> AdsAnalyticsTruth | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                truth_type_1 = AdsAnalyticsTruth.from_dict(data)

                return truth_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAnalyticsTruth | None, data)

        truth = _parse_truth(d.pop("truth"))

        unreported_networks = cast(list[str], d.pop("unreported_networks", UNSET))

        ads_analytics_funnel = cls(
            first_day=first_day,
            last_day=last_day,
            range_=range_,
            compare=compare,
            compare_first_day=compare_first_day,
            compare_last_day=compare_last_day,
            grain=grain,
            currency=currency,
            fx=fx,
            unconverted=unconverted,
            accounts=accounts,
            attributable=attributable,
            not_split_by=not_split_by,
            steps=steps,
            paid_value_micros=paid_value_micros,
            network_value_micros=network_value_micros,
            truth=truth,
            unreported_networks=unreported_networks,
        )

        ads_analytics_funnel.additional_properties = d
        return ads_analytics_funnel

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
