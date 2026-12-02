from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_recipient_case_relay_state import MailRecipientCaseRelayState
from ..models.mail_recipient_case_rule import MailRecipientCaseRule
from ..models.mail_recipient_case_state import MailRecipientCaseState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mail_recipient_case_evidence import MailRecipientCaseEvidence


T = TypeVar("T", bound="MailRecipientCase")


@_attrs_define
class MailRecipientCase:
    """
    Attributes:
        id (UUID):
        pattern (str): `name@domain` or `*@domain`, lower-case — the relay key.
        rule (MailRecipientCaseRule):
        state (MailRecipientCaseState):
        messages_24h (int): Messages in the 24 h window at the last crossing.
        sites_24h (int): Sites that sent them.
        evidence (MailRecipientCaseEvidence): `crossings` (each with `at`, `rule`, `messages_24h`, `sites_total` and up
            to 50 `sites`: `site_id`, `org_id`, `site_domain`, `sender`, `delivered`, `refused`); for `no_mx`, `mx_verdict`
            (`no_mx` | `null_mx` | `nxdomain`) and `checked_at`.
        first_seen_at (datetime.datetime):
        last_seen_at (datetime.datetime):
        relay_state (MailRecipientCaseRelayState):
        decided_at (datetime.datetime | None | Unset):
        reason (str | Unset):
        relay_checked_at (datetime.datetime | None | Unset):
        relay_error (str | Unset):
    """

    id: UUID
    pattern: str
    rule: MailRecipientCaseRule
    state: MailRecipientCaseState
    messages_24h: int
    sites_24h: int
    evidence: MailRecipientCaseEvidence
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    relay_state: MailRecipientCaseRelayState
    decided_at: datetime.datetime | None | Unset = UNSET
    reason: str | Unset = UNSET
    relay_checked_at: datetime.datetime | None | Unset = UNSET
    relay_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        pattern = self.pattern

        rule = self.rule.value

        state = self.state.value

        messages_24h = self.messages_24h

        sites_24h = self.sites_24h

        evidence = self.evidence.to_dict()

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        relay_state = self.relay_state.value

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        reason = self.reason

        relay_checked_at: None | str | Unset
        if isinstance(self.relay_checked_at, Unset):
            relay_checked_at = UNSET
        elif isinstance(self.relay_checked_at, datetime.datetime):
            relay_checked_at = self.relay_checked_at.isoformat()
        else:
            relay_checked_at = self.relay_checked_at

        relay_error = self.relay_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "pattern": pattern,
                "rule": rule,
                "state": state,
                "messages_24h": messages_24h,
                "sites_24h": sites_24h,
                "evidence": evidence,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
                "relay_state": relay_state,
            }
        )
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at
        if reason is not UNSET:
            field_dict["reason"] = reason
        if relay_checked_at is not UNSET:
            field_dict["relay_checked_at"] = relay_checked_at
        if relay_error is not UNSET:
            field_dict["relay_error"] = relay_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_recipient_case_evidence import MailRecipientCaseEvidence  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        pattern = d.pop("pattern")

        rule = MailRecipientCaseRule(d.pop("rule"))

        state = MailRecipientCaseState(d.pop("state"))

        messages_24h = d.pop("messages_24h")

        sites_24h = d.pop("sites_24h")

        evidence = MailRecipientCaseEvidence.from_dict(d.pop("evidence"))

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        relay_state = MailRecipientCaseRelayState(d.pop("relay_state"))

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        reason = d.pop("reason", UNSET)

        def _parse_relay_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                relay_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return relay_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        relay_checked_at = _parse_relay_checked_at(d.pop("relay_checked_at", UNSET))

        relay_error = d.pop("relay_error", UNSET)

        mail_recipient_case = cls(
            id=id,
            pattern=pattern,
            rule=rule,
            state=state,
            messages_24h=messages_24h,
            sites_24h=sites_24h,
            evidence=evidence,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            relay_state=relay_state,
            decided_at=decided_at,
            reason=reason,
            relay_checked_at=relay_checked_at,
            relay_error=relay_error,
        )

        mail_recipient_case.additional_properties = d
        return mail_recipient_case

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
