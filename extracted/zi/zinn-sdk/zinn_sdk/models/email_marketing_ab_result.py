from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_ab_result_metric import EmailMarketingAbResultMetric
from ..models.email_marketing_ab_result_winner import EmailMarketingAbResultWinner

if TYPE_CHECKING:
    from ..models.email_marketing_ab_variant import EmailMarketingAbVariant


T = TypeVar("T", bound="EmailMarketingAbResult")


@_attrs_define
class EmailMarketingAbResult:
    """
    Attributes:
        metric (EmailMarketingAbResultMetric):
        winner (EmailMarketingAbResultWinner):
        decided_at (datetime.datetime | None):
        a (EmailMarketingAbVariant):
        b (EmailMarketingAbVariant):
    """

    metric: EmailMarketingAbResultMetric
    winner: EmailMarketingAbResultWinner
    decided_at: datetime.datetime | None
    a: EmailMarketingAbVariant
    b: EmailMarketingAbVariant
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        metric = self.metric.value

        winner = self.winner.value

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        a = self.a.to_dict()

        b = self.b.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "metric": metric,
                "winner": winner,
                "decided_at": decided_at,
                "a": a,
                "b": b,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_ab_variant import EmailMarketingAbVariant  # noqa: PLC0415

        d = dict(src_dict)
        metric = EmailMarketingAbResultMetric(d.pop("metric"))

        winner = EmailMarketingAbResultWinner(d.pop("winner"))

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        a = EmailMarketingAbVariant.from_dict(d.pop("a"))

        b = EmailMarketingAbVariant.from_dict(d.pop("b"))

        email_marketing_ab_result = cls(
            metric=metric,
            winner=winner,
            decided_at=decided_at,
            a=a,
            b=b,
        )

        email_marketing_ab_result.additional_properties = d
        return email_marketing_ab_result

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
