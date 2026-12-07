from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CancellationSurveyPreviewFreeMonth")


@_attrs_define
class CancellationSurveyPreviewFreeMonth:
    """
    Attributes:
        eligible (bool):
        until (datetime.datetime | None): The paid-until date after the free month, when eligible.
        reason_code (str): Why the offer does not apply (`NOTHING_TO_WAIVE`, `PERIODS_OWED`, `SUBSCRIPTION_ENDED`,
            `ALREADY_USED`: once per person and payer per product line, across every account they hold: the same login,
            e-mail, card or PayPal payer; each reseller client account is its own customer); empty when it does.
    """

    eligible: bool
    until: datetime.datetime | None
    reason_code: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        eligible = self.eligible

        until: None | str
        if isinstance(self.until, datetime.datetime):
            until = self.until.isoformat()
        else:
            until = self.until

        reason_code = self.reason_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "eligible": eligible,
                "until": until,
                "reason_code": reason_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        eligible = d.pop("eligible")

        def _parse_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                until_type_0 = datetime.datetime.fromisoformat(data)

                return until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        until = _parse_until(d.pop("until"))

        reason_code = d.pop("reason_code")

        cancellation_survey_preview_free_month = cls(
            eligible=eligible,
            until=until,
            reason_code=reason_code,
        )

        cancellation_survey_preview_free_month.additional_properties = d
        return cancellation_survey_preview_free_month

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
