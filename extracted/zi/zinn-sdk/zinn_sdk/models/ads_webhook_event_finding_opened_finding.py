from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_webhook_event_finding_opened_finding_detail import AdsWebhookEventFindingOpenedFindingDetail


T = TypeVar("T", bound="AdsWebhookEventFindingOpenedFinding")


@_attrs_define
class AdsWebhookEventFindingOpenedFinding:
    """
    Attributes:
        id (UUID):
        kind (str): waste_term, good_term, poor_keyword, landing, pacing, ….
        key (str):
        status (str):
        detail (AdsWebhookEventFindingOpenedFindingDetail): The figures (campaign, cost in micros, clicks …), never
            sentences.
        first_seen_at (datetime.datetime | None):
        last_seen_at (datetime.datetime | None):
    """

    id: UUID
    kind: str
    key: str
    status: str
    detail: AdsWebhookEventFindingOpenedFindingDetail
    first_seen_at: datetime.datetime | None
    last_seen_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind

        key = self.key

        status = self.status

        detail = self.detail.to_dict()

        first_seen_at: None | str
        if isinstance(self.first_seen_at, datetime.datetime):
            first_seen_at = self.first_seen_at.isoformat()
        else:
            first_seen_at = self.first_seen_at

        last_seen_at: None | str
        if isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "key": key,
                "status": status,
                "detail": detail,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_webhook_event_finding_opened_finding_detail import AdsWebhookEventFindingOpenedFindingDetail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = d.pop("kind")

        key = d.pop("key")

        status = d.pop("status")

        detail = AdsWebhookEventFindingOpenedFindingDetail.from_dict(d.pop("detail"))

        def _parse_first_seen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        first_seen_at = _parse_first_seen_at(d.pop("first_seen_at"))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at"))

        ads_webhook_event_finding_opened_finding = cls(
            id=id,
            kind=kind,
            key=key,
            status=status,
            detail=detail,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
        )

        ads_webhook_event_finding_opened_finding.additional_properties = d
        return ads_webhook_event_finding_opened_finding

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
