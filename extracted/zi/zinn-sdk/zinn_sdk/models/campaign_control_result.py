from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_purpose import CampaignPurpose
from ..models.campaign_status import CampaignStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_delivery_counts import CampaignDeliveryCounts
    from ..models.campaign_skip_counts import CampaignSkipCounts


T = TypeVar("T", bound="CampaignControlResult")


@_attrs_define
class CampaignControlResult:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        template_id (UUID):
        purpose (CampaignPurpose):
        channels (list[str]):
        status (CampaignStatus):
        total_recipients (int):
        skipped (CampaignSkipCounts): ⛔ Every skip counted separately and never silent, and **every one is present even
            when it is zero**. "4,127 recipients, 312 skipped — not in good standing" is rendered from these, never
            recomputed by the client: a total with no breakdown is indistinguishable from an audience nobody could see, and
            a counter that disappears at zero is indistinguishable from a fence that never ran.
        created_at (datetime.datetime):
        segment_id (None | Unset | UUID):
        scheduled_for (datetime.datetime | None | Unset):
        include_not_in_good_standing (bool | Unset):
        delivery (CampaignDeliveryCounts | Unset): ⛔ `sent` is NOT `delivered`. `sent` means a provider accepted the
            hand-off; `delivered` means the receiving server accepted it, which arrives later by webhook. A screen showing
            "delivered" the second a send finishes is reporting the first number under the second name. `clicked` (docs/1000
            §3) counts recipients who clicked a link at least once (it is not a status: a clicker also counts as opened).
        last_error (str | Unset):
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
        signal_delivered (bool | Unset): ⛔ Reported honestly. `false` means the decision is recorded and the running
            workflow was not reachable — it will still stop on its next batch, but that is a real difference an operator
            should see rather than one we smooth over.
    """

    id: UUID
    org_id: UUID
    name: str
    template_id: UUID
    purpose: CampaignPurpose
    channels: list[str]
    status: CampaignStatus
    total_recipients: int
    skipped: CampaignSkipCounts
    created_at: datetime.datetime
    segment_id: None | Unset | UUID = UNSET
    scheduled_for: datetime.datetime | None | Unset = UNSET
    include_not_in_good_standing: bool | Unset = UNSET
    delivery: CampaignDeliveryCounts | Unset = UNSET
    last_error: str | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    signal_delivered: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        template_id = str(self.template_id)

        purpose = self.purpose.value

        channels = self.channels

        status = self.status.value

        total_recipients = self.total_recipients

        skipped = self.skipped.to_dict()

        created_at = self.created_at.isoformat()

        segment_id: None | str | Unset
        if isinstance(self.segment_id, Unset):
            segment_id = UNSET
        elif isinstance(self.segment_id, UUID):
            segment_id = str(self.segment_id)
        else:
            segment_id = self.segment_id

        scheduled_for: None | str | Unset
        if isinstance(self.scheduled_for, Unset):
            scheduled_for = UNSET
        elif isinstance(self.scheduled_for, datetime.datetime):
            scheduled_for = self.scheduled_for.isoformat()
        else:
            scheduled_for = self.scheduled_for

        include_not_in_good_standing = self.include_not_in_good_standing

        delivery: dict[str, Any] | Unset = UNSET
        if not isinstance(self.delivery, Unset):
            delivery = self.delivery.to_dict()

        last_error = self.last_error

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        signal_delivered = self.signal_delivered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "template_id": template_id,
                "purpose": purpose,
                "channels": channels,
                "status": status,
                "total_recipients": total_recipients,
                "skipped": skipped,
                "created_at": created_at,
            }
        )
        if segment_id is not UNSET:
            field_dict["segment_id"] = segment_id
        if scheduled_for is not UNSET:
            field_dict["scheduled_for"] = scheduled_for
        if include_not_in_good_standing is not UNSET:
            field_dict["include_not_in_good_standing"] = include_not_in_good_standing
        if delivery is not UNSET:
            field_dict["delivery"] = delivery
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if signal_delivered is not UNSET:
            field_dict["signal_delivered"] = signal_delivered

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_delivery_counts import CampaignDeliveryCounts  # noqa: PLC0415
        from ..models.campaign_skip_counts import CampaignSkipCounts  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        template_id = UUID(d.pop("template_id"))

        purpose = CampaignPurpose(d.pop("purpose"))

        channels = cast(list[str], d.pop("channels"))

        status = CampaignStatus(d.pop("status"))

        total_recipients = d.pop("total_recipients")

        skipped = CampaignSkipCounts.from_dict(d.pop("skipped"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        _delivery = d.pop("delivery", UNSET)
        delivery: CampaignDeliveryCounts | Unset
        if isinstance(_delivery, Unset):
            delivery = UNSET
        else:
            delivery = CampaignDeliveryCounts.from_dict(_delivery)

        last_error = d.pop("last_error", UNSET)

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        signal_delivered = d.pop("signal_delivered", UNSET)

        campaign_control_result = cls(
            id=id,
            org_id=org_id,
            name=name,
            template_id=template_id,
            purpose=purpose,
            channels=channels,
            status=status,
            total_recipients=total_recipients,
            skipped=skipped,
            created_at=created_at,
            segment_id=segment_id,
            scheduled_for=scheduled_for,
            include_not_in_good_standing=include_not_in_good_standing,
            delivery=delivery,
            last_error=last_error,
            started_at=started_at,
            finished_at=finished_at,
            signal_delivered=signal_delivered,
        )

        campaign_control_result.additional_properties = d
        return campaign_control_result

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
