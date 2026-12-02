from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.content_campaign_run import ContentCampaignRun


T = TypeVar("T", bound="ContentCampaign")


@_attrs_define
class ContentCampaign:
    """
    Attributes:
        campaign_id (str):
        brief (str):
        total (int):
        pending (int):
        done (int):
        failed (int):
        paused (int):
        cancelled (int):
        site_count (int):
        runs (list[ContentCampaignRun]):
        next_at (datetime.datetime | None | Unset):
        last_at (datetime.datetime | None | Unset):
    """

    campaign_id: str
    brief: str
    total: int
    pending: int
    done: int
    failed: int
    paused: int
    cancelled: int
    site_count: int
    runs: list[ContentCampaignRun]
    next_at: datetime.datetime | None | Unset = UNSET
    last_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        brief = self.brief

        total = self.total

        pending = self.pending

        done = self.done

        failed = self.failed

        paused = self.paused

        cancelled = self.cancelled

        site_count = self.site_count

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        next_at: None | str | Unset
        if isinstance(self.next_at, Unset):
            next_at = UNSET
        elif isinstance(self.next_at, datetime.datetime):
            next_at = self.next_at.isoformat()
        else:
            next_at = self.next_at

        last_at: None | str | Unset
        if isinstance(self.last_at, Unset):
            last_at = UNSET
        elif isinstance(self.last_at, datetime.datetime):
            last_at = self.last_at.isoformat()
        else:
            last_at = self.last_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "brief": brief,
                "total": total,
                "pending": pending,
                "done": done,
                "failed": failed,
                "paused": paused,
                "cancelled": cancelled,
                "site_count": site_count,
                "runs": runs,
            }
        )
        if next_at is not UNSET:
            field_dict["next_at"] = next_at
        if last_at is not UNSET:
            field_dict["last_at"] = last_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.content_campaign_run import ContentCampaignRun  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        brief = d.pop("brief")

        total = d.pop("total")

        pending = d.pop("pending")

        done = d.pop("done")

        failed = d.pop("failed")

        paused = d.pop("paused")

        cancelled = d.pop("cancelled")

        site_count = d.pop("site_count")

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = ContentCampaignRun.from_dict(runs_item_data)

            runs.append(runs_item)

        def _parse_next_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_at = _parse_next_at(d.pop("next_at", UNSET))

        def _parse_last_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_at = _parse_last_at(d.pop("last_at", UNSET))

        content_campaign = cls(
            campaign_id=campaign_id,
            brief=brief,
            total=total,
            pending=pending,
            done=done,
            failed=failed,
            paused=paused,
            cancelled=cancelled,
            site_count=site_count,
            runs=runs,
            next_at=next_at,
            last_at=last_at,
        )

        content_campaign.additional_properties = d
        return content_campaign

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
