from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_webhook_event_change_applied_change_summary import AdsWebhookEventChangeAppliedChangeSummary


T = TypeVar("T", bound="AdsWebhookEventChangeAppliedChange")


@_attrs_define
class AdsWebhookEventChangeAppliedChange:
    """
    Attributes:
        id (UUID):
        action_class (str):
        summary (AdsWebhookEventChangeAppliedChangeSummary):
        budget_delta_minor (int | None): Daily budget increase in integer minor units of the account currency.
        proposed_by (str):
        decided_by (str):
        applied_at (datetime.datetime | None):
        can_undo (bool):
        undo_until (datetime.datetime | None):
    """

    id: UUID
    action_class: str
    summary: AdsWebhookEventChangeAppliedChangeSummary
    budget_delta_minor: int | None
    proposed_by: str
    decided_by: str
    applied_at: datetime.datetime | None
    can_undo: bool
    undo_until: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        action_class = self.action_class

        summary = self.summary.to_dict()

        budget_delta_minor: int | None
        budget_delta_minor = self.budget_delta_minor

        proposed_by = self.proposed_by

        decided_by = self.decided_by

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        can_undo = self.can_undo

        undo_until: None | str
        if isinstance(self.undo_until, datetime.datetime):
            undo_until = self.undo_until.isoformat()
        else:
            undo_until = self.undo_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "action_class": action_class,
                "summary": summary,
                "budget_delta_minor": budget_delta_minor,
                "proposed_by": proposed_by,
                "decided_by": decided_by,
                "applied_at": applied_at,
                "can_undo": can_undo,
                "undo_until": undo_until,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_webhook_event_change_applied_change_summary import AdsWebhookEventChangeAppliedChangeSummary  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        action_class = d.pop("action_class")

        summary = AdsWebhookEventChangeAppliedChangeSummary.from_dict(d.pop("summary"))

        def _parse_budget_delta_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        budget_delta_minor = _parse_budget_delta_minor(d.pop("budget_delta_minor"))

        proposed_by = d.pop("proposed_by")

        decided_by = d.pop("decided_by")

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        can_undo = d.pop("can_undo")

        def _parse_undo_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_until_type_0 = datetime.datetime.fromisoformat(data)

                return undo_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undo_until = _parse_undo_until(d.pop("undo_until"))

        ads_webhook_event_change_applied_change = cls(
            id=id,
            action_class=action_class,
            summary=summary,
            budget_delta_minor=budget_delta_minor,
            proposed_by=proposed_by,
            decided_by=decided_by,
            applied_at=applied_at,
            can_undo=can_undo,
            undo_until=undo_until,
        )

        ads_webhook_event_change_applied_change.additional_properties = d
        return ads_webhook_event_change_applied_change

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
