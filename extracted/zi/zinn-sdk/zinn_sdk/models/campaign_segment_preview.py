from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_segment_preview_scope import CampaignSegmentPreviewScope
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_segment_preview_sample_item import CampaignSegmentPreviewSampleItem


T = TypeVar("T", bound="CampaignSegmentPreview")


@_attrs_define
class CampaignSegmentPreview:
    """
    Attributes:
        total (int): The TRUE recipient count — not the length of `sample`. Show this number, and show the skips beside
            it.
        skipped_not_in_good_standing (int):
        skipped_no_marketing_consent (int): People the soft opt-in does not cover — a trial that never converted, an
            imported contact — who hold no explicit opt-in.
        skipped_unsubscribed (int):
        skipped_channel_muted (int):
        skipped_no_destination (int): Accounts with no member carrying an address on this channel.
        skipped_total (int):
        truncated (bool): True when `sample` is shorter than `total`.
        evaluated_at (datetime.datetime):
        scope (CampaignSegmentPreviewScope):
        sample (list[CampaignSegmentPreviewSampleItem]):
        snapshot_id (None | Unset | UUID): The approval record's id when `record_approval` was set; `null` otherwise.
    """

    total: int
    skipped_not_in_good_standing: int
    skipped_no_marketing_consent: int
    skipped_unsubscribed: int
    skipped_channel_muted: int
    skipped_no_destination: int
    skipped_total: int
    truncated: bool
    evaluated_at: datetime.datetime
    scope: CampaignSegmentPreviewScope
    sample: list[CampaignSegmentPreviewSampleItem]
    snapshot_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        skipped_not_in_good_standing = self.skipped_not_in_good_standing

        skipped_no_marketing_consent = self.skipped_no_marketing_consent

        skipped_unsubscribed = self.skipped_unsubscribed

        skipped_channel_muted = self.skipped_channel_muted

        skipped_no_destination = self.skipped_no_destination

        skipped_total = self.skipped_total

        truncated = self.truncated

        evaluated_at = self.evaluated_at.isoformat()

        scope = self.scope.value

        sample = []
        for sample_item_data in self.sample:
            sample_item = sample_item_data.to_dict()
            sample.append(sample_item)

        snapshot_id: None | str | Unset
        if isinstance(self.snapshot_id, Unset):
            snapshot_id = UNSET
        elif isinstance(self.snapshot_id, UUID):
            snapshot_id = str(self.snapshot_id)
        else:
            snapshot_id = self.snapshot_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "skipped_not_in_good_standing": skipped_not_in_good_standing,
                "skipped_no_marketing_consent": skipped_no_marketing_consent,
                "skipped_unsubscribed": skipped_unsubscribed,
                "skipped_channel_muted": skipped_channel_muted,
                "skipped_no_destination": skipped_no_destination,
                "skipped_total": skipped_total,
                "truncated": truncated,
                "evaluated_at": evaluated_at,
                "scope": scope,
                "sample": sample,
            }
        )
        if snapshot_id is not UNSET:
            field_dict["snapshot_id"] = snapshot_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_segment_preview_sample_item import CampaignSegmentPreviewSampleItem  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        skipped_not_in_good_standing = d.pop("skipped_not_in_good_standing")

        skipped_no_marketing_consent = d.pop("skipped_no_marketing_consent")

        skipped_unsubscribed = d.pop("skipped_unsubscribed")

        skipped_channel_muted = d.pop("skipped_channel_muted")

        skipped_no_destination = d.pop("skipped_no_destination")

        skipped_total = d.pop("skipped_total")

        truncated = d.pop("truncated")

        evaluated_at = datetime.datetime.fromisoformat(d.pop("evaluated_at"))

        scope = CampaignSegmentPreviewScope(d.pop("scope"))

        sample = []
        _sample = d.pop("sample")
        for sample_item_data in _sample:
            sample_item = CampaignSegmentPreviewSampleItem.from_dict(sample_item_data)

            sample.append(sample_item)

        def _parse_snapshot_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                snapshot_id_type_0 = UUID(data)

                return snapshot_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        snapshot_id = _parse_snapshot_id(d.pop("snapshot_id", UNSET))

        campaign_segment_preview = cls(
            total=total,
            skipped_not_in_good_standing=skipped_not_in_good_standing,
            skipped_no_marketing_consent=skipped_no_marketing_consent,
            skipped_unsubscribed=skipped_unsubscribed,
            skipped_channel_muted=skipped_channel_muted,
            skipped_no_destination=skipped_no_destination,
            skipped_total=skipped_total,
            truncated=truncated,
            evaluated_at=evaluated_at,
            scope=scope,
            sample=sample,
            snapshot_id=snapshot_id,
        )

        campaign_segment_preview.additional_properties = d
        return campaign_segment_preview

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
