from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_frame_compare import AdsAnalyticsFrameCompare
from ..models.ads_analytics_frame_grain import AdsAnalyticsFrameGrain
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_analytics_fx import AdsAnalyticsFx
    from ..models.ads_analytics_impact_before_after import AdsAnalyticsImpactBeforeAfter
    from ..models.ads_analytics_impact_changes import AdsAnalyticsImpactChanges
    from ..models.ads_analytics_impact_effect import AdsAnalyticsImpactEffect
    from ..models.ads_analytics_impact_fraud import AdsAnalyticsImpactFraud
    from ..models.ads_analytics_impact_hours_saved import AdsAnalyticsImpactHoursSaved
    from ..models.ads_analytics_impact_recovered import AdsAnalyticsImpactRecovered
    from ..models.ads_analytics_impact_refunds import AdsAnalyticsImpactRefunds
    from ..models.ads_analytics_impact_waste import AdsAnalyticsImpactWaste


T = TypeVar("T", bound="AdsAnalyticsImpact")


@_attrs_define
class AdsAnalyticsImpact:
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
        money_saved_micros (int): Waste blocked plus fraud blocked plus refunds won (measured).
        waste (AdsAnalyticsImpactWaste):
        fraud (AdsAnalyticsImpactFraud):
        refunds (AdsAnalyticsImpactRefunds):
        recovered (AdsAnalyticsImpactRecovered):
        changes (AdsAnalyticsImpactChanges):
        hours_saved (AdsAnalyticsImpactHoursSaved):
        effect (AdsAnalyticsImpactEffect):
        before_after (AdsAnalyticsImpactBeforeAfter):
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
    money_saved_micros: int
    waste: AdsAnalyticsImpactWaste
    fraud: AdsAnalyticsImpactFraud
    refunds: AdsAnalyticsImpactRefunds
    recovered: AdsAnalyticsImpactRecovered
    changes: AdsAnalyticsImpactChanges
    hours_saved: AdsAnalyticsImpactHoursSaved
    effect: AdsAnalyticsImpactEffect
    before_after: AdsAnalyticsImpactBeforeAfter
    unreported_networks: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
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

        money_saved_micros = self.money_saved_micros

        waste = self.waste.to_dict()

        fraud = self.fraud.to_dict()

        refunds = self.refunds.to_dict()

        recovered = self.recovered.to_dict()

        changes = self.changes.to_dict()

        hours_saved = self.hours_saved.to_dict()

        effect = self.effect.to_dict()

        before_after = self.before_after.to_dict()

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
                "money_saved_micros": money_saved_micros,
                "waste": waste,
                "fraud": fraud,
                "refunds": refunds,
                "recovered": recovered,
                "changes": changes,
                "hours_saved": hours_saved,
                "effect": effect,
                "before_after": before_after,
            }
        )
        if unreported_networks is not UNSET:
            field_dict["unreported_networks"] = unreported_networks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_fx import AdsAnalyticsFx  # noqa: PLC0415
        from ..models.ads_analytics_impact_before_after import AdsAnalyticsImpactBeforeAfter  # noqa: PLC0415
        from ..models.ads_analytics_impact_changes import AdsAnalyticsImpactChanges  # noqa: PLC0415
        from ..models.ads_analytics_impact_effect import AdsAnalyticsImpactEffect  # noqa: PLC0415
        from ..models.ads_analytics_impact_fraud import AdsAnalyticsImpactFraud  # noqa: PLC0415
        from ..models.ads_analytics_impact_hours_saved import AdsAnalyticsImpactHoursSaved  # noqa: PLC0415
        from ..models.ads_analytics_impact_recovered import AdsAnalyticsImpactRecovered  # noqa: PLC0415
        from ..models.ads_analytics_impact_refunds import AdsAnalyticsImpactRefunds  # noqa: PLC0415
        from ..models.ads_analytics_impact_waste import AdsAnalyticsImpactWaste  # noqa: PLC0415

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

        money_saved_micros = d.pop("money_saved_micros")

        waste = AdsAnalyticsImpactWaste.from_dict(d.pop("waste"))

        fraud = AdsAnalyticsImpactFraud.from_dict(d.pop("fraud"))

        refunds = AdsAnalyticsImpactRefunds.from_dict(d.pop("refunds"))

        recovered = AdsAnalyticsImpactRecovered.from_dict(d.pop("recovered"))

        changes = AdsAnalyticsImpactChanges.from_dict(d.pop("changes"))

        hours_saved = AdsAnalyticsImpactHoursSaved.from_dict(d.pop("hours_saved"))

        effect = AdsAnalyticsImpactEffect.from_dict(d.pop("effect"))

        before_after = AdsAnalyticsImpactBeforeAfter.from_dict(d.pop("before_after"))

        unreported_networks = cast(list[str], d.pop("unreported_networks", UNSET))

        ads_analytics_impact = cls(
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
            money_saved_micros=money_saved_micros,
            waste=waste,
            fraud=fraud,
            refunds=refunds,
            recovered=recovered,
            changes=changes,
            hours_saved=hours_saved,
            effect=effect,
            before_after=before_after,
            unreported_networks=unreported_networks,
        )

        ads_analytics_impact.additional_properties = d
        return ads_analytics_impact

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
