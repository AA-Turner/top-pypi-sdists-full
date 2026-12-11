from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_team_task_kind import SeoAutopilotTeamTaskKind
from ..models.seo_autopilot_team_task_reason_type_1 import SeoAutopilotTeamTaskReasonType1
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoAutopilotTeamTask")


@_attrs_define
class SeoAutopilotTeamTask:
    """
    Attributes:
        kind (SeoAutopilotTeamTaskKind):
        since (datetime.datetime):
        reason (None | SeoAutopilotTeamTaskReasonType1 | Unset): Why a person takes this step, as a code the dashboard
            renders in the customer's language: person_check = the site itself demands a person (a robot check ticked by
            hand plus a one-time code it e-mails); hand_only = the site has no form we can fill automatically;
            social_sign_in = the site has no e-mail sign-up, only Google/Facebook/LinkedIn/X sign-in (SEOAUTO r68); assisted
            = the customer pressed "Do it for me" (DAY-1111). Null when the step's kind already says why (SEOAUTO r65).
    """

    kind: SeoAutopilotTeamTaskKind
    since: datetime.datetime
    reason: None | SeoAutopilotTeamTaskReasonType1 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        since = self.since.isoformat()

        reason: None | str | Unset
        if isinstance(self.reason, Unset):
            reason = UNSET
        elif isinstance(self.reason, SeoAutopilotTeamTaskReasonType1):
            reason = self.reason.value
        else:
            reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "since": since,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SeoAutopilotTeamTaskKind(d.pop("kind"))

        since = datetime.datetime.fromisoformat(d.pop("since"))

        def _parse_reason(data: object) -> None | SeoAutopilotTeamTaskReasonType1 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = SeoAutopilotTeamTaskReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotTeamTaskReasonType1 | Unset, data)

        reason = _parse_reason(d.pop("reason", UNSET))

        seo_autopilot_team_task = cls(
            kind=kind,
            since=since,
            reason=reason,
        )

        seo_autopilot_team_task.additional_properties = d
        return seo_autopilot_team_task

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
