from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.campaign_input_channels_item import CampaignInputChannelsItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignInput")


@_attrs_define
class CampaignInput:
    """
    Attributes:
        name (str):
        template_id (UUID):
        segment_id (None | Unset | UUID):
        channels (list[CampaignInputChannelsItem] | Unset):
        scheduled_for (datetime.datetime | None | Unset):
        include_not_in_good_standing (bool | Unset): ⚖️ Suspended and unpaid organisations are excluded by default
            (CLAUDE.md §2.46); this is the explicit per-campaign override that makes a win-back campaign possible. The skip
            is counted either way.
        org_id (UUID | Unset):
    """

    name: str
    template_id: UUID
    segment_id: None | Unset | UUID = UNSET
    channels: list[CampaignInputChannelsItem] | Unset = UNSET
    scheduled_for: datetime.datetime | None | Unset = UNSET
    include_not_in_good_standing: bool | Unset = UNSET
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        template_id = str(self.template_id)

        segment_id: None | str | Unset
        if isinstance(self.segment_id, Unset):
            segment_id = UNSET
        elif isinstance(self.segment_id, UUID):
            segment_id = str(self.segment_id)
        else:
            segment_id = self.segment_id

        channels: list[str] | Unset = UNSET
        if not isinstance(self.channels, Unset):
            channels = []
            for channels_item_data in self.channels:
                channels_item = channels_item_data.value
                channels.append(channels_item)

        scheduled_for: None | str | Unset
        if isinstance(self.scheduled_for, Unset):
            scheduled_for = UNSET
        elif isinstance(self.scheduled_for, datetime.datetime):
            scheduled_for = self.scheduled_for.isoformat()
        else:
            scheduled_for = self.scheduled_for

        include_not_in_good_standing = self.include_not_in_good_standing

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "template_id": template_id,
            }
        )
        if segment_id is not UNSET:
            field_dict["segment_id"] = segment_id
        if channels is not UNSET:
            field_dict["channels"] = channels
        if scheduled_for is not UNSET:
            field_dict["scheduled_for"] = scheduled_for
        if include_not_in_good_standing is not UNSET:
            field_dict["include_not_in_good_standing"] = include_not_in_good_standing
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        template_id = UUID(d.pop("template_id"))

        def _parse_segment_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                segment_id_type_0 = UUID(data)

                return segment_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        segment_id = _parse_segment_id(d.pop("segment_id", UNSET))

        _channels = d.pop("channels", UNSET)
        channels: list[CampaignInputChannelsItem] | Unset = UNSET
        if _channels is not UNSET:
            channels = []
            for channels_item_data in _channels:
                channels_item = CampaignInputChannelsItem(channels_item_data)

                channels.append(channels_item)

        def _parse_scheduled_for(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scheduled_for_type_0 = datetime.datetime.fromisoformat(data)

                return scheduled_for_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        scheduled_for = _parse_scheduled_for(d.pop("scheduled_for", UNSET))

        include_not_in_good_standing = d.pop("include_not_in_good_standing", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        campaign_input = cls(
            name=name,
            template_id=template_id,
            segment_id=segment_id,
            channels=channels,
            scheduled_for=scheduled_for,
            include_not_in_good_standing=include_not_in_good_standing,
            org_id=org_id,
        )

        return campaign_input
