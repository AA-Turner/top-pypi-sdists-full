from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_lifecycle_send_outcome import AdminLifecycleSendOutcome

if TYPE_CHECKING:
    from ..models.admin_lifecycle_org_source import AdminLifecycleOrgSource
    from ..models.admin_lifecycle_send_recipient import AdminLifecycleSendRecipient


T = TypeVar("T", bound="AdminLifecycleSend")


@_attrs_define
class AdminLifecycleSend:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        org_name (str):
        source (AdminLifecycleOrgSource): Where the org ORIGINALLY came from (its first touch). A click id's value is
            never returned.
        sequence (str):
        step (int):
        event_type (str):
        target (str):
        target_name (str):
        destination_url (str):
        claimed_at (datetime.datetime):
        is_test (bool):
        opened_at (datetime.datetime | None):
        clicked_at (datetime.datetime | None):
        outcome (AdminLifecycleSendOutcome):
        outcome_at (datetime.datetime | None):
        skip_reason (None | str):
        recipients (list[AdminLifecycleSendRecipient]):
    """

    id: UUID
    org_id: UUID
    org_name: str
    source: AdminLifecycleOrgSource
    sequence: str
    step: int
    event_type: str
    target: str
    target_name: str
    destination_url: str
    claimed_at: datetime.datetime
    is_test: bool
    opened_at: datetime.datetime | None
    clicked_at: datetime.datetime | None
    outcome: AdminLifecycleSendOutcome
    outcome_at: datetime.datetime | None
    skip_reason: None | str
    recipients: list[AdminLifecycleSendRecipient]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        org_name = self.org_name

        source = self.source.to_dict()

        sequence = self.sequence

        step = self.step

        event_type = self.event_type

        target = self.target

        target_name = self.target_name

        destination_url = self.destination_url

        claimed_at = self.claimed_at.isoformat()

        is_test = self.is_test

        opened_at: None | str
        if isinstance(self.opened_at, datetime.datetime):
            opened_at = self.opened_at.isoformat()
        else:
            opened_at = self.opened_at

        clicked_at: None | str
        if isinstance(self.clicked_at, datetime.datetime):
            clicked_at = self.clicked_at.isoformat()
        else:
            clicked_at = self.clicked_at

        outcome = self.outcome.value

        outcome_at: None | str
        if isinstance(self.outcome_at, datetime.datetime):
            outcome_at = self.outcome_at.isoformat()
        else:
            outcome_at = self.outcome_at

        skip_reason: None | str
        skip_reason = self.skip_reason

        recipients = []
        for recipients_item_data in self.recipients:
            recipients_item = recipients_item_data.to_dict()
            recipients.append(recipients_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "org_name": org_name,
                "source": source,
                "sequence": sequence,
                "step": step,
                "event_type": event_type,
                "target": target,
                "target_name": target_name,
                "destination_url": destination_url,
                "claimed_at": claimed_at,
                "is_test": is_test,
                "opened_at": opened_at,
                "clicked_at": clicked_at,
                "outcome": outcome,
                "outcome_at": outcome_at,
                "skip_reason": skip_reason,
                "recipients": recipients,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_lifecycle_org_source import AdminLifecycleOrgSource  # noqa: PLC0415
        from ..models.admin_lifecycle_send_recipient import AdminLifecycleSendRecipient  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        source = AdminLifecycleOrgSource.from_dict(d.pop("source"))

        sequence = d.pop("sequence")

        step = d.pop("step")

        event_type = d.pop("event_type")

        target = d.pop("target")

        target_name = d.pop("target_name")

        destination_url = d.pop("destination_url")

        claimed_at = datetime.datetime.fromisoformat(d.pop("claimed_at"))

        is_test = d.pop("is_test")

        def _parse_opened_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                opened_at_type_0 = datetime.datetime.fromisoformat(data)

                return opened_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        opened_at = _parse_opened_at(d.pop("opened_at"))

        def _parse_clicked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                clicked_at_type_0 = datetime.datetime.fromisoformat(data)

                return clicked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        clicked_at = _parse_clicked_at(d.pop("clicked_at"))

        outcome = AdminLifecycleSendOutcome(d.pop("outcome"))

        def _parse_outcome_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_at_type_0 = datetime.datetime.fromisoformat(data)

                return outcome_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        outcome_at = _parse_outcome_at(d.pop("outcome_at"))

        def _parse_skip_reason(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        skip_reason = _parse_skip_reason(d.pop("skip_reason"))

        recipients = []
        _recipients = d.pop("recipients")
        for recipients_item_data in _recipients:
            recipients_item = AdminLifecycleSendRecipient.from_dict(recipients_item_data)

            recipients.append(recipients_item)

        admin_lifecycle_send = cls(
            id=id,
            org_id=org_id,
            org_name=org_name,
            source=source,
            sequence=sequence,
            step=step,
            event_type=event_type,
            target=target,
            target_name=target_name,
            destination_url=destination_url,
            claimed_at=claimed_at,
            is_test=is_test,
            opened_at=opened_at,
            clicked_at=clicked_at,
            outcome=outcome,
            outcome_at=outcome_at,
            skip_reason=skip_reason,
            recipients=recipients,
        )

        admin_lifecycle_send.additional_properties = d
        return admin_lifecycle_send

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
