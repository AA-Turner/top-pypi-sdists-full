from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetLeadStoreShareOutboundBoxesResponse200BoxesItemSignals")


@_attrs_define
class GetLeadStoreShareOutboundBoxesResponse200BoxesItemSignals:
    """
    Attributes:
        warmup_day (int | None):
        warmup_seen_7d (int):
        warmup_in_spam_7d (int):
        prospect_attempts_7d (int):
        prospect_hard_bounces_7d (int):
        spam_rate_ppm (int | None):
        spam_rate_day (datetime.date | None):
    """

    warmup_day: int | None
    warmup_seen_7d: int
    warmup_in_spam_7d: int
    prospect_attempts_7d: int
    prospect_hard_bounces_7d: int
    spam_rate_ppm: int | None
    spam_rate_day: datetime.date | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        warmup_day: int | None
        warmup_day = self.warmup_day

        warmup_seen_7d = self.warmup_seen_7d

        warmup_in_spam_7d = self.warmup_in_spam_7d

        prospect_attempts_7d = self.prospect_attempts_7d

        prospect_hard_bounces_7d = self.prospect_hard_bounces_7d

        spam_rate_ppm: int | None
        spam_rate_ppm = self.spam_rate_ppm

        spam_rate_day: None | str
        if isinstance(self.spam_rate_day, datetime.date):
            spam_rate_day = self.spam_rate_day.isoformat()
        else:
            spam_rate_day = self.spam_rate_day

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "warmup_day": warmup_day,
                "warmup_seen_7d": warmup_seen_7d,
                "warmup_in_spam_7d": warmup_in_spam_7d,
                "prospect_attempts_7d": prospect_attempts_7d,
                "prospect_hard_bounces_7d": prospect_hard_bounces_7d,
                "spam_rate_ppm": spam_rate_ppm,
                "spam_rate_day": spam_rate_day,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_warmup_day(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        warmup_day = _parse_warmup_day(d.pop("warmup_day"))

        warmup_seen_7d = d.pop("warmup_seen_7d")

        warmup_in_spam_7d = d.pop("warmup_in_spam_7d")

        prospect_attempts_7d = d.pop("prospect_attempts_7d")

        prospect_hard_bounces_7d = d.pop("prospect_hard_bounces_7d")

        def _parse_spam_rate_ppm(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        spam_rate_ppm = _parse_spam_rate_ppm(d.pop("spam_rate_ppm"))

        def _parse_spam_rate_day(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                spam_rate_day_type_0 = datetime.date.fromisoformat(data)

                return spam_rate_day_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        spam_rate_day = _parse_spam_rate_day(d.pop("spam_rate_day"))

        get_lead_store_share_outbound_boxes_response_200_boxes_item_signals = cls(
            warmup_day=warmup_day,
            warmup_seen_7d=warmup_seen_7d,
            warmup_in_spam_7d=warmup_in_spam_7d,
            prospect_attempts_7d=prospect_attempts_7d,
            prospect_hard_bounces_7d=prospect_hard_bounces_7d,
            spam_rate_ppm=spam_rate_ppm,
            spam_rate_day=spam_rate_day,
        )

        get_lead_store_share_outbound_boxes_response_200_boxes_item_signals.additional_properties = d
        return get_lead_store_share_outbound_boxes_response_200_boxes_item_signals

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
