from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_client_portal_change_status import AdsClientPortalChangeStatus

if TYPE_CHECKING:
    from ..models.ads_client_portal_change_summary import AdsClientPortalChangeSummary


T = TypeVar("T", bound="AdsClientPortalChange")


@_attrs_define
class AdsClientPortalChange:
    """What the agency's client sees of one change — no vendor path, no actor ids.

    Attributes:
        id (UUID):
        action_class (str):
        status (AdsClientPortalChangeStatus):
        summary (AdsClientPortalChangeSummary):
        budget_delta_minor (int | None): The daily budget increase asked for, minor units of `currency`.
        currency (str): ISO 4217 code of the ad account.
        account_name (str):
        proposed_at (datetime.datetime):
        decided_at (datetime.datetime | None):
        decided_by_name (str): The name the client typed; empty while pending.
        decision_reason (str):
        error (str): Only on a refused or failed change.
    """

    id: UUID
    action_class: str
    status: AdsClientPortalChangeStatus
    summary: AdsClientPortalChangeSummary
    budget_delta_minor: int | None
    currency: str
    account_name: str
    proposed_at: datetime.datetime
    decided_at: datetime.datetime | None
    decided_by_name: str
    decision_reason: str
    error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        action_class = self.action_class

        status = self.status.value

        summary = self.summary.to_dict()

        budget_delta_minor: int | None
        budget_delta_minor = self.budget_delta_minor

        currency = self.currency

        account_name = self.account_name

        proposed_at = self.proposed_at.isoformat()

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        decided_by_name = self.decided_by_name

        decision_reason = self.decision_reason

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "action_class": action_class,
                "status": status,
                "summary": summary,
                "budget_delta_minor": budget_delta_minor,
                "currency": currency,
                "account_name": account_name,
                "proposed_at": proposed_at,
                "decided_at": decided_at,
                "decided_by_name": decided_by_name,
                "decision_reason": decision_reason,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_client_portal_change_summary import AdsClientPortalChangeSummary  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        action_class = d.pop("action_class")

        status = AdsClientPortalChangeStatus(d.pop("status"))

        summary = AdsClientPortalChangeSummary.from_dict(d.pop("summary"))

        def _parse_budget_delta_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        budget_delta_minor = _parse_budget_delta_minor(d.pop("budget_delta_minor"))

        currency = d.pop("currency")

        account_name = d.pop("account_name")

        proposed_at = datetime.datetime.fromisoformat(d.pop("proposed_at"))

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        decided_by_name = d.pop("decided_by_name")

        decision_reason = d.pop("decision_reason")

        error = d.pop("error")

        ads_client_portal_change = cls(
            id=id,
            action_class=action_class,
            status=status,
            summary=summary,
            budget_delta_minor=budget_delta_minor,
            currency=currency,
            account_name=account_name,
            proposed_at=proposed_at,
            decided_at=decided_at,
            decided_by_name=decided_by_name,
            decision_reason=decision_reason,
            error=error,
        )

        ads_client_portal_change.additional_properties = d
        return ads_client_portal_change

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
