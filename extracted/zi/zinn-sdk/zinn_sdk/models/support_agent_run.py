from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_agent_run_replies_item import SupportAgentRunRepliesItem
from ..models.support_agent_run_state import SupportAgentRunState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.support_agent_run_error_params import SupportAgentRunErrorParams
    from ..models.support_agent_run_summary_params import SupportAgentRunSummaryParams


T = TypeVar("T", bound="SupportAgentRun")


@_attrs_define
class SupportAgentRun:
    """
    Attributes:
        id (UUID):
        ticket_id (UUID):
        org_id (UUID):
        state (SupportAgentRunState):
        outcome (str): FIXED, NOT FIXED, NO FIX NEEDED, HANDED TO STAFF, STOOD DOWN, or empty.
        created_at (datetime.datetime):
        fault (str | Unset):
        is_test (bool | Unset):
        language (str | Unset):
        needs_staff (str | Unset):
        summary (str | Unset):
        summary_key (str | Unset): Q390. The key of an engine-written summary (``supportAgent.reason.<key>`` in the
            admin catalogue), or empty when the model wrote it. Lets staff read it in their language.
        summary_params (SupportAgentRunSummaryParams | Unset):
        summary_stood_down (bool | Unset): The summary reads "stood down" followed by the reason.
        error_key (str | Unset): Q390. As summary_key, for the run error.
        error_params (SupportAgentRunErrorParams | Unset):
        replies (list[SupportAgentRunRepliesItem] | Unset):
        fixes_applied (int | Unset):
        developer_items (int | Unset):
        emails (int | Unset):
        model (str | Unset):
        cost_micros (int | None | Unset): Measured cost in micro-USD; null when the model was unpriced.
        error (str | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    ticket_id: UUID
    org_id: UUID
    state: SupportAgentRunState
    outcome: str
    created_at: datetime.datetime
    fault: str | Unset = UNSET
    is_test: bool | Unset = UNSET
    language: str | Unset = UNSET
    needs_staff: str | Unset = UNSET
    summary: str | Unset = UNSET
    summary_key: str | Unset = UNSET
    summary_params: SupportAgentRunSummaryParams | Unset = UNSET
    summary_stood_down: bool | Unset = UNSET
    error_key: str | Unset = UNSET
    error_params: SupportAgentRunErrorParams | Unset = UNSET
    replies: list[SupportAgentRunRepliesItem] | Unset = UNSET
    fixes_applied: int | Unset = UNSET
    developer_items: int | Unset = UNSET
    emails: int | Unset = UNSET
    model: str | Unset = UNSET
    cost_micros: int | None | Unset = UNSET
    error: str | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        ticket_id = str(self.ticket_id)

        org_id = str(self.org_id)

        state = self.state.value

        outcome = self.outcome

        created_at = self.created_at.isoformat()

        fault = self.fault

        is_test = self.is_test

        language = self.language

        needs_staff = self.needs_staff

        summary = self.summary

        summary_key = self.summary_key

        summary_params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary_params, Unset):
            summary_params = self.summary_params.to_dict()

        summary_stood_down = self.summary_stood_down

        error_key = self.error_key

        error_params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.error_params, Unset):
            error_params = self.error_params.to_dict()

        replies: list[str] | Unset = UNSET
        if not isinstance(self.replies, Unset):
            replies = []
            for replies_item_data in self.replies:
                replies_item = replies_item_data.value
                replies.append(replies_item)

        fixes_applied = self.fixes_applied

        developer_items = self.developer_items

        emails = self.emails

        model = self.model

        cost_micros: int | None | Unset
        if isinstance(self.cost_micros, Unset):
            cost_micros = UNSET
        else:
            cost_micros = self.cost_micros

        error = self.error

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "ticket_id": ticket_id,
                "org_id": org_id,
                "state": state,
                "outcome": outcome,
                "created_at": created_at,
            }
        )
        if fault is not UNSET:
            field_dict["fault"] = fault
        if is_test is not UNSET:
            field_dict["is_test"] = is_test
        if language is not UNSET:
            field_dict["language"] = language
        if needs_staff is not UNSET:
            field_dict["needs_staff"] = needs_staff
        if summary is not UNSET:
            field_dict["summary"] = summary
        if summary_key is not UNSET:
            field_dict["summary_key"] = summary_key
        if summary_params is not UNSET:
            field_dict["summary_params"] = summary_params
        if summary_stood_down is not UNSET:
            field_dict["summary_stood_down"] = summary_stood_down
        if error_key is not UNSET:
            field_dict["error_key"] = error_key
        if error_params is not UNSET:
            field_dict["error_params"] = error_params
        if replies is not UNSET:
            field_dict["replies"] = replies
        if fixes_applied is not UNSET:
            field_dict["fixes_applied"] = fixes_applied
        if developer_items is not UNSET:
            field_dict["developer_items"] = developer_items
        if emails is not UNSET:
            field_dict["emails"] = emails
        if model is not UNSET:
            field_dict["model"] = model
        if cost_micros is not UNSET:
            field_dict["cost_micros"] = cost_micros
        if error is not UNSET:
            field_dict["error"] = error
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_agent_run_error_params import SupportAgentRunErrorParams  # noqa: PLC0415
        from ..models.support_agent_run_summary_params import SupportAgentRunSummaryParams  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        ticket_id = UUID(d.pop("ticket_id"))

        org_id = UUID(d.pop("org_id"))

        state = SupportAgentRunState(d.pop("state"))

        outcome = d.pop("outcome")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        fault = d.pop("fault", UNSET)

        is_test = d.pop("is_test", UNSET)

        language = d.pop("language", UNSET)

        needs_staff = d.pop("needs_staff", UNSET)

        summary = d.pop("summary", UNSET)

        summary_key = d.pop("summary_key", UNSET)

        _summary_params = d.pop("summary_params", UNSET)
        summary_params: SupportAgentRunSummaryParams | Unset
        if isinstance(_summary_params, Unset):
            summary_params = UNSET
        else:
            summary_params = SupportAgentRunSummaryParams.from_dict(_summary_params)

        summary_stood_down = d.pop("summary_stood_down", UNSET)

        error_key = d.pop("error_key", UNSET)

        _error_params = d.pop("error_params", UNSET)
        error_params: SupportAgentRunErrorParams | Unset
        if isinstance(_error_params, Unset):
            error_params = UNSET
        else:
            error_params = SupportAgentRunErrorParams.from_dict(_error_params)

        _replies = d.pop("replies", UNSET)
        replies: list[SupportAgentRunRepliesItem] | Unset = UNSET
        if _replies is not UNSET:
            replies = []
            for replies_item_data in _replies:
                replies_item = SupportAgentRunRepliesItem(replies_item_data)

                replies.append(replies_item)

        fixes_applied = d.pop("fixes_applied", UNSET)

        developer_items = d.pop("developer_items", UNSET)

        emails = d.pop("emails", UNSET)

        model = d.pop("model", UNSET)

        def _parse_cost_micros(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cost_micros = _parse_cost_micros(d.pop("cost_micros", UNSET))

        error = d.pop("error", UNSET)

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

        support_agent_run = cls(
            id=id,
            ticket_id=ticket_id,
            org_id=org_id,
            state=state,
            outcome=outcome,
            created_at=created_at,
            fault=fault,
            is_test=is_test,
            language=language,
            needs_staff=needs_staff,
            summary=summary,
            summary_key=summary_key,
            summary_params=summary_params,
            summary_stood_down=summary_stood_down,
            error_key=error_key,
            error_params=error_params,
            replies=replies,
            fixes_applied=fixes_applied,
            developer_items=developer_items,
            emails=emails,
            model=model,
            cost_micros=cost_micros,
            error=error,
            finished_at=finished_at,
        )

        support_agent_run.additional_properties = d
        return support_agent_run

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
