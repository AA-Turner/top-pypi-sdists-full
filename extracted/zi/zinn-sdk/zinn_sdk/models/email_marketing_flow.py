from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_flow_status import EmailMarketingFlowStatus
from ..models.email_marketing_flow_trigger import EmailMarketingFlowTrigger
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_flow_report import EmailMarketingFlowReport
    from ..models.email_marketing_flow_step import EmailMarketingFlowStep


T = TypeVar("T", bound="EmailMarketingFlow")


@_attrs_define
class EmailMarketingFlow:
    """
    Attributes:
        id (UUID):
        name (str):
        list_id (UUID):
        sender_id (None | UUID):
        from_name (str):
        reply_to (str):
        postal_address (str):
        trigger (EmailMarketingFlowTrigger):
        date_field (str):
        status (EmailMarketingFlowStatus):
        activated_at (datetime.datetime | None):
        last_refusal_code (None | str): Why the last due step was not sent (it is retried hourly); null while sending
            normally.
        last_refusal_key (None | str): The refusal catalogue key behind last_refusal_code, to render in the reader's
            language.
        created_at (datetime.datetime | None):
        steps (list[EmailMarketingFlowStep] | Unset):
        report (EmailMarketingFlowReport | Unset):
    """

    id: UUID
    name: str
    list_id: UUID
    sender_id: None | UUID
    from_name: str
    reply_to: str
    postal_address: str
    trigger: EmailMarketingFlowTrigger
    date_field: str
    status: EmailMarketingFlowStatus
    activated_at: datetime.datetime | None
    last_refusal_code: None | str
    last_refusal_key: None | str
    created_at: datetime.datetime | None
    steps: list[EmailMarketingFlowStep] | Unset = UNSET
    report: EmailMarketingFlowReport | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        list_id = str(self.list_id)

        sender_id: None | str
        if isinstance(self.sender_id, UUID):
            sender_id = str(self.sender_id)
        else:
            sender_id = self.sender_id

        from_name = self.from_name

        reply_to = self.reply_to

        postal_address = self.postal_address

        trigger = self.trigger.value

        date_field = self.date_field

        status = self.status.value

        activated_at: None | str
        if isinstance(self.activated_at, datetime.datetime):
            activated_at = self.activated_at.isoformat()
        else:
            activated_at = self.activated_at

        last_refusal_code: None | str
        last_refusal_code = self.last_refusal_code

        last_refusal_key: None | str
        last_refusal_key = self.last_refusal_key

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        steps: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.steps, Unset):
            steps = []
            for steps_item_data in self.steps:
                steps_item = steps_item_data.to_dict()
                steps.append(steps_item)

        report: dict[str, Any] | Unset = UNSET
        if not isinstance(self.report, Unset):
            report = self.report.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "list_id": list_id,
                "sender_id": sender_id,
                "from_name": from_name,
                "reply_to": reply_to,
                "postal_address": postal_address,
                "trigger": trigger,
                "date_field": date_field,
                "status": status,
                "activated_at": activated_at,
                "last_refusal_code": last_refusal_code,
                "last_refusal_key": last_refusal_key,
                "created_at": created_at,
            }
        )
        if steps is not UNSET:
            field_dict["steps"] = steps
        if report is not UNSET:
            field_dict["report"] = report

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_flow_report import EmailMarketingFlowReport  # noqa: PLC0415
        from ..models.email_marketing_flow_step import EmailMarketingFlowStep  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        list_id = UUID(d.pop("list_id"))

        def _parse_sender_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sender_id_type_0 = UUID(data)

                return sender_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        sender_id = _parse_sender_id(d.pop("sender_id"))

        from_name = d.pop("from_name")

        reply_to = d.pop("reply_to")

        postal_address = d.pop("postal_address")

        trigger = EmailMarketingFlowTrigger(d.pop("trigger"))

        date_field = d.pop("date_field")

        status = EmailMarketingFlowStatus(d.pop("status"))

        def _parse_activated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                activated_at_type_0 = datetime.datetime.fromisoformat(data)

                return activated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        activated_at = _parse_activated_at(d.pop("activated_at"))

        def _parse_last_refusal_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_refusal_code = _parse_last_refusal_code(d.pop("last_refusal_code"))

        def _parse_last_refusal_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_refusal_key = _parse_last_refusal_key(d.pop("last_refusal_key"))

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        _steps = d.pop("steps", UNSET)
        steps: list[EmailMarketingFlowStep] | Unset = UNSET
        if _steps is not UNSET:
            steps = []
            for steps_item_data in _steps:
                steps_item = EmailMarketingFlowStep.from_dict(steps_item_data)

                steps.append(steps_item)

        _report = d.pop("report", UNSET)
        report: EmailMarketingFlowReport | Unset
        if isinstance(_report, Unset):
            report = UNSET
        else:
            report = EmailMarketingFlowReport.from_dict(_report)

        email_marketing_flow = cls(
            id=id,
            name=name,
            list_id=list_id,
            sender_id=sender_id,
            from_name=from_name,
            reply_to=reply_to,
            postal_address=postal_address,
            trigger=trigger,
            date_field=date_field,
            status=status,
            activated_at=activated_at,
            last_refusal_code=last_refusal_code,
            last_refusal_key=last_refusal_key,
            created_at=created_at,
            steps=steps,
            report=report,
        )

        email_marketing_flow.additional_properties = d
        return email_marketing_flow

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
