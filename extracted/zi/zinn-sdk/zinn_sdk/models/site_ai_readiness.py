from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_readiness_report import AiReadinessReport
    from ..models.site_ai_readiness_history_item import SiteAiReadinessHistoryItem


T = TypeVar("T", bound="SiteAiReadiness")


@_attrs_define
class SiteAiReadiness:
    """
    Attributes:
        url (str): The address the checker measures (the site's primary domain).
        latest (AiReadinessReport | None): The latest stored report, or null before the first run.
        measured_at (datetime.datetime | None):
        history (list[SiteAiReadinessHistoryItem]):
    """

    url: str
    latest: AiReadinessReport | None
    measured_at: datetime.datetime | None
    history: list[SiteAiReadinessHistoryItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ai_readiness_report import AiReadinessReport  # noqa: PLC0415

        url = self.url

        latest: dict[str, Any] | None
        if isinstance(self.latest, AiReadinessReport):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "latest": latest,
                "measured_at": measured_at,
                "history": history,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_readiness_report import AiReadinessReport  # noqa: PLC0415
        from ..models.site_ai_readiness_history_item import SiteAiReadinessHistoryItem  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

        def _parse_latest(data: object) -> AiReadinessReport | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_1 = AiReadinessReport.from_dict(data)

                return latest_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AiReadinessReport | None, data)

        latest = _parse_latest(d.pop("latest"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = SiteAiReadinessHistoryItem.from_dict(history_item_data)

            history.append(history_item)

        site_ai_readiness = cls(
            url=url,
            latest=latest,
            measured_at=measured_at,
            history=history,
        )

        site_ai_readiness.additional_properties = d
        return site_ai_readiness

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
