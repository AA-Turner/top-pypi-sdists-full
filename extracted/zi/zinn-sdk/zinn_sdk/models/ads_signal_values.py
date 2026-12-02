from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_signal_value import AdsSignalValue


T = TypeVar("T", bound="AdsSignalValues")


@_attrs_define
class AdsSignalValues:
    """
    Attributes:
        connection_id (UUID):
        business_type (str):
        wait_days (int): Days a signal waits to pay before it counts in the rate.
        window_days (int):
        prior_weight (int): Pseudo-signals the business type's default counts as.
        change_pct (int): A value is re-sent only when it moved by more than this.
        signals (list[AdsSignalValue]):
    """

    connection_id: UUID
    business_type: str
    wait_days: int
    window_days: int
    prior_weight: int
    change_pct: int
    signals: list[AdsSignalValue]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        business_type = self.business_type

        wait_days = self.wait_days

        window_days = self.window_days

        prior_weight = self.prior_weight

        change_pct = self.change_pct

        signals = []
        for signals_item_data in self.signals:
            signals_item = signals_item_data.to_dict()
            signals.append(signals_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "business_type": business_type,
                "wait_days": wait_days,
                "window_days": window_days,
                "prior_weight": prior_weight,
                "change_pct": change_pct,
                "signals": signals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_signal_value import AdsSignalValue  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        business_type = d.pop("business_type")

        wait_days = d.pop("wait_days")

        window_days = d.pop("window_days")

        prior_weight = d.pop("prior_weight")

        change_pct = d.pop("change_pct")

        signals = []
        _signals = d.pop("signals")
        for signals_item_data in _signals:
            signals_item = AdsSignalValue.from_dict(signals_item_data)

            signals.append(signals_item)

        ads_signal_values = cls(
            connection_id=connection_id,
            business_type=business_type,
            wait_days=wait_days,
            window_days=window_days,
            prior_weight=prior_weight,
            change_pct=change_pct,
            signals=signals,
        )

        ads_signal_values.additional_properties = d
        return ads_signal_values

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
